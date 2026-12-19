import pytest
import json
from pathlib import Path

import numpy as np
import pandas as pd


@pytest.mark.reference
def test_unchanged_quotes_and_calendar():
    old = pd.read_csv('data/recovery/prices.csv',index_col=0)
    new = pd.read_csv('data/history/prices.csv',index_col=0)
    restored = ['AVB','LEG','TECH']
    pd.testing.assert_frame_equal(old.drop(columns=restored),new.drop(columns=restored))
    assert old[restored].isna().all().all()
    assert new[restored].gt(0).all().all()
    archive = pd.read_csv('data/history/verification.csv').pivot(index='date',columns='ticker',values='adj_close')
    pd.testing.assert_frame_equal(new[restored],archive[restored],check_names=False)
    for s in ['CTVA','OTIS','SOLV','CEG']:
        assert new[s].first_valid_index()==archive[s].first_valid_index()


@pytest.mark.reference
def test_reconciled_windows():
    a = pd.read_csv('sector_results/membership.csv')
    b = pd.read_csv('results/membership.csv')
    audit = pd.read_csv('results/training_audit.csv')
    assert len(audit)==43 and audit.shortfall.eq(0).sum()==28
    excluded = a.status.eq('incomplete training')
    pd.testing.assert_frame_equal(a[~excluded],b[~excluded])
    assert audit[['symbol','cutoff']].equals(a[excluded][['symbol','cutoff']].reset_index(drop=True))
    assert audit.status.tolist()==b.loc[excluded,'status'].tolist()
    short = audit[audit.shortfall>0]
    assert len(short)==15 and (short.window_start<short.first_quote).all()
    assert short.after.max()==494


@pytest.mark.reference
def test_comparison_design():
    old = json.loads(Path('sector.json').read_text())
    new = json.loads(Path('results/config.json').read_text())
    assert new==dict(old,training_recovery=True,file='data/history/prices.csv')
    paired = pd.read_csv('results/comparison.csv',index_col=0)
    for folder,key in [('sector_results','old_CAGR'),('results','new_CAGR')]:
        summary = pd.read_csv(folder+'/summary.csv',index_col=0)
        np.testing.assert_allclose(paired[key],summary.CAGR)
    np.testing.assert_allclose(paired.new_CAGR-paired.old_CAGR,paired.history_delta,atol=1e-12)
    assert Path('results/payouts.csv').read_bytes()==Path('sector_results/payouts.csv').read_bytes()
