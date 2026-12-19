import pytest
from pathlib import Path
import pandas as pd
import numpy as np
from statarblab.universe import eligible, live_mask, candidates
from expand import FUNDS, sample


@pytest.mark.reference
def test_historical_eligibility():
    prices = pd.read_csv('data/pit/prices.csv',index_col=0,parse_dates=True)
    first = eligible(prices.iloc[:504])
    last = eligible(prices.iloc[-630:-126])
    assert set(first.symbol) != set(last.symbol)
    assert (first.status=='included').sum() >= 100
    assert (first.vintage < str(first.cutoff.iloc[0].date())).all()
    assert first.symbol.is_unique
    assert set(first.symbol)==set(sample(prices.index[503]))|set(FUNDS)
    assert first.status.eq('missing history').any()
    assert live_mask(prices.index[[503]],first.symbol).all()


def test_matching():
    frame = pd.DataFrame(np.random.default_rng(42).normal(size=(40,7)),columns=list('abcdefg'))
    groups = dict(zip(frame.columns,['A']*3+['B']*2+['Broad']*2))
    pairs,family = candidates(frame,groups,1)
    assert family==4 and len(pairs)==2
    assert all(groups[a]==groups[b]!='Broad' for a,b in pairs)


@pytest.mark.reference
def test_removal():
    idx = pd.DatetimeIndex(['2019-01-03','2025-12-31'])
    state = live_mask(idx,['M','XLK'])
    assert state.tolist()==[[True,True],[False,True]]
