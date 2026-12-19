import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from statarblab.data import load_prices
from statarblab.models import kalman, ou, regimes, rolling
from statarblab.engine import account, walk, orders
from statarblab.risk import drawdown, robustness

C = json.loads(Path('monthly.json').read_text())


def test_actions_and_alignment(tmp_path):
    f = tmp_path/'p.csv'
    f.write_text('date,symbol,close,split,dividend\n2020-01-03,A,52,1,1\n'
                 '2020-01-01,A,100,1,0\n2020-01-02,A,50,2,0\n'
                 '2020-01-01,B,1,1,0\n2020-01-03,B,2,1,0\n')
    assert load_prices(f).A.tolist() == [100,106]
    f.write_text(f.read_text()+'2020-01-01,B,3,1,0\n')
    with pytest.raises(ValueError):
        load_prices(f)


def test_ou():
    s = [0.]
    for e in np.random.default_rng(2).normal(size=5000):
        s.append(.8*s[-1]+e)
    assert ou(s)['half_life'] == pytest.approx(-np.log(2)/np.log(.8),rel=.12)
    assert np.isinf(ou([1,2,4,8,16])['half_life'])


def test_filters():
    x = pd.Series(np.arange(50.))
    y = 1+2*x
    assert rolling(y,x,10).beta.iloc[-1] == pytest.approx(2)
    edited = y.copy()
    edited.iloc[40:] += 50
    for func in [lambda v: kalman(v,x,[0,1],1,.01),lambda v:rolling(v,x,10)]:
        pd.testing.assert_frame_equal(func(y).iloc[:41],func(edited).iloc[:41])
    pd.testing.assert_series_equal(regimes(y[:20],y)[:40],regimes(y[:20],edited)[:40])


def test_cashflows():
    w = pd.DataFrame([[.5,-.5]])
    r = pd.DataFrame([[.1,0]])
    book = account(w,r,C)
    assert book.turnover[0] == pytest.approx(2.05)
    assert book['return'][0] == pytest.approx(.05-.00205-.5*.015/12)
    assert drawdown(pd.Series([-.1,-.2])).min() == pytest.approx(-.28)


def test_orders():
    assert orders([2,1,.2,-2,-4,0],1.5,.4,3.5).tolist() == [-1,-1,0,1,0,0]


def test_walk_forward():
    prices = load_prices(C['file']).iloc[:115]
    a, ret, _, _, screen, paths = walk(prices,C)
    changed = prices.copy()
    changed.iloc[101:,0] *= 1.8
    b, *_, screen2, _ = walk(changed,C)
    pd.testing.assert_frame_equal(screen.iloc[:10],screen2.iloc[:10])
    assert (paths.decision < paths.date).all()
    assert (screen.loc[screen.selected,'q'] <= C['fdr']).all()
    assert ret.index.equals(prices.index[97:])
    for name,w in a.items():
        pd.testing.assert_frame_equal(w.loc[:prices.index[102]],b[name].loc[:prices.index[102]])
        assert w.abs().sum(axis=1).max() <= C['gross']+1e-10
        assert w.abs().max().max() <= C['asset_cap']+1e-10
        assert w.sum(axis=1).abs().max() < 1e-10
        for date, row in w.iterrows():
            i = prices.index.get_loc(date)
            hist = prices[w.columns].pct_change().iloc[i-13:i-1]
            assert (hist@row).std()*np.sqrt(12) <= C['target']+1e-10


def test_bootstrap():
    r = pd.DataFrame({'cash':np.zeros(30),'other':np.linspace(-.1,.1,30)})
    a = robustness(r,C)
    pd.testing.assert_frame_equal(a,robustness(r,C))
    assert (a.holm >= a.p).all() and a.loc['cash','p']==1
