import pytest
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from daily import parse, STOCKS, ETFS
from statarblab.data import load_prices
from statarblab.engine import walk


@pytest.mark.reference
def test_daily_source():
    panel = load_prices('data/daily.csv')
    assert panel.shape == (2262,17)
    assert set(panel) == set(STOCKS+ETFS)
    for row in pd.read_csv('data/sources.csv').itertuples():
        data = Path(f'data/raw/{row.symbol}.json').read_bytes()
        assert hashlib.sha256(data).hexdigest() == row.sha256
        source = parse(data,row.symbol)
        assert panel.index.tz_localize(None).equals(source.index)
        np.testing.assert_allclose(panel[row.symbol],source.adj_close,rtol=1e-12)
        assert not np.allclose(source.close,source.adj_close)


@pytest.mark.reference
def test_daily_execution_lag():
    c = json.loads(Path('daily.json').read_text())
    prices = load_prices(c['file']).iloc[:515][['SPY','MSFT','AAPL','QQQ','JPM']]
    w, _, _, _, screen, _ = walk(prices,c)
    changed = prices.copy()
    changed.iloc[508:,1] *= 1.25
    other, _, _, _, checks, _ = walk(changed,c)
    pd.testing.assert_frame_equal(screen, checks)
    for name in w:
        pd.testing.assert_frame_equal(w[name].iloc[:5],other[name].iloc[:5])
