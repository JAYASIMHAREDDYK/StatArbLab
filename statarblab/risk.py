import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests


def drawdown(r):
    nav = (1+r).cumprod()
    return nav/nav.cummax().clip(lower=1)-1


def ratio(a, b):
    return a/b if b > 1e-12 else np.nan


def risk(book, market, c):
    r = book['return']
    f, w = c['years_factor'], c['window']
    cagr = (1+r).prod()**(f/len(r))-1
    loss = -drawdown(r).min()
    q = r.quantile(.05)
    rolling = pd.DataFrame(dict(vol=r.rolling(w).std()*np.sqrt(f),
        beta=r.rolling(w).cov(market)/market.rolling(w).var(), drawdown=drawdown(r),
        equity=c['capital']*(1+r).cumprod()))
    return dict(CAGR=cagr, Sharpe=ratio(r.mean()*np.sqrt(f), r.std()),
        Sortino=ratio(r.mean()*np.sqrt(f), np.sqrt(np.mean(r.clip(upper=0)**2))),
        MDD=loss, Calmar=ratio(cagr, loss), VaR95=-q, ES95=-r.nsmallest(int(np.ceil(.05*len(r)))).mean(),
        beta=ratio(r.cov(market), market.var()), turnover=book.turnover.mean()*f,
        active=(book.gross>0).mean(), fees=book.fees.mean()*f,
        borrow=book.borrow.mean()*f), rolling


def robustness(returns, c):
    rng = np.random.default_rng(c['seed'])
    n, b, size = len(returns), c['block'], c['simulations']
    starts = rng.integers(n, size=(size, (n+b-1)//b))
    idx = ((starts[:,:,None]+np.arange(b))%n).reshape(size,-1)[:,:n]
    shocks = rng.standard_t(5, size=(size, c['years_factor']))*np.sqrt(3/5)
    rows = {}
    for name, r in returns.items():
        boot = r.values[idx].mean(axis=1)
        p = (1+np.sum(boot-r.mean() >= r.mean()))/(size+1)
        lo, hi = np.quantile(boot*c['years_factor'], [.025,.975])
        stress = np.prod(1+np.maximum(-1, 2*r.std()*shocks), axis=1)-1
        rows[name] = dict(low=lo, high=hi, p=p, stress05=np.quantile(stress,.05))
    result = pd.DataFrame(rows).T
    result['holm'] = multipletests(result.p, method='holm')[1]
    return result
