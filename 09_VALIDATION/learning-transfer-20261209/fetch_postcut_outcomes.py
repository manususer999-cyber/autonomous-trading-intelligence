#!/usr/bin/env python3
"""Fetch the preregistered post-cutoff outcome window after frozen analyses.

Reads the sealed case key, fetches Bybit V5 Spot OHLCV, and writes both a
sealed raw record and anonymized, rebased outcome series for blinded scoring.
"""
from __future__ import annotations
import csv, hashlib, json, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
API = "https://api.bybit.com/v5/market/kline"
DAY_MS = 86_400_000
H4_MS = 14_400_000
LIMIT = 1000


def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''): h.update(block)
    return h.hexdigest()


def parse_utc(s: str) -> datetime:
    return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone.utc)


def ms(dt: datetime) -> int:
    return int(dt.timestamp()*1000)


def fetch(symbol: str, interval: str, start: int, end: int) -> list[dict]:
    params={'category':'spot','symbol':symbol,'interval':interval,'start':start,'end':end,'limit':LIMIT}
    last=None
    for attempt in range(4):
        try:
            r=requests.get(API,params=params,timeout=30); r.raise_for_status(); payload=r.json()
            if payload.get('retCode') != 0: raise RuntimeError(f"Bybit retCode={payload.get('retCode')} retMsg={payload.get('retMsg')}")
            rows=[]
            for x in payload['result']['list']:
                rows.append({'start_ms':int(x[0]),'open':float(x[1]),'high':float(x[2]),'low':float(x[3]),'close':float(x[4]),'volume_base':float(x[5]),'turnover_quote':float(x[6])})
            return sorted(rows,key=lambda x:x['start_ms'])
        except Exception as e:
            last=e; time.sleep(.8*(attempt+1))
    raise RuntimeError(f"fetch failed {symbol}/{interval}: {last}")


