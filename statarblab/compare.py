"""Paired comparison with the archived, identical-date experiment."""
from pathlib import Path
import numpy as np
import pandas as pd
from .risk import robustness


def paired(out, prices, books, summary, c):
    prior = Path('sector_results' if c.get('training_recovery') else 'event_results' if c.get('sector_updates') else 'mark_results' if c.get('events') else 'prior_results')
    old = pd.read_csv(prior/'summary.csv',index_col=0)
    base = pd.read_csv(prior/'books.csv',parse_dates=['date']).pivot(
        index='date',columns='strategy',values='return')
    current = pd.DataFrame({k:v['return'] for k,v in books.items()})
    if not current.index.equals(base.index) or set(current)!=set(base):
        raise ValueError('Mismatched strategies or return dates')
    changes = robustness(current-base[current.columns],c)
    frame = pd.DataFrame(index=summary.index)
    for metric in ['CAGR','Sharpe','MDD','turnover']:
        frame['old_'+metric] = old[metric]
        frame['new_'+metric] = summary[metric]
        frame['delta_'+metric] = summary[metric]-old[metric]
    frame['mean_change'] = (current-base).mean()*c['years_factor']
    frame = frame.join(changes[['low','high','holm']])
    ledger = pd.read_csv(out/'weights.csv',index_col='date',parse_dates=True)
    terminal = []
    for event in pd.read_csv('data/recovery/mapping.csv',parse_dates=['last']).itertuples():
        if event.last>=prices.index[-1]:
            continue
        date = prices.index[prices.index.get_loc(event.last)+1]
        holdings = ledger.loc[date].set_index('strategy')[event.symbol]
        terminal.append(dict(symbol=event.symbol,date=date,**holdings.to_dict()))
    events = pd.DataFrame(terminal).set_index(['date','symbol']).sort_index()
    events.to_csv(out/'terminal_weights.csv')
    exposure = events.abs().groupby(level='date').sum().reindex(current.index,fill_value=0)
    for sign,label in [(-1,'adverse'),(1,'favorable')]:
        scenario = current+sign*.1*exposure
        frame[label] = (1+scenario).prod()**(c['years_factor']/len(current))-1
    if c.get('events'):
        from .engine import account
        weights = ledger.drop(columns='strategy')
        raw = prices[weights.columns].pct_change(fill_method=None).loc[current.index].fillna(0)
        deals = pd.read_csv(out/'payouts.csv',parse_dates=['date'])
        for name,group in ledger.groupby('strategy'):
            fixed = account(group.drop(columns='strategy'),raw,c)['return']
            frame.at[name,'sector_only'] = (1+fixed).prod()**(c['years_factor']/len(fixed))-1
        frame['sector_delta'] = frame.sector_only-frame.old_CAGR
        frame['payout_delta'] = frame.new_CAGR-frame.sector_only
        if c.get('sector_updates'):
            # Both runs use the same deal terms. Only sector eligibility changes.
            frame['mark_counterfactual'] = frame.pop('sector_only')
            if c.get('training_recovery'):
                frame['history_delta'] = frame.delta_CAGR
                frame['sector_delta'] = 0.
            else:
                frame['sector_delta'] = frame.delta_CAGR
            frame['payout_delta'] = 0.
        for e in deals.itertuples():
            raw.at[e.date,e.symbol] = e.event_return
            if e.symbol in ['ABMD','WBA']:
                raw.at[e.date,e.symbol] += {'ABMD':35,'WBA':3}[e.symbol]/e.last_close
        for name,group in ledger.groupby('strategy'):
            cap = account(group.drop(columns='strategy'),raw,c)['return']
            frame.at[name,'rights_cap'] = (1+cap).prod()**(c['years_factor']/len(cap))-1
    frame.to_csv(out/'comparison.csv')
    return frame
