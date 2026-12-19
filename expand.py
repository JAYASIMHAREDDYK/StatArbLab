"""Cache the union of ex ante fold samples, including names later removed."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import hashlib
import subprocess
import re
import json
import pandas as pd
from daily import URL, ETFS, parse

ROOT = Path('data/pit')
FUNDS = ETFS[:-1]+['XLV','XLI','XLU','XLB','XLRE','XLY']

@cache
def membership():
    return pd.read_csv(ROOT/'membership.csv',index_col='date',parse_dates=True).sort_index()


def sample(date):
    names = membership().loc[:date].iloc[-1,0].split(',')
    return sorted(set(names),key=lambda x:hashlib.sha256(x.encode()).hexdigest())[:135]


def fetch(symbol):
    if not re.fullmatch('[A-Z.-]+',symbol):
        return symbol,'invalid'
    path = Path('data/raw')/(symbol+'.json')
    if path.exists():
        return symbol,'cached'
    res = subprocess.run(['curl','-fsSL','--max-time','30','--retry','1','-A','Mozilla/5.0',
                          URL.format(symbol.replace('.','-'))],capture_output=True)
    if res.returncode:
        return symbol,res.stderr.decode().strip()
    try:
        chart=json.loads(res.stdout)['chart']['result'][0]
        assert chart['meta']['symbol']==symbol.replace('.','-')
        assert chart['meta']['currency']=='USD'
        assert chart['meta']['instrumentType']==('ETF' if symbol in FUNDS else 'EQUITY')
        assert chart['indicators']['adjclose']
    except (AssertionError,KeyError,ValueError,TypeError):
        return symbol,'metadata mismatch'
    path.write_bytes(res.stdout)
    return symbol,'downloaded'


if __name__=='__main__':
    dates = parse(Path('data/raw/SPY.json').read_bytes(),'SPY').index
    symbols=sorted(set(FUNDS).union(*(sample(d) for d in dates[503:-2:126])))
    print(len(symbols),flush=True)
    with ThreadPoolExecutor(4) as pool:
        for name,status in pool.map(fetch,symbols):
            print(name,status,flush=True)
