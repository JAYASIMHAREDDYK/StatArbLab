"""As-of membership, vintage sector maps and sparse price panels."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from expand import ROOT, FUNDS, membership, sample

SECTORS = dict(zip('XLK XLF XLE XLP XLV XLI XLU XLB XLRE XLY'.split(),
    ['Information Technology','Financials','Energy','Consumer Staples','Health Care',
     'Industrials','Utilities','Materials','Real Estate','Consumer Discretionary']))
SECTORS.update(QQQ='Broad',IWM='Broad')


def assemble(c):
    calendar = pd.read_csv('data/daily.csv',parse_dates=['date']).query("symbol=='SPY'").date
    dates = pd.DatetimeIndex(calendar)
    symbols = set(FUNDS+['SPY'])
    for day in dates[c['train']-1:-2:c['test']]:
        symbols.update(sample(day))
    values = {}
    for symbol in sorted(symbols):
        path = Path('data/raw')/(symbol+'.json')
        if not path.exists():
            continue
        payload = json.loads(path.read_bytes())['chart']['result'][0]
        meta = payload['meta']
        if meta['symbol'] != symbol.replace('.','-') or meta['currency']!='USD':
            raise ValueError(symbol)
        idx = pd.to_datetime(payload['timestamp'],unit='s',utc=True).tz_convert(
            'America/New_York').tz_localize(None).normalize()
        s = pd.Series(payload['indicators']['adjclose'][0]['adjclose'],index=idx)
        values[symbol] = s.reindex(dates)
    panel = pd.DataFrame(values)
    if (panel<=0).any().any() or np.isinf(panel).any().any():
        raise ValueError('Invalid prices')
    panel.to_csv(c['file'])
    return panel


def snapshot(day):
    key = max(k for k in json.loads((ROOT/'sectors.json').read_text()) if k<str(day.date()))
    df = pd.read_csv(ROOT/f'{key}.csv')
    return key,dict(zip(df.Symbol.str.replace('-','.',regex=False),df.iloc[:,2].str.strip()))


def eligible(train,events=False,sector_updates=False):
    cutoff = train.index[-1]
    vintage, sectors = snapshot(cutoff)
    patches = {}
    if events:
        changes = pd.read_csv('data/events/sectors.csv',parse_dates=['asof'])
        patches = {row.symbol:row for row in changes.itertuples() if row.asof<=cutoff}
    if sector_updates:
        extra = pd.read_csv(ROOT/'sector_updates.csv',parse_dates=['published','asof'])
        patches.update({row.symbol:row for row in extra.itertuples()
                        if max(row.published,row.asof)<=cutoff})
    records = []
    for symbol in sample(cutoff)+FUNDS:
        sector = SECTORS.get(symbol,sectors.get(symbol))
        date = vintage
        if symbol in patches and pd.isna(sector):
            sector = patches[symbol].sector
            date = str(patches[symbol].asof.date())
        reason = ('missing history' if symbol not in train else
                  'incomplete training' if train[symbol].isna().any() else
                  'missing sector' if not sector or pd.isna(sector) else 'included')
        records.append((cutoff,date,symbol,sector,reason))
    return pd.DataFrame(records,columns=['cutoff','vintage','symbol','sector','status'])


def live_mask(decisions, names):
    sets = membership().tickers.reindex(decisions,method='ffill').map(lambda v:set(v.split(',')))
    return np.array([[s in group or s in FUNDS for s in names] for group in sets])


def candidates(train,sectors,limit):
    corr = train.diff().corr()
    pool = {}
    for i,a in enumerate(train):
        for b in train.columns[i+1:]:
            if sectors[a]==sectors[b] and sectors[a]!='Broad':
                pool.setdefault(sectors[a],[]).append((corr.at[a,b],a,b))
    pairs = [(a,b) for group in pool.values() for _,a,b in sorted(group,reverse=True)[:limit]]
    return pairs,sum(map(len,pool.values()))


def terminal_marks(fold, mapping):
    """Validate contiguous histories and mark terminal cash only after quotes cease."""
    for symbol in fold.columns[fold.isna().any()]:
        if symbol not in mapping or fold[symbol].last_valid_index()!=mapping[symbol]:
            raise ValueError(f'Unverified terminal gap for {symbol}')
        if fold.loc[:mapping[symbol],symbol].isna().any():
            raise ValueError(f'Interior gap for {symbol}')
    return fold.ffill()


def walk_pit(prices,c,out):
    from .engine import walk
    n, step = c['train'],c['test']
    chunks, logs, screens, paths, probs = {}, [], [], [], []
    terminals = {}
    if c.get('recovery'):
        terminals = pd.read_csv('data/recovery/mapping.csv',index_col='symbol',
                                parse_dates=['last'])['last'].to_dict()
    for i in range(n,len(prices)-1,step):
        audit = eligible(prices.iloc[i-n:i],c.get('events',False),c.get('sector_updates',False))
        logs.append(audit)
        sectors = audit[audit.status=='included'].set_index('symbol').sector.to_dict()
        names = sorted(sectors)
        fold = prices.iloc[i-n:i+step+1][names+[c['benchmark']]]
        executable = fold[names].iloc[n:-1].notna().to_numpy()
        observed = fold[names].iloc[n-1:-2].notna().to_numpy()
        fold = terminal_marks(fold,terminals)
        pairs, family = candidates(np.log(fold[names].iloc[:n]),sectors,c['per_sector'])
        mask = live_mask(fold.index[n-1:-2],names) & observed
        w,_,_,prob,stats,diag = walk(fold,dict(c,candidates=pairs,family=family,mask=mask,executable=executable))
        stats['sector'] = stats.left.map(sectors)
        stats['family'] = family
        stats['eligible'] = len(names)
        stats['removed'] = (~mask[-1]).sum()
        screens.append(stats)
        paths.append(diag)
        probs.append(prob)
        for name,frame in w.items():
            chunks.setdefault(name,[]).append(frame)
        print(fold.index[n-1],len(names),len(pairs),flush=True)
    audit = pd.concat(logs,ignore_index=True)
    audit.to_csv(out/'membership.csv',index=False)
    if c.get('sector_updates'):
        prior = pd.read_csv('event_results/membership.csv',parse_dates=['cutoff'])
        updates = audit.merge(prior[['cutoff','symbol','status']],on=['cutoff','symbol'],
                              suffixes=('','_before'),validate='one_to_one')
        changes = updates[updates.status_before.eq('missing sector')].merge(
            pd.read_csv(ROOT/'sector_updates.csv'),on=['symbol','sector'],validate='many_to_one')
        if len(changes)!=23 or not changes.status.eq('included').all():
            raise ValueError('Incomplete sector reconciliation')
        changes.to_csv(out/'sector_changes.csv',index=False)
    if c.get('training_recovery'):
        previous = pd.read_csv('sector_results/membership.csv',parse_dates=['cutoff'])
        original = pd.read_csv('data/recovery/prices.csv',index_col=0,parse_dates=True)
        feed = pd.read_csv('data/history/verification.csv').groupby('ticker').source.first()
        rows = []
        for row in previous[previous.status=='incomplete training'].itertuples():
            sym = row.symbol
            dates = prices.loc[:row.cutoff].index[-n:]
            before = original.loc[dates,sym].count()
            after = prices.loc[dates,sym].count()
            status = audit.loc[(audit.cutoff==row.cutoff)&(audit.symbol==sym),'status'].item()
            rows.append(dict(symbol=sym,cutoff=row.cutoff,window_start=dates[0],before=before,
                             after=after,shortfall=n-after,first_quote=prices[sym].first_valid_index(),
                             feed=feed[sym],status=status))
        pd.DataFrame(rows).to_csv(out/'training_audit.csv',index=False)
    assets = prices.columns.drop(c['benchmark'])
    weights = {name:pd.concat(parts).reindex(columns=assets).fillna(0) for name,parts in chunks.items()}
    returns = prices.pct_change(fill_method=None).loc[weights['static'].index]
    benchmark = returns.pop(c['benchmark'])
    missing = returns.isna()
    for sym,day in terminals.items():
        if day in prices.index and day<prices.index[-1]:
            next_day = prices.index[prices.index.get_loc(day)+1]
            if next_day in returns.index:
                missing.at[next_day,sym] = False
    if any((w.ne(0)&missing).any().any() for w in weights.values()):
        raise ValueError('Unpriced holding outside verified terminal cash events')
    if c.get('events'):
        payouts = pd.read_csv('data/events/payouts.csv',parse_dates=['date','last_date'])
        for e in payouts.itertuples():
            if terminals[e.symbol]!=e.last_date or prices.index[prices.index.get_loc(e.last_date)+1]!=e.date:
                raise ValueError(f'Invalid settlement date for {e.symbol}')
            returns.at[e.date,e.symbol] = (e.cash+e.shares*e.share_price)/e.last_close-1
        payouts.to_csv(out/'payouts.csv',index=False)
    return weights,returns.fillna(0),benchmark,pd.concat(probs),pd.concat(screens),pd.concat(paths)
