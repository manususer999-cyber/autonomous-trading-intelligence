#!/usr/bin/env python3
"""RQ-0002 preregistered Binance Spot 4h measurement pilot.

No predictions or trading decisions are produced. The script downloads the
frozen 2025 BTCUSDT/ETHUSDT Kline sample, reconciles raw aggregate trades on
first-Monday 00:00 UTC bars, and reports contemporaneous proxy associations.
"""
from __future__ import annotations
import calendar
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import statistics
import time
from pathlib import Path

import numpy as np
import requests

BASE = "https://api.binance.com"
INTERVAL_MS = 4 * 60 * 60 * 1000
SYMBOLS = ("BTCUSDT", "ETHUSDT")
START = dt.datetime(2024, 12, 28, tzinfo=dt.timezone.utc)
SAMPLE_START = dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc)
TRAIN_END = dt.datetime(2025, 9, 1, tzinfo=dt.timezone.utc)
SAMPLE_END = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
OUT = Path(os.environ.get("RQ0002_OUT", "rq0002_output"))
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "RQ0002-research-pilot/1.0"})
REQUESTS = 0


def ms(value: dt.datetime) -> int:
    return int(value.timestamp() * 1000)


def get_json(path: str, params: dict) -> object:
    global REQUESTS
    url = BASE + path
    for attempt in range(6):
        REQUESTS += 1
        response = SESSION.get(url, params=params, timeout=45)
        if response.status_code in (418, 429):
            wait = response.headers.get("Retry-After")
            delay = float(wait) if wait else min(2 ** attempt, 30)
            time.sleep(delay)
            continue
        response.raise_for_status()
        time.sleep(0.05)
        return response.json()
    raise RuntimeError(f"Rate limit/retry exhausted for {path} params={params}")


def dump_jsonl_gz(path: Path, records: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            for record in records:
                line = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
                gz.write(line)
    return sha256(path)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_klines(symbol: str) -> list[list]:
    cursor, end = ms(START), ms(SAMPLE_END) - 1
    rows: list[list] = []
    while cursor <= end:
        page = get_json("/api/v3/klines", {
            "symbol": symbol, "interval": "4h", "timeZone": "0",
            "startTime": cursor, "endTime": end, "limit": 1000,
        })
        if not page:
            break
        if not isinstance(page, list):
            raise RuntimeError(f"Unexpected Kline response for {symbol}: {page}")
        rows.extend(page)
        last_open = int(page[-1][0])
        next_cursor = last_open + INTERVAL_MS
        if next_cursor <= cursor:
            raise RuntimeError(f"Kline pagination did not advance for {symbol}")
        cursor = next_cursor
        if len(page) < 1000:
            break
    return [r for r in rows if ms(START) <= int(r[0]) < ms(SAMPLE_END)]


def first_monday(year: int, month: int) -> dt.datetime:
    first = dt.date(year, month, 1)
    day = first + dt.timedelta(days=(7 - first.weekday()) % 7)
    return dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)


def fetch_aggtrades(symbol: str, start_ms: int, end_ms_inclusive: int) -> tuple[list[dict], int, bool]:
    """Fetch by time filter, then page by ID; boundary-overrun rows are discarded."""
    rows: list[dict] = []
    calls_before = REQUESTS
    complete = False
    page = get_json("/api/v3/aggTrades", {
        "symbol": symbol, "startTime": start_ms,
        "endTime": end_ms_inclusive, "limit": 1000,
    })
    if not isinstance(page, list):
        raise RuntimeError(f"Unexpected aggTrades response: {page}")
    rows.extend(page)
    if len(page) < 1000:
        complete = True
    while len(page) == 1000:
        next_id = int(page[-1]["a"]) + 1
        page = get_json("/api/v3/aggTrades", {
            "symbol": symbol, "fromId": next_id, "limit": 1000,
        })
        if not isinstance(page, list):
            raise RuntimeError(f"Unexpected aggTrades pagination response: {page}")
        if not page:
            complete = True
            break
        rows.extend(page)
        if int(page[0]["T"]) > end_ms_inclusive or int(page[-1]["T"]) > end_ms_inclusive:
            complete = True
            break
        if len(page) < 1000:
            complete = True
            break
    bounded = [r for r in rows if start_ms <= int(r["T"]) <= end_ms_inclusive]
    ids = [int(r["a"]) for r in bounded]
    if len(ids) != len(set(ids)):
        raise RuntimeError(f"Duplicate aggregate trade IDs in {symbol} window {start_ms}")
    if any(ids[i] >= ids[i + 1] for i in range(len(ids) - 1)):
        raise RuntimeError(f"Aggregate trade IDs are not strictly increasing for {symbol}")
    return bounded, REQUESTS - calls_before, complete


