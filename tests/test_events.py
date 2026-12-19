import pytest
import numpy as np
import pandas as pd
from statarblab.universe import eligible


@pytest.mark.reference
def test_only_requested_sector_changes():
    price = pd.read_csv('data/recovery/prices.csv',index_col=0,parse_dates=True)
    changes = []
    for i in range(504,len(price)-1,126):
        train = price.iloc[i-504:i]
        old = eligible(train)
        new = eligible(train,events=True)
        delta = old.status!=new.status
        assert old.loc[delta,'status'].eq('missing sector').all()
        assert new.loc[delta,'status'].eq('included').all()
        assert (new.vintage<=str(train.index[-1].date())).all()
        changes.extend(new.loc[delta,'symbol'])
    assert sorted(changes)==['ABMD']*3+['FLT']*3+['VIAC']


@pytest.mark.reference
def test_event_math_and_exposure():
    marks = pd.read_csv('mark_results/terminal_weights.csv',index_col=['date','symbol'])
    events = pd.read_csv('data/events/payouts.csv',index_col=['date','symbol'])
    assert len(events)==16 and events.index.equals(marks[marks.ne(0).any(axis=1)].index)
    np.testing.assert_allclose(events.cash+events.shares*events.share_price,events.value)
    np.testing.assert_allclose(events.value/events.last_close-1,events.event_return)
    assert events.right.dropna().tolist()==['CVR','DAP']
    assert events.loc[('2025-08-28','WBA'),'value']==11.45


@pytest.mark.reference
def test_paired_experiment():
    tab = pd.read_csv('sector_results/comparison.csv',index_col=0)
    prev = pd.read_csv('event_results/summary.csv',index_col=0)
    np.testing.assert_allclose(tab.old_CAGR,prev.CAGR)
    np.testing.assert_allclose(tab.new_CAGR-tab.old_CAGR,tab.sector_delta+tab.payout_delta,atol=1e-12)
