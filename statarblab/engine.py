import numpy as np
import pandas as pd
from .data import transform
from .models import kalman, rolling, screen, regimes, pca_residuals, zscore


def orders(z, entry, exit, stop):
    if not 0 <= exit < entry < stop:
        raise ValueError("Require 0 <= exit < entry < stop")
    state, out = 0, []
    for v in z:
        if not np.isfinite(v) or abs(v) >= stop or (state and state*v >= -exit):
            state = 0
        elif not state and abs(v) >= entry:
            state = -np.sign(v)
        out.append(state)
    return np.array(out)


def constrain(w, history, c):
    w = np.asarray(w, float).copy()
    if not np.isfinite(w).all():
        raise ValueError("Invalid weights")
    w -= w.mean()
    if abs(w).sum() < 1e-10:
        return w*0
    w /= abs(w).sum()
    vol = np.std(history.to_numpy()@w, ddof=1)*np.sqrt(c['years_factor'])
    scale = min(c['gross'], c['asset_cap']/abs(w).max(), c['target']/max(vol, 1e-10))
    w *= scale
    if abs(w.sum()) > c['net'] + 1e-10:
        raise ValueError("Net exposure exceeded")
    return w


def walk(prices, c):
    benchmark = prices[c['benchmark']].pct_change()
    logs, _, ret = transform(prices.drop(columns=c['benchmark']))
    n, step, k = c['train'], c['test'], c['window']
    if n < c['hedge'] + k + 2 or len(logs) <= n+2 or step < 1 or k < 2:
        raise ValueError("Insufficient history or invalid windows")
    chunks, screens, diagnostics, probabilities = {}, [], [], []
    for i in range(n, len(logs)-1, step):
        # Decision at i-1, execution at i, first realized return at i+1.
        train = logs.iloc[i-n:i]
        panel = logs.iloc[i-n:min(i+step-1, len(logs)-2)]
        dates = logs.index[i+1:i+1+step]
        m = len(dates)
        stats = screen(train, c)
        stats['cutoff'] = train.index[-1]
        stats['ranked'] = False
        stats.loc[stats[(stats.beta > 0) & (stats.half_life <= c['max_half'])].nsmallest(
            c['pairs'], 'eg').index, 'ranked'] = True
        screens.append(stats)
        market = benchmark.loc[panel.index].fillna(0)
        prob = regimes(market.loc[train.index], market).iloc[-m:]
        probabilities.extend(prob)
        names = ['strict','static','rolling','kalman','pca','reversal','cash']
        names += [f'entry_{v}' for v in c['entries']]
        raw = {name: np.zeros((m, logs.shape[1])) for name in names}
        mask = c.get('mask',np.ones((m,logs.shape[1]),dtype=bool))
        for row in stats[stats.ranked | stats.selected].itertuples():
            y, x = panel[row.left], panel[row.right]
            cols = logs.columns.get_indexer([row.left, row.right])
            h = c['hedge']
            initial = rolling(y, x, h).iloc[h].values
            noise = np.var(y.iloc[:h]-initial[1]*x.iloc[:h])
            paths = dict(static=pd.DataFrame(dict(alpha=row.alpha, beta=row.beta), index=y.index),
                         rolling=rolling(y, x, h),
                         kalman=kalman(y.iloc[h:], x.iloc[h:], initial, max(noise,1e-10), c['drift']))
            for model, path in paths.items():
                s = y-path.alpha-path.beta*x
                z = zscore(s, k).iloc[-m:]
                b = path.beta.iloc[-m:].to_numpy()
                diagnostics.append(pd.DataFrame(dict(fold=train.index[-1], date=dates, decision=z.index, model=model,
                    pair=f'{row.left}/{row.right}', beta=b, spread=s.iloc[-m:].values, z=z.values)))
                variants = {model:c['entry']} if row.ranked else {}
                if model == 'static':
                    if row.selected:
                        variants['strict'] = c['entry']
                    if row.ranked:
                        variants.update({f'entry_{v}':v for v in c['entries']})
                for name, entry in variants.items():
                    signal = orders(z, entry, c['exit'], c['stop'])
                    signal[~mask[:,cols].all(axis=1)] = 0
                    legs = np.column_stack([signal,-signal*b])/(1+abs(b[:,None]))
                    # Equal sleeve budgets, scaled inversely to trailing pair risk.
                    for t, leg in enumerate(legs):
                        hist = ret.iloc[i+t-k:i+t, cols].to_numpy()
                        raw[name][t,cols] += leg/max(np.std(hist@leg), 1e-6)
        r = panel.diff().iloc[1:]
        residual = pca_residuals(train.diff().dropna(), r, c['components'])
        scores = zscore(residual.cumsum(), k).iloc[-m:]
        raw['pca'] = np.column_stack([orders(scores[a], c['entry'], c['exit'], c['stop'])
                                     for a in scores])
        raw['reversal'] = -r.iloc[-m:].rank(axis=1).values
        for period in c.get('refresh',[]):
            # Freeze sleeve targets between scheduled reviews, exit on loss of membership.
            frozen = np.zeros_like(raw['static'])
            for t in range(m):
                if t % period == 0:
                    frozen[t] = raw['static'][t]
                elif np.all(mask[t] == mask[t-1]):
                    frozen[t] = frozen[t-1]
            raw[f'refresh_{period}'] = frozen
        for name, arr in raw.items():
            weights = np.zeros_like(arr)
            for t,w in enumerate(arr):
                live = mask[t] & c.get('executable',mask)[t]
                hist = ret.iloc[i+t-k:i+t].loc[:,live]
                weights[t,live] = constrain(w[live], hist, c)
            chunks.setdefault(name, []).append(pd.DataFrame(weights,index=dates,columns=logs.columns))
    weights = {name:pd.concat(v) for name,v in chunks.items()}
    idx = weights['static'].index
    return (weights, ret.loc[idx], benchmark.loc[idx], pd.Series(probabilities,index=idx),
            pd.concat(screens), pd.concat(diagnostics) if diagnostics else pd.DataFrame())


def account(weights, returns, c):
    """Close-to-close, drift-aware turnover. Fees charged on beginning NAV."""
    prior = np.zeros(weights.shape[1])
    rows = []
    fee = c['cost_bps']/1e4
    for t, (w, r) in enumerate(zip(weights.values, returns.loc[weights.index].values)):
        turnover = abs(w-prior).sum()
        borrow = -w.clip(max=0).sum()*c['borrow_bps']/1e4/c['years_factor']
        if t == len(weights)-1:
            turnover += abs(w*(1+r)).sum()
        pnl = w@r - fee*turnover - borrow
        if pnl <= -1:
            raise ValueError("Portfolio insolvent")
        prior = w*(1+r)/(1+pnl)
        rows.append([pnl, turnover, fee*turnover, borrow, abs(w).sum(), w.sum()])
    return pd.DataFrame(rows,index=weights.index,columns=['return','turnover','fees','borrow','gross','net'])