def rankdata(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    i = 0
    while i < len(values):
        j = i + 1
        while j < len(values) and values[order[j]] == values[order[i]]:
            j += 1
        ranks[order[i:j]] = (i + 1 + j) / 2.0
        i = j
    return ranks


def spearman(x: list[float], y: list[float]) -> float | None:
    if len(x) < 2:
        return None
    rx, ry = rankdata(np.asarray(x, dtype=float)), rankdata(np.asarray(y, dtype=float))
    if np.std(rx) == 0 or np.std(ry) == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def bootstrap_spearman(rows: list[dict], seed_rng: np.random.Generator) -> dict:
    block = 42
    if len(rows) < block:
        return {"lower_95": None, "upper_95": None, "status": "INCOMPLETE_LT_42"}
    opens = [r["open_ms"] for r in rows]
    starts = [i for i in range(len(rows) - block + 1)
              if all(opens[j + 1] - opens[j] == INTERVAL_MS
                     for j in range(i, i + block - 1))]
    if not starts:
        return {"lower_95": None, "upper_95": None, "status": "INCOMPLETE_NO_CONTIGUOUS_BLOCK"}
    n = len(rows)
    n_blocks = math.ceil(n / block)
    values = []
    for _ in range(2000):
        pieces = []
        for start_i in seed_rng.choice(starts, size=n_blocks, replace=True):
            pieces.extend(rows[int(start_i):int(start_i) + block])
        chosen = pieces[:n]
        rho = spearman([r["obv20"] for r in chosen], [r["cvd20"] for r in chosen])
        if rho is not None:
            values.append(rho)
    if len(values) < 1000:
        return {"lower_95": None, "upper_95": None, "bootstrap_valid_replicates": len(values),
                "status": "INCOMPLETE_LT_1000_VALID_REPLICATES"}
    return {"lower_95": float(np.quantile(values, 0.025)),
            "upper_95": float(np.quantile(values, 0.975)),
            "bootstrap_valid_replicates": len(values), "status": "COMPUTED"}


def calculate_metrics(symbol: str, rows: list[list], seed_rng: np.random.Generator) -> dict:
    data = []
    for row in rows:
        data.append({"open_ms": int(row[0]), "close": float(row[4]),
                     "volume": float(row[5]), "close_ms": int(row[6]),
                     "taker_buy_base": float(row[9])})
    records = []
    for i, cur in enumerate(data):
        contiguous = i > 0 and cur["open_ms"] - data[i - 1]["open_ms"] == INTERVAL_MS
        cur["obv_inc"] = (cur["volume"] if cur["close"] > data[i - 1]["close"] else
                          -cur["volume"] if cur["close"] < data[i - 1]["close"] else 0.0) if contiguous else None
        cur["delta"] = 2.0 * cur["taker_buy_base"] - cur["volume"]
        cur["cvd20"] = cur["obv20"] = cur["rvol20"] = cur["abs_delta_ratio"] = None
        if i >= 19:
            window = data[i - 19:i + 1]
            prior = data[i - 20:i]
            all_contiguous = all(window[k + 1]["open_ms"] - window[k]["open_ms"] == INTERVAL_MS
                                for k in range(len(window) - 1))
            if all_contiguous and all(x["obv_inc"] is not None for x in window):
                total = sum(x["volume"] for x in window)
                if total > 0:
                    cur["cvd20"] = sum(x["delta"] for x in window) / total
                    cur["obv20"] = sum(x["obv_inc"] for x in window) / total
            if i >= 20 and cur["open_ms"] - data[i - 20]["open_ms"] == 20 * INTERVAL_MS:
                med = statistics.median(x["volume"] for x in prior)
                if med > 0:
                    cur["rvol20"] = cur["volume"] / med
            if cur["volume"] > 0:
                cur["abs_delta_ratio"] = abs(cur["delta"] / cur["volume"])
        if ms(SAMPLE_START) <= cur["open_ms"] < ms(SAMPLE_END):
            cur["segment"] = "development" if cur["open_ms"] < ms(TRAIN_END) else "holdout"
            records.append(cur)

    holdout = [r for r in records if r["segment"] == "holdout"
               and r["obv20"] is not None and r["cvd20"] is not None]
    primary_rho = spearman([r["obv20"] for r in holdout], [r["cvd20"] for r in holdout])
    sign_rows = [r for r in holdout if r["obv20"] != 0 and r["cvd20"] != 0]
    sign_match = sum((r["obv20"] > 0) == (r["cvd20"] > 0) for r in sign_rows)
    secondary = [r for r in records if r["segment"] == "holdout"
                 and r["rvol20"] is not None and r["abs_delta_ratio"] is not None]
    return {
        "symbol": symbol,
        "requested_kline_rows": len(rows),
        "expected_2025_bars": 2190,
        "sample_2025_bars": sum(ms(SAMPLE_START) <= r["open_ms"] < ms(SAMPLE_END) for r in data),
        "development_valid_primary_rows": sum(r["segment"] == "development" and r["obv20"] is not None and r["cvd20"] is not None for r in records),
        "holdout_valid_primary_n": len(holdout),
        "primary_spearman_obv20_cvd20": primary_rho,
        "sign_agreement_numerator": sign_match,
        "sign_agreement_denominator": len(sign_rows),
        "sign_agreement": sign_match / len(sign_rows) if sign_rows else None,
        "primary_bootstrap": bootstrap_spearman(holdout, seed_rng),
        "secondary_valid_n": len(secondary),
        "secondary_spearman_rvol20_abs_bar_delta_ratio": spearman(
            [r["rvol20"] for r in secondary], [r["abs_delta_ratio"] for r in secondary]),
        "holdout_first_open_utc": dt.datetime.fromtimestamp(ms(TRAIN_END) / 1000, tz=dt.timezone.utc).isoformat(),
        "holdout_last_open_utc": dt.datetime.fromtimestamp((ms(SAMPLE_END) - INTERVAL_MS) / 1000, tz=dt.timezone.utc).isoformat(),
    }


def run_kline_only() -> None:
    """Run the registered metrics from the captured Kline fields only."""
    OUT.mkdir(parents=True, exist_ok=True)
    input_path = OUT / "binance_klines_4h_2024-12-28_to_2026-01-01.jsonl.gz"
    kline_rows: dict[str, list[list]] = {symbol: [] for symbol in SYMBOLS}
    with gzip.open(input_path, "rt", encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            kline_rows[record["symbol"]].append(record["row"])
    quality = {}
    for symbol, rows in kline_rows.items():
        rows.sort(key=lambda row: int(row[0]))
        opens = [int(row[0]) for row in rows]
        sample_opens = [t for t in opens if ms(SAMPLE_START) <= t < ms(SAMPLE_END)]
        quality[symbol] = {
            "rows_in_snapshot": len(rows),
            "sample_rows_2025": len(sample_opens),
            "expected_sample_rows_2025": 2190,
            "duplicate_open_times": len(opens) - len(set(opens)),
            "sample_gap_count": sum(sample_opens[i + 1] - sample_opens[i] != INTERVAL_MS
                                     for i in range(len(sample_opens) - 1)),
            "first_sample_open_ms": min(sample_opens) if sample_opens else None,
            "last_sample_open_ms": max(sample_opens) if sample_opens else None,
        }
    rng = np.random.default_rng(20261221)
    metrics = [calculate_metrics(symbol, kline_rows[symbol], rng) for symbol in SYMBOLS]
    result = {
        "run_id": "LE-RQ0002-PREREG-2026-12-21-01",
        "mode": "Kline-only fallback; no raw-trade CVD verification",
        "data_retrieval_window_start_utc": os.environ.get("RQ0002_KLINE_RETRIEVED_AT_UTC", "NOT_RECORDED"),
        "calculation_started_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "https://api.binance.com/api/v3/klines",
        "symbol_market": "Binance Spot",
        "interval": "4h UTC",
        "raw_kline_path": input_path.name,
        "raw_kline_sha256": sha256(input_path),
        "raw_aggtrades_path": None,
        "raw_aggtrades_sha256": None,
        "validation_windows_expected": len(SYMBOLS) * 12,
        "validation_windows_complete_by_pagination": 0,
        "raw_trade_validation_status": "INCOMPLETE_STOPPED_FOR_ACQUISITION_BURDEN",
        "validation_records": [],
        "data_quality": quality,
        "metrics": metrics,
        "limitations": [
            "The flow measure is Kline-implied signed taker-volume delta from documented taker-buy and total-base-volume fields; it is not independently reconstructed from raw aggregate trades.",
            "Raw aggregate-trade validation is incomplete: no validation interval completed; 24 preselected intervals were not replaced.",
            "Historical REST records were retrieved post hoc on 2026-12-21, not from immutable contemporaneous snapshots; not strict as-known-at-the-time point-in-time data.",
            "Temporal holdout is a measurement-convergence holdout only; no prediction, future return, trading, fees, or profitability test.",
            "Only BTCUSDT and ETHUSDT Binance Spot 4h data in calendar 2025; no cross-venue or market-wide generalization."
        ]
    }
    result["calculation_completed_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    result_path = OUT / os.environ.get("RQ0002_RESULTS_NAME", "results.json")
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in ("mode", "raw_kline_sha256", "raw_trade_validation_status", "data_quality", "metrics")}, indent=2))
    print("RESULTS_SHA256=" + sha256(result_path))
    print("OUTPUT_DIR=" + str(OUT.resolve()))


