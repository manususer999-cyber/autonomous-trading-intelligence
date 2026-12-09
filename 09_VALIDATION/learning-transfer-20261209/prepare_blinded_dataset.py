#!/usr/bin/env python3
"""Freeze pre-cutoff Bybit Spot OHLCV and create anonymized chart packets.

This script does not download post-cutoff data. It stores the symbol/cutoff map and
raw pre-cutoff responses separately from analyst packets. Run from the repository root.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import requests

ROOT = Path(__file__).resolve().parent
API = "https://api.bybit.com/v5/market/kline"
CASES = [
    {"case_id": "C-A", "symbol": "SOLUSDT", "cutoff": "2025-03-01T00:00:00Z"},
    {"case_id": "C-B", "symbol": "XRPUSDT", "cutoff": "2025-09-01T00:00:00Z"},
    {"case_id": "C-C", "symbol": "LINKUSDT", "cutoff": "2025-03-01T00:00:00Z"},
    {"case_id": "C-D", "symbol": "XRPUSDT", "cutoff": "2025-03-01T00:00:00Z"},
    {"case_id": "C-E", "symbol": "SOLUSDT", "cutoff": "2025-09-01T00:00:00Z"},
    {"case_id": "C-F", "symbol": "LINKUSDT", "cutoff": "2025-09-01T00:00:00Z"},
]
TIMEFRAMES = {"4H": ("240", 4 * 60 * 60 * 1000, 180), "1D": ("D", 24 * 60 * 60 * 1000, 365), "1W": ("W", 7 * 24 * 60 * 60 * 1000, 120)}
HEADERS = ["series_role", "timeframe", "bar_index", "open_norm", "high_norm", "low_norm", "close_norm", "volume_base", "obv_base_rebased", "rvol20_median"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def utc_ms(s: str) -> int:
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)


def fetch(symbol: str, interval: str, start_ms: int, end_ms: int) -> list[dict]:
    params = {"category": "spot", "symbol": symbol, "interval": interval, "start": start_ms, "end": end_ms, "limit": 1000}
    last_error = None
    for attempt in range(4):
        try:
            r = requests.get(API, params=params, timeout=30)
            r.raise_for_status()
            payload = r.json()
            if payload.get("retCode") != 0:
                raise RuntimeError(f"Bybit retCode={payload.get('retCode')} retMsg={payload.get('retMsg')}")
            bars = []
            for row in payload["result"]["list"]:
                bars.append({
                    "start_ms": int(row[0]), "open": float(row[1]), "high": float(row[2]),
                    "low": float(row[3]), "close": float(row[4]), "volume_base": float(row[5]),
                    "turnover_quote": float(row[6]),
                })
            return sorted(bars, key=lambda x: x["start_ms"])
        except Exception as exc:
            last_error = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed Bybit request for {symbol}/{interval}: {last_error}")


def validate(bars: list[dict], duration_ms: int, cutoff_ms: int, minimum: int, label: str) -> list[dict]:
    eligible = [b for b in bars if b["start_ms"] + duration_ms <= cutoff_ms]
    eligible.sort(key=lambda x: x["start_ms"])
    dedup = {b["start_ms"]: b for b in eligible}
    eligible = [dedup[k] for k in sorted(dedup)]
    if len(eligible) < minimum:
        raise ValueError(f"Insufficient completed bars in {label}: {len(eligible)} < {minimum}")
    for b in eligible:
        if not (b["low"] <= min(b["open"], b["close"]) <= max(b["open"], b["close"]) <= b["high"]):
            raise ValueError(f"Invalid OHLC ordering in {label}: {b}")
        if b["volume_base"] < 0 or not all(math.isfinite(b[k]) for k in ("open", "high", "low", "close", "volume_base")):
            raise ValueError(f"Invalid numeric value in {label}: {b}")
    if eligible[-1]["start_ms"] + duration_ms > cutoff_ms:
        raise AssertionError("Incomplete candle passed cutoff filter")
    return eligible


def calc_series(bars: list[dict], duration_ms: int, display_count: int) -> list[dict]:
    # Data includes one warm-up bar before the displayed window when available.
    bars = bars[-(display_count + 1):]
    obv = 0.0
    prev_close = None
    computed = []
    for b in bars:
        if prev_close is not None:
            if b["close"] > prev_close:
                obv += b["volume_base"]
            elif b["close"] < prev_close:
                obv -= b["volume_base"]
        computed.append({**b, "obv": obv})
        prev_close = b["close"]
    shown = computed[-display_count:]
    first_close = shown[0]["close"]
    obv_origin = shown[0]["obv"]
    out = []
    for i, b in enumerate(shown, 1):
        hist = [x["volume_base"] for x in shown[max(0, i - 21):i - 1]]
        # The base is the median of up to 20 prior completed bars; no current-bar leakage.
        prior = [x["volume_base"] for x in shown[:i - 1]][-20:]
        base = median(prior) if prior else float("nan")
        relvol = b["volume_base"] / base if base and math.isfinite(base) else float("nan")
        out.append({
            "bar_index": i,
            "start_ms_internal": b["start_ms"],
            "open_norm": 100.0 * b["open"] / first_close,
            "high_norm": 100.0 * b["high"] / first_close,
            "low_norm": 100.0 * b["low"] / first_close,
            "close_norm": 100.0 * b["close"] / first_close,
            "volume_base": b["volume_base"],
            "obv_base_rebased": b["obv"] - obv_origin,
            "rvol20_median": relvol,
            "raw_close_internal": b["close"],
        })
    return out


def relative_context(subject_daily: list[dict], btc_daily: list[dict]) -> list[dict]:
    s = {x["start_ms_internal"]: x["raw_close_internal"] for x in subject_daily}
    b = {x["start_ms_internal"]: x["raw_close_internal"] for x in btc_daily}
    common = sorted(set(s) & set(b))
    if len(common) < 181:
        raise ValueError(f"Need 181 common daily candles for relative context, got {len(common)}")
    rows = []
    for n in (30, 90, 180):
        p0 = common[-n-1]
        p1 = common[-1]
        sr = s[p1] / s[p0] - 1
        br = b[p1] / b[p0] - 1
        rr = (1 + sr) / (1 + br) - 1
        rows.append({"window_days": n, "target_return_pct": sr * 100, "btc_return_pct": br * 100, "target_relative_vs_btc_pct": rr * 100})
    return rows


def write_csv(path: Path, headers: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers, lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: ("" if isinstance(row.get(k), float) and not math.isfinite(row[k]) else row.get(k, "")) for k in headers})


def make_charts(case_dir: Path, subject: dict[str, list[dict]], btc_daily: list[dict]) -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), constrained_layout=True)
    for ax, tf, title in [(axes[0,0], "1W", "Weekly price — rebased"), (axes[0,1], "1D", "Daily price — rebased"), (axes[1,0], "4H", "4H price — rebased")]:
        d = subject[tf]
        x = [r["bar_index"] for r in d]
        ax.plot(x, [r["close_norm"] for r in d], color="#1f4e79", linewidth=1.1)
        ax.fill_between(x, [r["low_norm"] for r in d], [r["high_norm"] for r in d], color="#9ecae1", alpha=0.38, linewidth=0)
        ax.axhline(100, color="#777777", linestyle="--", linewidth=0.7)
        ax.set_title(title)
        ax.set_ylabel("Index (first shown close = 100)")
        ax.set_xlabel("Completed-bar index, oldest → newest")
        ax.grid(alpha=0.2)
    x = [r["bar_index"] for r in btc_daily]
    axes[1,1].plot(x, [r["close_norm"] for r in btc_daily], color="#c96a00", linewidth=1.1)
    axes[1,1].axhline(100, color="#777777", linestyle="--", linewidth=0.7)
    axes[1,1].set_title("Bitcoin daily reference — rebased")
    axes[1,1].set_ylabel("Index (first shown close = 100)")
    axes[1,1].set_xlabel("Completed-bar index, oldest → newest")
    axes[1,1].grid(alpha=0.2)
    fig.suptitle("Anonymized historical Spot chart pack — no raw prices or dates", fontsize=13)
    fig.savefig(case_dir / "price_panels.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(3, 2, figsize=(13, 10), constrained_layout=True)
    for row, tf in enumerate(("1W", "1D", "4H")):
        d = subject[tf]
        x = [r["bar_index"] for r in d]
        vol_ax = axes[row, 0]
        vol_ax.bar(x, [r["volume_base"] for r in d], color="#9ecae1", width=0.8)
        # A rolling RVOL series is plotted on a separate axis to avoid mixing units.
        rax = vol_ax.twinx()
        rax.plot(x, [r["rvol20_median"] if math.isfinite(r["rvol20_median"]) else float("nan") for r in d], color="#bb3e03", linewidth=0.8)
        rax.axhline(1, color="#bb3e03", linestyle="--", linewidth=0.6, alpha=0.7)
        vol_ax.set_title(f"{tf} volume (base units) and RVOL20 vs prior median")
        vol_ax.set_xlabel("Completed-bar index")
        vol_ax.set_ylabel("Volume, base units")
        rax.set_ylabel("RVOL")
        vol_ax.grid(alpha=0.15)
        obv_ax = axes[row, 1]
        obv_ax.plot(x, [r["obv_base_rebased"] for r in d], color="#287271", linewidth=1.0)
        obv_ax.axhline(0, color="#777777", linestyle="--", linewidth=0.6)
        obv_ax.set_title(f"{tf} OBV — cumulative base volume, rebased at first shown bar")
        obv_ax.set_xlabel("Completed-bar index")
        obv_ax.set_ylabel("OBV change from first displayed bar")
        obv_ax.grid(alpha=0.2)
    fig.suptitle("Volume and OBV are separate; each timeframe has its own scale", fontsize=13)
    fig.savefig(case_dir / "volume_obv_panels.png", dpi=150)
    plt.close(fig)


def main() -> None:
    fetched_utc = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    sealed_dir = ROOT / "sealed"
    pre_dir = ROOT / "data" / "precut"
    sealed_dir.mkdir(parents=True, exist_ok=True)
    pre_dir.mkdir(parents=True, exist_ok=True)
    analyst_root = ROOT / "data" / "analyst_packets"
    analyst_root.mkdir(parents=True, exist_ok=True)
    key_rows = []
    manifest = {"retrieved_utc": fetched_utc, "source": "Bybit V5 public REST /v5/market/kline", "market": "Spot", "category": "spot", "api_url": API, "cases": []}

    for case in CASES:
        case_id, symbol, cutoff = case["case_id"], case["symbol"], case["cutoff"]
        cutoff_ms = utc_ms(cutoff)
        raw_case_dir = pre_dir / case_id
        raw_case_dir.mkdir(parents=True, exist_ok=True)
        subject_series = {}
        internal = {"case_id": case_id, "symbol": symbol, "cutoff_utc": cutoff, "retrieved_utc": fetched_utc, "timeframes": {}}
        for tf, (interval, duration_ms, count) in TIMEFRAMES.items():
            start_ms = cutoff_ms - (count + 3) * duration_ms
            bars = fetch(symbol, interval, start_ms, cutoff_ms - 1)
            eligible = validate(bars, duration_ms, cutoff_ms, count + 1, f"{case_id} {tf}")
            # Keep an extra completed bar to initialize OBV and display count bars.
            raw_file = raw_case_dir / f"subject_{tf}.json"
            raw_file.write_text(json.dumps({"symbol": symbol, "interval": interval, "cutoff_utc": cutoff, "retrieved_utc": fetched_utc, "bars": eligible}, separators=(",", ":")), encoding="utf-8")
            displayed = calc_series(eligible, duration_ms, count)
            subject_series[tf] = displayed
            internal["timeframes"][tf] = {
                "interval": interval, "duration_ms": duration_ms, "rows_returned": len(bars),
                "completed_rows_saved": len(eligible), "display_rows": len(displayed),
                "last_completed_start_utc": datetime.fromtimestamp(displayed[-1]["start_ms_internal"] / 1000, timezone.utc).isoformat().replace("+00:00", "Z"),
                "last_completed_end_utc": datetime.fromtimestamp((displayed[-1]["start_ms_internal"] + duration_ms) / 1000, timezone.utc).isoformat().replace("+00:00", "Z"),
                "raw_sha256": sha256(raw_file), "volume_unit": "base asset, as returned by Bybit Spot kline"
            }

        # BTC reference: align daily bars to the target's daily display window, plus warm-up.
        _, day_ms, day_count = TIMEFRAMES["1D"]
        btc_start = cutoff_ms - (day_count + 3) * day_ms
        btc_bars_all = fetch("BTCUSDT", "D", btc_start, cutoff_ms - 1)
        btc_bars = validate(btc_bars_all, day_ms, cutoff_ms, day_count + 1, f"{case_id} BTC 1D")
        btc_raw = raw_case_dir / "btc_reference_1D.json"
        btc_raw.write_text(json.dumps({"symbol": "BTCUSDT", "interval": "D", "cutoff_utc": cutoff, "retrieved_utc": fetched_utc, "bars": btc_bars}, separators=(",", ":")), encoding="utf-8")
        btc_display = calc_series(btc_bars, day_ms, day_count)
        relative = relative_context(subject_series["1D"], btc_display)
        rel_path = analyst_root / case_id / "relative_context.csv"
        write_csv(rel_path, ["window_days", "target_return_pct", "btc_return_pct", "target_relative_vs_btc_pct"], relative)

        # Analyst input uses only rebased prices, sequential bar index, and hidden series role.
        packet_dir = analyst_root / case_id
        packet_dir.mkdir(parents=True, exist_ok=True)
        rows = []
        for tf in ("1W", "1D", "4H"):
            for r in subject_series[tf]:
                rows.append({"series_role": "subject", "timeframe": tf, **{k: r[k] for k in HEADERS[2:]}})
        for r in btc_display:
            rows.append({"series_role": "btc_reference", "timeframe": "1D", **{k: r[k] for k in HEADERS[2:]}})
        dataset_path = packet_dir / "case_ohlcv.csv"
        write_csv(dataset_path, HEADERS, rows)
        make_charts(packet_dir, subject_series, btc_display)

        packet = f"""# Chart packet {case_id}\n\nThis packet contains completed Bybit V5 Spot OHLCV candles only through a hidden UTC cutoff. It contains {count} displayed bars per subject timeframe, plus a daily Bitcoin reference series. Dates and original symbols are withheld. Each timeframe and each series is rebased independently so its first displayed close equals 100. OHLC fields are relative indices, not USD/USDT prices. `bar_index` increases from oldest to newest.\n\n`volume_base` is base-asset volume as returned by Bybit Spot. RVOL is candle volume divided by the median volume of up to 20 preceding completed candles on the same source/timeframe; the current candle is excluded from its baseline. OBV adds base volume when close rises versus the previous close, subtracts it when close falls, and is unchanged at equality; the displayed OBV is rebased to zero at the first displayed bar. OBV values across timeframes are not comparable.\n\nThe Bitcoin daily reference is a context series. Relative performance is computed over matched completed daily closes as `(1 + target return)/(1 + BTC return) - 1`, shown for 30/90/180 prior days in `relative_context.csv`. The provider returns no executed-trade aggressor field in this packet; CVD is not supplied.\n\nOnly data at or before the hidden cutoff are present. The upper cutoff filter is `bar_start + interval <= cutoff`. The analyst should not infer post-cutoff prices or look up the asset/date.\n"""
        (packet_dir / "case_packet.md").write_text(packet, encoding="utf-8")
        internal["case_ohlcv_sha256"] = sha256(dataset_path)
        internal["relative_context_sha256"] = sha256(rel_path)
        internal["price_panels_sha256"] = sha256(packet_dir / "price_panels.png")
        internal["volume_obv_panels_sha256"] = sha256(packet_dir / "volume_obv_panels.png")
        manifest["cases"].append(internal)
        key_rows.append({"case_id": case_id, "symbol": symbol, "cutoff_utc": cutoff})

    key_path = sealed_dir / "case_key.csv"
    write_csv(key_path, ["case_id", "symbol", "cutoff_utc"], key_rows)
    manifest_path = sealed_dir / "precut_data_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest["case_key_sha256"] = sha256(key_path)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"retrieved_utc={fetched_utc}")
    print(f"manifest={manifest_path}")
    print(f"case_key={key_path}")
    print(f"cases={len(CASES)}")


if __name__ == "__main__":
    main()
