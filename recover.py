"""Extract missing histories from the pinned public S&P archive."""
import hashlib
import json
from pathlib import Path
import sys
import duckdb
import pandas as pd

OUT = Path('data/recovery')
URL = 'https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/'
DIGEST = {'prices':'d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395',
          'membership_intervals':'c6397dfba383aa5eee97caaf6bed2f4a84d6f94224c1988915651086fbe8dd9a'}
ALIASES = dict(ADS='BFH',CBS='SKYD',VIAC='SKYD',CDAY='DAY',DISCA='WBD',GPS='GAP',
               CTL='LUMN',FLT='CPAY',HCP='DOC',PKI='RVTY',TMK='GL',NFX='NFX-201902')


def extract(prices, intervals):
    for key,path in zip(DIGEST,[prices,intervals]):
        with open(path,'rb') as handle:
            if hashlib.file_digest(handle,'sha256').hexdigest()!=DIGEST[key]:
                raise ValueError('Unexpected release digest')
    panel = pd.read_csv('data/pit/prices.csv',index_col=0,parse_dates=True).copy()
    prior = pd.read_csv('prior_results/membership.csv',parse_dates=['cutoff'])
    missing = prior[prior.status=='missing history']
    codes = sorted({ALIASES.get(k,k) for k in missing.symbol})
    history = duckdb.execute("""select ticker,date,adj_close,close,source from read_parquet(?)
        where ticker in (select unnest(?)) and date between '2017-01-01' and '2025-12-31'
        order by ticker,date""",[prices,codes]).df()
    spans = duckdb.execute('select * from read_parquet(?) where ticker in (select unnest(?))',
                          [intervals,codes]).df()
    spans.to_csv(OUT/'intervals.csv',index=False)
    history.to_csv(OUT/'archive.csv',index=False)
    audit = []
    for symbol,rows in missing.groupby('symbol'):
        code = ALIASES.get(symbol,symbol)
        block = history[history.ticker==code].set_index('date')
        s = block.adj_close.reindex(panel.index)
        if s.dropna().empty or s.loc[s.first_valid_index():s.last_valid_index()].isna().any() or (s<=0).any():
            raise ValueError(symbol)
        matched = spans[spans.ticker==code]
        overlap = sum(((matched.start<=d)&(matched.end.isna()|(matched.end>d))).any() for d in rows.cutoff)
        audit.append(dict(symbol=symbol,archive=code,source='/'.join(block.source.unique()),
                          first=s.first_valid_index(),last=s.last_valid_index(),sessions=s.count(),
                          sampled=len(rows),confirmed=overlap,max_move=s.pct_change(fill_method=None).abs().max()))
        panel[symbol] = s
    pd.DataFrame(audit).to_csv(OUT/'mapping.csv',index=False)
    panel.to_csv(OUT/'prices.csv')


if __name__=='__main__':
    extract(*sys.argv[1:])
