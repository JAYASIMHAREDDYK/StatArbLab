"""Audit the saved expanded experiment against prices and decision-time membership."""
import numpy as np
import pandas as pd
from statarblab.universe import live_mask

prices = pd.read_csv('data/history/prices.csv',index_col=0,parse_dates=True)
summary = pd.read_csv('results/summary.csv',index_col=0)
audit = pd.read_csv('results/membership.csv')
sectors = audit[audit.status=='included'].set_index(['cutoff','symbol']).sector
for row in pd.read_csv('results/screens.csv').itertuples():
    assert sectors[row.cutoff,row.left] == sectors[row.cutoff,row.right] == row.sector
books = pd.read_csv('results/books.csv',index_col='date',parse_dates=True)
weights = pd.read_csv('results/weights.csv',index_col='date',parse_dates=True)
returns = prices.pct_change(fill_method=None).drop(columns='SPY')
for event in pd.read_csv('data/recovery/mapping.csv',parse_dates=['last']).itertuples():
    if event.last < prices.index[-1]:
        next_day = prices.index[prices.index.get_loc(event.last)+1]
        assert pd.isna(returns.at[next_day,event.symbol])
        returns.at[next_day,event.symbol] = 0
for deal in pd.read_csv('data/events/payouts.csv',parse_dates=['date']).itertuples():
    returns.at[deal.date,deal.symbol] = (deal.cash+deal.shares*deal.share_price)/deal.last_close-1
valid = live_mask(prices.index[503:-2],returns.columns)
for name,frame in weights.groupby('strategy'):
    w = frame.drop(columns='strategy')
    assert w.columns.equals(returns.columns)
    assert w.index.equals(prices.index[505:])
    assert (w.values[~valid] == 0).all()
    assert not (prices[w.columns].shift().loc[w.index].isna() & w.ne(0)).any().any()
    assert w.abs().sum(axis=1).max() <= 1.500001
    assert w.abs().max().max() <= .350001
    assert w.sum(axis=1).abs().max() < 1e-9
    r = returns.loc[w.index]
    assert not (r.isna() & w.ne(0)).any().any()
    book = books[books.strategy==name]
    net = (w*r).sum(axis=1)-book.fees-book.borrow
    np.testing.assert_allclose(net,book['return'],atol=1e-12)
    np.testing.assert_allclose((1+net).prod()**(252/len(net))-1,summary.at[name,'CAGR'],atol=1e-10)
assert 'Fold membership and exclusions' in open('results/dashboard.html').read()
assert 'Point-in-time coverage' in open('results/report.html').read()
print('Verified sector matching, membership, limits and daily P&L for',len(summary),'strategies')
