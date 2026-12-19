"""Download and validate a fixed USD universe, using cached responses when available."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

import numpy as np
import pandas as pd

STOCKS = 'AAPL MSFT JPM BAC XOM CVX KO PEP HD LOW'.split()
ETFS = 'QQQ IWM XLK XLF XLE XLP SPY'.split()
URL = 'https://query2.finance.yahoo.com/v8/finance/chart/{}?range=10y&interval=1d'


def parse(payload, symbol):
    chart = json.loads(payload)['chart']['result'][0]
    meta = chart['meta']
    kind = 'ETF' if symbol in ETFS else 'EQUITY'
    if (meta['symbol'],meta['currency'],meta['instrumentType']) != (symbol,'USD',kind):
        raise ValueError(f'Unexpected metadata for {symbol}')
    dates = pd.to_datetime(chart['timestamp'],unit='s',utc=True).tz_convert(
        meta['exchangeTimezoneName']).tz_localize(None).normalize()
    fields = chart['indicators']
    frame = pd.DataFrame(dict(adj_close=fields['adjclose'][0]['adjclose'],
                              close=fields['quote'][0]['close']),index=dates)
    frame = frame.sort_index().loc['2017-01-01':'2025-12-31']
    if frame.index.has_duplicates or len(frame)<2200:
        raise ValueError(f'Invalid history for {symbol}')
    frame = frame.dropna()
    if not np.isfinite(frame.values).all() or (frame<=0).any().any():
        raise ValueError(f'Invalid prices for {symbol}')
    return frame


def main():
    cache = Path('data/raw')
    cache.mkdir(exist_ok=True,parents=True)
    frames, manifest = {}, []
    for symbol in ['SPY']+STOCKS+ETFS[:-1]:
        path = cache/f'{symbol}.json'
        if not path.exists():
            time.sleep(.6)
            data = subprocess.check_output(['curl','-fsSL','--max-time','45','--retry','2',
                                            '-A','Mozilla/5.0',URL.format(symbol)])
            parse(data,symbol)
            path.write_bytes(data)
        data = path.read_bytes()
        f = frames[symbol] = parse(data,symbol)
        manifest.append(dict(symbol=symbol,kind='ETF' if symbol in ETFS else 'stock',
            url=URL.format(symbol),sha256=hashlib.sha256(data).hexdigest(),rows=len(f),
            adjusted_rows=int((abs(f.close-f.adj_close)>.0001).sum()),
            max_absolute_return=f.adj_close.pct_change().abs().max()))
        print(symbol,len(f),flush=True)
    panel = pd.DataFrame({s:f.adj_close for s,f in frames.items()}).dropna()
    if len(panel)<.99*len(frames['SPY']):
        raise ValueError('Too many missing sessions')
    panel.rename_axis('date').reset_index().melt('date',var_name='symbol',
        value_name='adj_close').to_csv('data/daily.csv',index=False)
    pd.DataFrame(manifest).to_csv('data/sources.csv',index=False)
    print(panel.shape,panel.index[[0,-1]])


if __name__ == '__main__':
    main()
