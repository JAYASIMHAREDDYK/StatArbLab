"""Reprice the actual share entitlements at the first post-target session close."""
import hashlib
import json
from pathlib import Path
import sys
import duckdb
import pandas as pd
from recover import DIGEST

ROOT = Path('data/events')


def build(path):
    with open(path,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=DIGEST['prices']:
            raise ValueError("Price release mismatch")
    history = pd.read_csv('data/recovery/archive.csv',parse_dates=['date'])
    held = pd.read_csv('mark_results/terminal_weights.csv',index_col=['date','symbol'])
    dates = held[held.ne(0).any(axis=1)].reset_index().set_index('symbol').date
    terms = pd.read_csv(ROOT/'terms.csv',keep_default_na=False)
    assert set(terms.symbol)==set(dates.index) and terms.symbol.is_unique
    rows = []
    for e in terms.itertuples(index=False):
        day = dates[e.symbol]
        target = history[history.ticker==('NFX-201902' if e.symbol=='NFX' else e.symbol)].iloc[-1]
        assert target.date<pd.Timestamp(day)
        price = 0.
        source = ''
        if e.quote=='ECA':
            chart = json.loads((ROOT/'OVV.json').read_text())['chart']['result'][0]
            assert chart['meta']['symbol']=='OVV'
            quotes = pd.Series(chart['indicators']['quote'][0]['close'],
                               index=pd.to_datetime(chart['timestamp'],unit='s',utc=True).normalize())
            price = round(quotes.loc[pd.Timestamp(day,tz='UTC')]/5,2)
            source = 'Yahoo OVV / 5'
        elif e.quote:
            code = 'SKYD' if e.quote=='VIAC' else e.quote
            value,feed = duckdb.execute("SELECT close,source FROM read_parquet(?) WHERE ticker=? AND date=?",
                                        [path,code,day]).fetchone()
            price = round(value,2)
            source = f'{feed} {code}'
        payout = e.cash+price*e.shares
        rows.append(dict(**e._asdict(),last_date=target.date.date(),last_close=target.close,
                         date=day,share_price=price,source=source,value=payout,
                         event_return=payout/target.close-1))
    pd.DataFrame(rows).to_csv(ROOT/'payouts.csv',index=False)


if __name__=='__main__':
    build(sys.argv[1])
