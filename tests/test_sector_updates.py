import pytest
import json
from pathlib import Path

import numpy as np
import pandas as pd
from statarblab.universe import eligible


@pytest.mark.reference
def test_sector_audit():
    old = pd.read_csv('event_results/membership.csv')
    new = pd.read_csv('sector_results/membership.csv')
    names = old.status.eq('missing sector')
    assert names.sum()==23 and old[names].symbol.nunique()==17
    pd.testing.assert_frame_equal(old[~names],new[~names])
    assert new[names].status.eq('included').all()
    assert new[names].sector.notna().all()
    assert not new.status.eq('missing sector').any()
    evidence = pd.read_csv('sector_results/sector_changes.csv')
    assert (evidence.published<=evidence.cutoff).all()
    assert (evidence['asof']<=evidence.cutoff).all()
    assert evidence.source.str.startswith('https://').all()
    assert set(zip(evidence.symbol,evidence.cutoff))==set(zip(old[names].symbol,old[names].cutoff))


@pytest.mark.reference
def test_no_future_patch(monkeypatch):
    prices = pd.read_csv('data/recovery/prices.csv',parse_dates=True,index_col=0)
    train = prices.iloc[:504]
    assert eligible(train,True,True).set_index('symbol').at['KEYS','sector']=='Information Technology'
    original = pd.read_csv
    def later(path,**kwargs):
        frame = original(path,**kwargs)
        if Path(path).name=='sector_updates.csv':
            frame.loc[frame.symbol=='KEYS','published'] = train.index[-1]+pd.Timedelta(days=1)
        return frame
    monkeypatch.setattr(pd,'read_csv',later)
    assert eligible(train,True,True).set_index('symbol').at['KEYS','status']=='missing sector'


@pytest.mark.reference
def test_same_design():
    c = json.loads(Path('sector_results/config.json').read_text())
    assert c.pop('sector_updates')
    assert c==json.loads(Path('event_results/config.json').read_text())
    pd.testing.assert_frame_equal(pd.read_csv('event_results/payouts.csv'),pd.read_csv('sector_results/payouts.csv'))
    base = pd.read_csv('event_results/books.csv')
    new = pd.read_csv('sector_results/books.csv')
    assert base[['strategy','date']].equals(new[['strategy','date']])
    assert np.isfinite(new['return']).all()
