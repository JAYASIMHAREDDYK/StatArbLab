import numpy as np
import pandas as pd


def load_prices(path):
    """Long CSV with UTC timestamps. Actions apply on the ex-date."""
    frame = pd.read_csv(path)
    frame['date'] = pd.to_datetime(frame.date, utc=True, errors='raise')
    if frame[['date', 'symbol']].isna().any().any():
        raise ValueError("Missing timestamp or symbol")
    frame = frame.drop_duplicates().sort_values('date')
    if frame.duplicated(['date', 'symbol']).any():
        raise ValueError("Conflicting quotes")
    field = 'adj_close' if 'adj_close' in frame else 'close'
    values = frame[field].astype(float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError("Prices must be positive and finite")
    if field == 'close':
        split = frame.get('split', pd.Series(1., index=frame.index))
        cash = frame.get('dividend', pd.Series(0., index=frame.index))
        if (split <= 0).any() or not np.isfinite([split, cash]).all():
            raise ValueError("Invalid corporate actions")
        prior = values.groupby(frame.symbol).shift()
        growth = ((values * split + cash) / prior).where(prior.notna(), 1.)
        if (growth <= 0).any():
            raise ValueError("Nonpositive total return factor")
        values = growth.groupby(frame.symbol).cumprod() * values.groupby(frame.symbol).transform('first')
    panel = frame.assign(price=values).pivot(index='date', columns='symbol', values='price')
    return panel.sort_index().dropna()


def transform(prices):
    logs = np.log(prices)
    return logs, logs.diff(), prices.pct_change(fill_method=None)
