"""Extract adjusted series for the prior run's incomplete windows, with no imputation."""
from pathlib import Path
import hashlib
import sys
import duckdb
import numpy as np
import pandas as pd
from recover import DIGEST

ROOT = Path('data/history')


def build(path):
    with open(path,'rb') as handle:
        if hashlib.file_digest(handle,'sha256').hexdigest()!=DIGEST['prices']:
            raise ValueError('Price archive checksum mismatch')
    old = pd.read_csv('data/recovery/prices.csv',index_col=0,parse_dates=True)
    prior = pd.read_csv('sector_results/membership.csv',parse_dates=['cutoff'])
    missing = prior[prior.status=='incomplete training']
    symbols = sorted(missing.symbol.unique())
    history = duckdb.execute("""SELECT ticker,date,adj_close,source FROM read_parquet(?)
        WHERE ticker IN (SELECT unnest(?)) AND date BETWEEN '2017-01-01' AND '2025-12-31'
        ORDER BY ticker,date""",[path,symbols]).df()
    history.to_csv(ROOT/'verification.csv',index=False)
    updated = old.copy()
    for sym in symbols:
        source = history[history.ticker==sym].set_index('date').adj_close
        if not np.isfinite(source).all() or (source<=0).any():
            raise ValueError(sym)
        if old[sym].isna().all():
            if not source.index.equals(old.index):
                raise ValueError(f'Incomplete replacement for {sym}')
            updated[sym] = source
        elif not source.index.equals(old[sym].dropna().index):
            raise ValueError(f'Investigate coverage discrepancy for {sym}')
    updated.to_csv(ROOT/'prices.csv')
    print(updated[symbols].count())


if __name__=='__main__':
    build(sys.argv[1])