def main() -> None:
    global REQUESTS
    if os.environ.get("RQ0002_KLINE_ONLY") == "1":
        run_kline_only()
        return
    OUT.mkdir(parents=True, exist_ok=True)
    retrieved_at = dt.datetime.now(dt.timezone.utc).isoformat()
    kline_rows: dict[str, list[list]] = {}
    kline_records = []
    for symbol in SYMBOLS:
        rows = fetch_klines(symbol)
        kline_rows[symbol] = rows
        kline_records.extend({"symbol": symbol, "row": row} for row in rows)
    kline_hash = dump_jsonl_gz(OUT / "binance_klines_4h_2024-12-28_to_2026-01-01.jsonl.gz", kline_records)

    validation_records = []
    trade_records = []
    kline_map = {s: {int(r[0]): r for r in kline_rows[s]} for s in SYMBOLS}
    for symbol in SYMBOLS:
        for month in range(1, 13):
            bar_start = first_monday(2025, month)
            start_ms = ms(bar_start)
            end_ms = start_ms + INTERVAL_MS - 1
            kline = kline_map[symbol].get(start_ms)
            if kline is None:
                validation_records.append({"symbol": symbol, "bar_open_utc": bar_start.isoformat(), "status": "NO_MATCHING_KLINE"})
                continue
            trades, calls, complete = fetch_aggtrades(symbol, start_ms, end_ms)
            volume = sum(float(t["q"]) for t in trades)
            taker_buy = sum(float(t["q"]) for t in trades if t["m"] is False)
            raw_delta = sum((-1.0 if t["m"] else 1.0) * float(t["q"]) for t in trades)
            kline_volume = float(kline[5])
            kline_taker_buy = float(kline[9])
            kline_delta = 2.0 * kline_taker_buy - kline_volume
            validation_records.append({
                "symbol": symbol, "bar_open_utc": bar_start.isoformat(),
                "status": "COMPLETE_PAGE_TERMINATION" if complete else "INCOMPLETE_PAGINATION",
                "aggtrade_count": len(trades), "api_calls": calls,
                "raw_base_volume": volume, "kline_base_volume": kline_volume,
                "raw_taker_buy_base": taker_buy, "kline_taker_buy_base": kline_taker_buy,
                "raw_delta_base": raw_delta, "kline_delta_base": kline_delta,
                "volume_abs_error_base": abs(volume - kline_volume),
                "volume_relative_error": abs(volume - kline_volume) / kline_volume if kline_volume else None,
                "taker_buy_abs_error_base": abs(taker_buy - kline_taker_buy),
                "taker_buy_relative_error": abs(taker_buy - kline_taker_buy) / kline_volume if kline_volume else None,
                "delta_abs_error_base": abs(raw_delta - kline_delta),
                "delta_relative_error": abs(raw_delta - kline_delta) / kline_volume if kline_volume else None,
                "first_trade_ms": int(trades[0]["T"]) if trades else None,
                "last_trade_ms": int(trades[-1]["T"]) if trades else None,
            })
            trade_records.extend({"symbol": symbol, "bar_open_ms": start_ms, "trade": t} for t in trades)
    trade_hash = dump_jsonl_gz(OUT / "binance_aggtrades_validation_2025.jsonl.gz", trade_records)

    rng = np.random.default_rng(20261221)
    metrics = [calculate_metrics(symbol, kline_rows[symbol], rng) for symbol in SYMBOLS]
    expected_validation = len(SYMBOLS) * 12
    complete_validation = sum(r.get("status") == "COMPLETE_PAGE_TERMINATION" for r in validation_records)
    result = {
        "run_id": "LE-RQ0002-PREREG-2026-12-21-01",
        "retrieved_at_utc": retrieved_at,
        "completed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": BASE,
        "symbol_market": "Binance Spot",
        "interval": "4h UTC",
        "requests_total": REQUESTS,
        "raw_kline_path": "binance_klines_4h_2024-12-28_to_2026-01-01.jsonl.gz",
        "raw_kline_sha256": kline_hash,
        "raw_aggtrades_path": "binance_aggtrades_validation_2025.jsonl.gz",
        "raw_aggtrades_sha256": trade_hash,
        "validation_windows_expected": expected_validation,
        "validation_windows_complete_by_pagination": complete_validation,
        "validation_records": validation_records,
        "metrics": metrics,
        "limitations": [
            "Historical REST data was retrieved post hoc on 2026-12-21, not from immutable contemporaneous snapshots; not strict as-known-at-the-time point-in-time data.",
            "Temporal holdout is a measurement-convergence holdout only; no prediction, future return, trading, fees, or profitability test.",
            "Only BTCUSDT and ETHUSDT Binance Spot 4h data in calendar 2025; no cross-venue or market-wide generalization."
        ]
    }
    result_path = OUT / "results.json"
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    result_sha = sha256(result_path)
    print(json.dumps({k: result[k] for k in ("retrieved_at_utc", "completed_at_utc", "requests_total", "raw_kline_sha256", "raw_aggtrades_sha256", "validation_windows_expected", "validation_windows_complete_by_pagination", "metrics")}, indent=2))
    print("RESULTS_SHA256=" + result_sha)
    print("OUTPUT_DIR=" + str(OUT.resolve()))


if __name__ == "__main__":
    main()