def load_raw(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def normalize(rows: list[dict], base_close: float, index_start: int) -> list[dict]:
    out=[]
    for i,b in enumerate(rows,index_start):
        out.append({'bar_index':i,'open_norm':100*b['open']/base_close,'high_norm':100*b['high']/base_close,'low_norm':100*b['low']/base_close,'close_norm':100*b['close']/base_close})
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    fields=list(rows[0]) if rows else []
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n'); w.writeheader(); w.writerows(rows)


def main() -> None:
    fetched=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')
    key_path=ROOT/'sealed'/'case_key.csv'
    with key_path.open(newline='',encoding='utf-8') as f: cases=list(csv.DictReader(f))
    rawroot=ROOT/'sealed'/'postcut_raw'; blindroot=ROOT/'data'/'outcomes_blinded'
    rawroot.mkdir(parents=True,exist_ok=True); blindroot.mkdir(parents=True,exist_ok=True)
    records=[]
    for c in cases:
        cid,symbol,cutoff=c['case_id'],c['symbol'],c['cutoff_utc']; cut=parse_utc(cutoff); cut_ms=ms(cut)
        # Censor the first full UTC day after cutoff. Evaluate 30 daily candles
        # starting at cutoff+1d and ending at cutoff+31d.
        daily_start=cut_ms-DAY_MS
        daily_end=cut_ms+31*DAY_MS-1
        h4_start=cut_ms+DAY_MS
        h4_end=cut_ms+31*DAY_MS-1
        sub_d_raw=fetch(symbol,'D',daily_start,daily_end)
        btc_d_raw=fetch('BTCUSDT','D',daily_start,daily_end)
        sub_h4_raw=fetch(symbol,'240',h4_start,h4_end)
        sub_d={b['start_ms']:b for b in sub_d_raw}
        btc_d={b['start_ms']:b for b in btc_d_raw}
        anchor_start=cut_ms-DAY_MS
        if anchor_start not in sub_d or anchor_start not in btc_d: raise ValueError(f'{cid}: missing anchor daily bar')
        eval_starts=[cut_ms+i*DAY_MS for i in range(1,31)]
        if any(t not in sub_d or t not in btc_d for t in eval_starts): raise ValueError(f'{cid}: missing daily outcome bar')
        subj4=[b for b in sub_h4_raw if h4_start<=b['start_ms']<cut_ms+31*DAY_MS and b['start_ms']+H4_MS<=cut_ms+31*DAY_MS]
        if len(subj4)!=180: raise ValueError(f'{cid}: expected 180 completed 4H bars, got {len(subj4)}')
        # Match each timeframe's own pre-cut normalization origin used by the analysts.
        pre_dir=ROOT/'data'/'precut'/cid
        pre_d=load_raw(pre_dir/'subject_1D.json')['bars'][-365:]
        pre_h4=load_raw(pre_dir/'subject_4H.json')['bars'][-180:]
        pre_btc=load_raw(pre_dir/'btc_reference_1D.json')['bars'][-365:]
        s_d0=pre_d[0]['close']; s_h40=pre_h4[0]['close']; btc0=pre_btc[0]['close']
        daily_norm=normalize([sub_d[t] for t in eval_starts],s_d0,1)
        btc_norm=normalize([btc_d[t] for t in eval_starts],btc0,1)
        h4_norm=normalize(subj4,s_h40,1)
        blind_dir=blindroot/cid; blind_dir.mkdir(parents=True,exist_ok=True)
        write_csv(blind_dir/'subject_daily.csv',daily_norm)
        write_csv(blind_dir/'subject_4h.csv',h4_norm)
        write_csv(blind_dir/'btc_daily.csv',btc_norm)
        s0=sub_d[anchor_start]['close']; b0=btc_d[anchor_start]['close']
        sf=sub_d[eval_starts[-1]]['close']; bf=btc_d[eval_starts[-1]]['close']
        sret=(sf/s0-1)*100; bret=(bf/b0-1)*100; rret=((1+sret/100)/(1+bret/100)-1)*100
        daily_hashes={name:sha256(blind_dir/name) for name in ['subject_daily.csv','subject_4h.csv','btc_daily.csv']}
        raw_obj={'case_id':cid,'symbol':symbol,'cutoff_utc':cutoff,'retrieved_utc':fetched,'source':'Bybit V5 public REST /v5/market/kline','market':'Spot','category':'spot','requests':{'subject_daily':{'interval':'D','start_ms':daily_start,'end_ms':daily_end},'btc_daily':{'interval':'D','start_ms':daily_start,'end_ms':daily_end},'subject_4h':{'interval':'240','start_ms':h4_start,'end_ms':h4_end},'buffer':'excluded daily candle with start=cutoff; evaluation daily starts=cutoff+1d through cutoff+30d'},'anchor':{'start_ms':anchor_start,'subject_close':s0,'btc_close':b0},'outcome_endpoint':{'last_daily_start_ms':eval_starts[-1],'subject_close':sf,'btc_close':bf,'subject_return_pct':sret,'btc_return_pct':bret,'relative_return_pct':rret},'normalization_origins':{'subject_daily_first_displayed_close':s_d0,'subject_4h_first_displayed_close':s_h40,'btc_daily_first_displayed_close':btc0},'subject_daily_bars':[sub_d[t] for t in eval_starts],'btc_daily_bars':[btc_d[t] for t in eval_starts],'subject_4h_bars':subj4}
        raw_path=rawroot/f'{cid}.json'; raw_path.write_text(json.dumps(raw_obj,separators=(',',':'))+'\n',encoding='utf-8')
        records.append({'case_id':cid,'cutoff_utc':cutoff,'retrieved_utc':fetched,'source':'Bybit V5 public REST /v5/market/kline','subject_symbol':symbol,'market':'Spot','daily_eval_bars':30,'4h_eval_bars':len(subj4),'censor_day_excluded':True,'subject_return_pct':round(sret,8),'btc_return_pct':round(bret,8),'relative_return_pct':round(rret,8),'raw_sha256':sha256(raw_path),'blinded_files':daily_hashes})
    manifest={'protocol_id':'ATI-KARIM-XFER-20261209-v1.0','retrieved_utc':fetched,'source':'Bybit V5 public REST /v5/market/kline','api_url':API,'market':'Spot','data_type':'OHLCV','daily_window':'30 completed daily bars starting cutoff+1d through cutoff+30d; cutoff+0d isolation bar excluded','4h_window':'180 completed 4H bars in the same post-censor 30-day evaluation span','cases':records}
    mp=rawroot/'postcut_data_manifest.json'; mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'retrieved_utc':fetched,'cases':records,'manifest':str(mp)},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
