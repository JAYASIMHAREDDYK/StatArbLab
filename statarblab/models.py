from itertools import combinations
import warnings

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.decomposition import PCA
from statsmodels.api import OLS, add_constant
from statsmodels.stats.diagnostic import breaks_cusumolsresid
from statsmodels.stats.multitest import multipletests
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.stattools import adfuller, coint, kpss
from statsmodels.tsa.vector_ar.vecm import coint_johansen


def ols(y, x):
    return np.asarray(OLS(y, add_constant(x, has_constant='add')).fit().params)


def ou(s):
    """Conditional Gaussian MLE, one observation per unit of time."""
    v = np.asarray(s)
    a, phi = ols(v[1:], v[:-1])
    if not 0 < phi < 1:
        return dict(theta=np.nan, mu=np.nan, sigma=np.nan, half_life=np.inf)
    theta = -np.log(phi)
    variance = np.mean((v[1:] - a - phi * v[:-1]) ** 2)
    return dict(theta=theta, mu=a/(1-phi), sigma=np.sqrt(2*theta*variance/(1-phi**2)),
                half_life=np.log(2)/theta)


def screen(train, cfg):
    rows = []
    for left, right in cfg.get('candidates', combinations(train, 2)):
        y, x = train[left], train[right]
        a, b = ols(y, x)
        s = y - a - b*x
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', np.exceptions.ComplexWarning)
            j = coint_johansen(train[[left, right]], 0, 1)
        if np.iscomplex(np.real_if_close(j.eig)).any():
            raise ArithmeticError('Complex Johansen roots')
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', InterpolationWarning)
            kp = kpss(s, regression='c', nlags='auto', result_object=False)[1]
        rows.append(dict(left=left, right=right, alpha=a, beta=b,
                         correlation=y.diff().corr(x.diff()), adf=adfuller(s, result_object=False)[1],
                         kpss=kp, eg=coint(y, x)[1], trace=j.lr1[0],
                         trace95=j.cvt[0, 1], break_p=breaks_cusumolsresid(s.values, ddof=2)[1],
                         **ou(s)))
    table = pd.DataFrame(rows)
    table['q'] = multipletests(
        np.r_[table.eg, np.ones(cfg.get('family',len(table))-len(table))],
        method='fdr_by')[1][:len(table)]
    eligible = (table.q <= cfg['fdr']) & (table.beta > 0) & (table.half_life <= cfg['max_half'])
    table['selected'] = False
    table.loc[table[eligible].nsmallest(cfg['pairs'], 'q').index, 'selected'] = True
    return table


def rolling(y, x, window):
    b = y.rolling(window).cov(x) / x.rolling(window).var()
    return pd.DataFrame({'alpha': y.rolling(window).mean()-b*x.rolling(window).mean(),
                         'beta': b}).shift()


def kalman(y, x, initial, noise, drift):
    state, cov = np.array(initial), np.eye(2)*noise
    estimates = []
    for yi, xi in zip(y, x):
        estimates.append(state.copy())
        h = np.array([1., xi])
        cov = cov + drift*noise*np.eye(2)
        gain = cov@h / (h@cov@h + noise)
        state = state + gain*(yi-h@state)
        cov = cov - np.outer(gain, h@cov)
    return pd.DataFrame(estimates, index=y.index, columns=['alpha', 'beta'])


def zscore(s, window):
    past = s.shift().rolling(window)
    return (s-past.mean())/past.std().replace(0, np.nan)


def pca_residuals(train, returns, components):
    model = PCA(n_components=components, svd_solver='full').fit(train)
    return returns - model.inverse_transform(model.transform(returns))


def regimes(train, series):
    """Two-state Gaussian HMM with fixed persistence and training-only emission MLE."""
    scale = max(train.std(), 1e-10)
    transition = np.array([[.95, .05], [.05, .95]])

    def filter_path(values, ratio):
        likelihood = norm.pdf(np.asarray(values)[:, None], scale=scale*np.array([1/ratio, ratio]))
        p = np.array([.5, .5])
        path, ll = [], 0.
        for obs in likelihood:
            joint = (p@transition)*np.maximum(obs, 1e-300)
            ll += np.log(joint.sum())
            p = joint/joint.sum()
            path.append(p[1])
        return ll, path

    ratio = max([1.15, 1.5, 2., 3.], key=lambda r: filter_path(train, r)[0])
    return pd.Series(filter_path(series, ratio)[1], index=series.index)
