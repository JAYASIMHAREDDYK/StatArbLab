from html import escape
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def render(out, prices, books, stats, paths, summary, costs, regimes, c):
    dates = books['static'].index
    pit = c.get('pit',False)
    coverage = ''
    history = c.get('training_recovery',False)
    if history:
        windows = pd.read_csv(out/'training_audit.csv')
        restoration = windows.groupby('symbol').agg(
            windows=('cutoff','size'),first_quote=('first_quote','first'), feed=('feed','first'),
            max_sessions=('after','max'),min_shortfall=('shortfall','min'),
            restored=('status',lambda group:group.eq('included').sum()))
    updated = c.get('sector_updates',False)
    if updated:
        additions = pd.read_csv(out/'sector_changes.csv',parse_dates=['cutoff'])
        previous = pd.read_csv('sector_results/membership.csv' if history else 'event_results/membership.csv',parse_dates=['cutoff'])
        previous_counts = previous.query("status=='included'").groupby('cutoff').size()
    recovered = c.get('recovery',False)
    if recovered:
        from .compare import paired
        paired_results = paired(out,prices,books,summary,c)
    if pit:
        audit = pd.read_csv(out/'membership.csv',parse_dates=['cutoff'])
        counts = pd.crosstab(audit.cutoff,audit.status)
        included = sorted(audit.loc[audit.status=='included','symbol'].unique())
        prices = prices[included+[c['benchmark']]]
        focus = list(dict.fromkeys(stats.loc[stats.ranked,'left'].tolist()+
                                   stats.loc[stats.ranked,'right'].tolist()))[:10]
        focus += [c['benchmark']]
        sectors = stats.groupby('sector').agg(tested=('eg','size'),ranked=('ranked','sum'),
                                              strict=('selected','sum'),min_q=('q','min'))
    fig = make_subplots(rows=10 if updated else 9 if recovered else 8 if pit else 6, cols=2, vertical_spacing=.036, horizontal_spacing=.09,
        subplot_titles=['Net portfolio value','Drawdown','First ranked symbols · base 100' if pit else 'Indexed prices · start = 100',
        'Log return correlation','Engle–Granger · adjusted p by fold','Spread distribution',
        'Hedge slope at decision','Spread vs next change · same fold','Rolling volatility','Rolling market beta',
        'Net CAGR by trading fee (bps per side)', 'Holm-adjusted p · positive mean return']+
        (['Annual one-way turnover · × NAV','Fold membership and exclusions',
          'Ranked pairs by sector','Refresh comparison · net CAGR'] if pit else [])+
        (['CAGR before and after updates','CAGR change · percentage points'] if recovered else [])+
        (['Eligible instruments at each cutoff','Recovered and short windows by ticker' if history else 'Newly classified observations by sector'] if updated else []))
    if updated:
        for label,series in [('Prior universe',previous_counts),('Updated universe',counts.included)]:
            fig.add_trace(go.Scatter(x=series.index,y=series,mode='lines+markers',name=label),10,1)
        if history:
            for field,label,color in [('included','Recovered','#21877b'),('incomplete training','Short history','#d07c32')]:
                bars = windows.loc[windows.status==field].groupby('symbol').size()
                fig.add_trace(go.Bar(x=bars,y=bars.index,orientation='h',marker_color=color,
                    name=label,hovertemplate='%{y} · %{x} windows'),10,2)
        else:
            bysector = additions.groupby('sector').symbol.agg(['size',lambda names:', '.join(sorted(set(names)))])
            fig.add_trace(go.Bar(x=bysector['size'],y=bysector.index,orientation='h',showlegend=False,
                                 customdata=bysector.iloc[:,1],hovertemplate='%{y} · %{x}<br>%{customdata}<extra></extra>'),10,2)
    if recovered:
        for field,label in [('old_CAGR','Previous'),('new_CAGR','Updated')]:
            fig.add_trace(go.Bar(x=summary.index,y=paired_results[field],name=label),9,1)
        fig.add_trace(go.Bar(x=summary.index,y=100*paired_results.delta_CAGR,
                             name='Change in pp',showlegend=False),9,2)
        fig.update_yaxes(tickformat='.1%',row=9,col=1)
    from plotly.colors import qualitative
    for i, (name, book) in enumerate(books.items()):
        color = qualitative.Plotly[i % 10]
        fig.add_trace(go.Scatter(x=costs.columns,y=costs.loc[name],name=name,
            legendgroup=name,showlegend=False,line_color=color),6,1)
        for key, row, col in [('equity',1,1),('drawdown',1,2),('vol',5,1),('beta',5,2)]:
            fig.add_trace(go.Scatter(x=dates,y=book[key],name=name,legendgroup=name,
                line_color=color,showlegend=key=='equity',mode='lines'),row,col)
    if pit:
        fig.add_trace(go.Bar(x=summary.index,y=summary.turnover,name='Turnover',showlegend=False),7,1)
        for key in counts:
            fig.add_trace(go.Scatter(x=counts.index,y=counts[key],name=key,mode='lines+markers'),7,2)
        fig.add_trace(go.Bar(x=sectors.ranked,y=sectors.index,orientation='h',showlegend=False,
                             name='Ranked'),8,1)
        variants = ['static']+[f'refresh_{period}' for period in c['refresh']]
        fig.add_trace(go.Bar(x=variants,y=summary.loc[variants,'CAGR'],name='CAGR',showlegend=False),8,2)
        fig.update_yaxes(tickformat='.1%',row=8,col=2)
    for name, series in (prices[focus] if pit else prices).items():
        fig.add_trace(go.Scatter(x=prices.index,y=series/series.dropna().iloc[0]*100,name=name),2,1)
    corr = np.log(prices[focus] if pit else prices).diff().corr()
    fig.add_trace(go.Heatmap(x=corr.columns,y=corr.index,z=corr.values,colorscale='RdBu_r',
                             zmin=-1,zmax=1,showscale=False),2,2)
    for (a,b), group in stats.groupby(['left','right']):
        fig.add_trace(go.Scatter(x=group.cutoff,y=group.q,name=f'{a}/{b}',mode='markers',
                                 showlegend=False),3,1)
    fig.add_hline(y=c['fdr'],row=3,col=1,line_dash='dot')
    if not paths.empty:
        pair = paths.pair.value_counts().index[0]
        for model,g in paths[paths.pair==pair].groupby('model'):
            label = pair+' '+model
            fig.add_trace(go.Histogram(x=g.spread,name=label,opacity=.55),3,2)
            fig.add_trace(go.Scatter(x=g.decision,y=g.beta,mode='markers',name=label,
                                     showlegend=False),4,1)
            delta = g.groupby('fold').spread.shift(-1)-g.spread
            fig.add_trace(go.Scatter(x=g.spread,y=delta,name=label,mode='markers',
                                     showlegend=False),4,2)
    fig.add_trace(go.Bar(x=summary.index,y=summary.holm,name='Holm p',
                         showlegend=False,marker_color='#317f86'),6,2)
    fig.add_hline(y=.05,row=6,col=2,line_dash='dot')
    fig.update_yaxes(tickformat='.1%',row=6,col=1)
    fig.update_yaxes(tickformat='.1%',row=1,col=2)
    frequency = escape(c.get('frequency','Monthly'))
    source = ('Yahoo Finance daily adjusted closes via the chart API (USD). '
              'Ten stocks and six ETFs form the trading universe. SPY is reserved for benchmarking.'
              if c['file']=='data/daily.csv' else escape(c['file']))
    if pit:
        source = 'Yahoo Finance daily adjusted USD prices. SPY is the benchmark.'
    if recovered:
        source = 'Yahoo Finance plus the Johnbrick123/sp500-data December 2026 archive (Tiingo, Yahoo and Nasdaq patch). SPY is the benchmark.'
    fig.update_layout(height=3780 if updated else 3290 if recovered else 2850 if pit else 2100,width=1300,template='plotly_white',barmode='overlay',
                      title=f"StatArbLab   /   {frequency} · {len(prices.columns)-1} assets · {dates[0].date()} to {dates[-1].date()}",hovermode='closest')
    fig.write_html(out/'dashboard.html',include_plotlyjs=True,div_id='lab')
    chart, axes = plt.subplots(2,1,figsize=(11,7),sharex=True)
    for name,book in books.items():
        axes[0].plot(dates, book.equity,label=name)
        axes[1].plot(dates,book.drawdown)
    axes[0].legend(ncol=5,fontsize=8)
    axes[0].set_ylabel('Net value')
    axes[1].set_ylabel('Drawdown')
    chart.tight_layout()
    chart.savefig(out/'performance.png',dpi=130)
    plt.close(chart)

    def table(frame):
        return '<div>'+frame.to_html(float_format=lambda v:f'{v:.4f}',na_rep='—')+'</div>'

    s = summary.loc['strict']
    comparison = ', '.join(f'{m} {summary.loc[m,"CAGR"]:.2%}' for m in ['static','rolling','kalman'])
    verdict = ('No strategy clears the 5% family-wise threshold.' if summary.holm.min()>.05
               else 'Strategies passing Holm at 5% are '+', '.join(summary.index[summary.holm<=.05])+'.')
    selection = (table(stats.loc[stats.selected].reset_index(drop=True)) if stats.selected.any()
                 else 'No eligible pairs. The strict strategy held cash for the entire test. '
                      'Its zero return gives no estimate of trading skill.')
    if pit:
        families = stats.groupby('cutoff').family.first().sum()
        gap = audit.loc[audit.status=='missing history','symbol'].nunique()
        coverage = f"""<h2>Point-in-time coverage and sector matching</h2>
        <p>Each cutoff uses the 135 lowest SHA-256 ticker hashes in the historical S&amp;P 500
        membership file plus 12 fixed ETFs. {counts.included.min()}–{counts.included.max()} names were eligible.
        Across folds {gap} distinct tickers lacked usable price histories. Incomplete histories can still bias coverage.</p>
        <p>Historical membership comes from fja05680/sp500. Sector labels come from earlier
        datasets/s-and-p-500-companies revisions and can be stale. Sector ETFs use fixed mandates.
        QQQ and IWM are excluded from pair tests. Up to {c['per_sector']} pairs per sector advance by
        training return correlation. BY includes all {families} same-sector candidates across folds,
        assigning untested pairs p=1 within each fold. Only the legs are matched. Dollar
        neutralization may add other sectors.</p>{table(counts)}{table(sectors)}
        <h2>How often to update signals</h2>
        <p>Compare daily static signals with targets sampled every five or 21 sessions.
        Between reviews the model retains the last sleeve mix, including during stop crossings.
        Daily risk scaling and rebalancing continue. Membership losses clear slow targets until
        the next review. Turnover is annual traded value divided by portfolio value.</p>
        {table(summary.loc[variants,['CAGR','turnover','fees','MDD','Sharpe','holm']])}"""
    if history:
        diffs = paired_results.copy()
        diffs['change_bp'] = diffs.delta_CAGR*10000
        biggest = diffs.change_bp.abs().idxmax()
        evidence = pd.read_csv('data/history/spinoffs.csv')
        links = ', '.join(f'<a href="{escape(row.source)}">{row.symbol}</a>' for row in evidence.itertuples())
        coverage = f'''<h2>Training history audit</h2>
        <p>Recovered {restoration.restored.sum()} of {len(windows)} previously excluded symbol–folds.
        Eligible observations rose from {previous_counts.sum()} to {counts.included.sum()}.
        AVB, LEG and TECH each had a single cached 2026 quote outside the sample.
        The <a href="https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12">verified
        archive</a> supplied 2,262 adjusted closes per name. The table counts sessions only
        inside previously excluded windows.</p>{table(restoration)}
        <p>The remaining {counts['incomplete training'].sum()} windows start before independent
        trading of four spin-offs ({links}). First quote means the earliest observed vendor
        date, including when-issued history. Earlier parent returns are excluded. The closest
        case has 494 of 504 required sessions. No shorter training windows or synthetic
        pre-listing returns were used.</p>
        <h2>Compared with the preceding sector-complete run</h2>
        <p>Both runs use identical signals, costs, merger terms and evaluation dates.
        The largest absolute change in compound annual growth was
        {diffs.at[biggest,'change_bp']:+.2f} basis points for {escape(biggest)}.
        Positive change indicates higher growth. Drawdowns are loss magnitudes.</p>
        {table(diffs[['old_CAGR','new_CAGR','change_bp','old_Sharpe','new_Sharpe','old_MDD','new_MDD']])}
        <p>Paired differences use annualized arithmetic means, 95% block-bootstrap intervals
        and one-sided Holm-adjusted tests of improvement. The lowest adjusted p was {diffs.holm.min():.4f}.</p>
        {table(diffs[['mean_change','low','high','holm','old_turnover','new_turnover']])}
        <details><summary>All previously excluded windows</summary>{table(windows)}</details>
        <details><summary>Unchanged merger settlements</summary>
        <p>Shares are valued at the first post-target close. Contingent rights remain outside
        verified cash settlements.</p>{table(pd.read_csv(out/'payouts.csv').fillna(''))}</details>''' + coverage
    elif updated:
        diffs = paired_results.copy()
        diffs['change_bp'] = diffs.delta_CAGR*10000
        strongest = diffs.change_bp.abs().idxmax()
        sources = additions.drop_duplicates('symbol').sort_values('symbol').copy()
        sources['folds'] = sources.symbol.map(additions.symbol.value_counts())
        sources['record'] = [f'<a href="{escape(row.source)}">{escape(row.symbol)}</a>'
                             for row in sources.itertuples()]
        records = sources[['record','published','asof','sector','folds','basis']].to_html(
            index=False,escape=False)
        coverage = f'''<h2>Sector coverage and the previous experiment</h2>
        <p>{len(additions)} gaps across {len(sources)} symbols and {additions.cutoff.nunique()} folds
        were filled. Eligible stock and ETF observations rose from {previous_counts.sum()} to
        {counts.included.sum()}. {counts['incomplete training'].sum()} lacked a full training window.
        No sector exclusions remain. Both runs use the same merger terms, prices, costs and dates.</p>
        <p>The largest absolute change in annualized growth was {diffs.at[strongest,'change_bp']:+.2f}
        basis points for {escape(strongest)}. Positive change means higher growth.
        Paired tests compare annualized mean daily returns with a 95% block-bootstrap interval.
        The smallest Holm-adjusted p for improvement was {diffs.holm.min():.4f}.</p>
        {table(diffs[['old_CAGR','new_CAGR','change_bp','old_MDD','new_MDD','mean_change','low','high','holm']])}
        <h2>Point-in-time evidence</h2>
        <p>Linked records document index changes or issuer continuity. Twelve symbols use S&amp;P
        announcements. Two ticker changes and three corporate combinations carry forward historical
        classifications from the listed predecessors. The Harris classification uses the
        <a href="{escape(sources.loc[sources.symbol=='LHX','predecessor_source'].iloc[0])}">March 2019
        Industrial Select Sector SPDR holdings</a>. Both publication and effective dates must
        precede or equal the training cutoff.</p><div>{records}</div>
        <details><summary>Merger terms retained from the previous run</summary>
        <p>Shares use the first close after the last target quote. Abiomed and Walgreens contingent
        rights remain outside confirmed closing cash.</p>{table(pd.read_csv(out/'payouts.csv').fillna(''))}</details>''' + coverage
    elif c.get('events'):
        deals = pd.read_csv(out/'payouts.csv').fillna('')
        coverage = f'''<h2>Merger settlements and historical sectors</h2>
        <p>The prior run used last quotes. The new run adds three historical sector labels
        across seven missing observations and reconstructs the 16 exposed mergers.
        The sector-only column uses updated holdings with prior settlement marks.
        The payout delta is new CAGR minus that intermediate CAGR. Values are decimals.</p>
        {table(paired_results[['old_CAGR','sector_only','new_CAGR','sector_delta','payout_delta','delta_CAGR']])}
        <p>Paired daily differences use annualized arithmetic means, 95% block-bootstrap
        intervals and one-sided Holm tests for improvement. Rights cap assumes immediate
        maximum payment of the Abiomed and Walgreens rights for sensitivity only.</p>
        {table(paired_results[['old_MDD','new_MDD','mean_change','low','high','holm','rights_cap']])}
        <p>Historical additions are Abiomed (Health Care), FleetCor (Information Technology)
        and ViacomCBS (Communication Services). All 202 recovered stock–fold records
        now qualify. Other missing labels remain excluded under the original rules.</p>
        <h2>Consideration per target share in USD</h2>
        <p>Value combines contract cash with shares valued at the first US close after
        the last target quote. Share sale prices are modeled. No realized distribution
        was verified through 2025 for the Abiomed CVR or Walgreens DAP. Both are excluded
        from realized cash. Fractional-share processing and settlement delays are omitted.</p>
        {table(deals)}''' + coverage
    elif recovered:
        mapping = pd.read_csv('data/recovery/mapping.csv')
        added = audit[audit.symbol.isin(mapping.symbol) & audit.status.eq('included')]
        coverage = f"""<h2>What changed after restoring historical listings?</h2>
        <p>All {len(mapping)} missing symbols now have adjusted prices. They contributed
        {len(added)} eligible observations out of {mapping.sampled.sum()} sampled symbol-folds.
        Only the price universe and necessary terminal-event handling changed. Positive CAGR
        differences indicate improved results. MDD is a loss magnitude.</p>
        {table(paired_results[['old_CAGR','new_CAGR','delta_CAGR','old_MDD','new_MDD']])}
        <p>Mean change and its 95% interval use paired daily return differences annualized
        arithmetically. Holm tests for improvement across strategies. Adverse and favorable are
        scenario CAGRs. The main run converts ending listings to cash at the last adjusted
        mark on the first unquoted day. These scenarios shift that mark 10% against or in
        favor of each position, holding the trading path and costs fixed. Actual merger terms,
        contingent rights and settlement delays are not modeled.</p>
        {table(paired_results[['mean_change','low','high','holm','adverse','favorable']])}
        <details><summary>Recovered symbol mappings and source coverage</summary>{table(mapping)}</details>""" + coverage
    html = f"""<!doctype html><meta charset="utf-8"><title>StatArbLab research</title>
    <style>body{{max-width:1120px;margin:4em auto;font:17px/1.55 system-ui;color:#14334b}}
    h2{{margin-top:2em}}div{{overflow:auto}}table{{border-collapse:collapse;font:14px monospace}}
    td,th{{padding:8px;border:1px solid #cbdbe4}}th{{background:#e4f1f5}}p{{max-width:85ch}}</style>
    <h1>StatArbLab / Does the spread pay?</h1>
    <p>{escape(c['file'])} · {len(prices.columns)-1} assets · {dates[0].date()} to {dates[-1].date()}
    · {len(dates)} out-of-sample returns · {stats.cutoff.nunique()} folds</p>
    <p>{source} Input coverage is {prices.index[0].date()} through {prices.index[-1].date()}
    ({len(prices)} aligned sessions). Trading symbols are {escape(', '.join(prices.drop(columns=c['benchmark']).columns))}.</p>
    <p>One-way trading cost is {c['cost_bps']} bps and annual short borrow is {c['borrow_bps']} bps.
    The screen evaluated {len(stats)} pair hypotheses across folds with BY correction within each fold.</p>
    <h2>{verdict}</h2>
    <p>{(stats.eg < .05).sum()} pair tests had unadjusted p below 0.05.
    The smallest BY-adjusted p was {stats.q.min():.5f} against a {c['fdr']:.2%} threshold.</p>
    <p>The strict screen admitted {stats.selected.sum()} pair instances in
    {stats.loc[stats.selected,'cutoff'].nunique()} folds. It held positions in {s.active:.1%} of bars,
    with {s.CAGR:.2%} CAGR and {s.MDD:.2%} maximum drawdown. </p>
    <p>Exploratory CAGR by hedge estimator was {comparison}. These strategies rank pairs without
    requiring corrected significance. The same sample supports comparison only. Selecting the best
    result now requires fresh validation. Cointegration alone cannot establish profitability.</p>
    {embedded_chart(out)}
    {coverage}
    <h2>Net results</h2>{table(summary.iloc[:,:11])}
    <p>Decimals denote fractions. MDD, VaR and ES use loss signs. VaR and ES are per bar.
    Turnover, fees and borrow are annualized. Beta uses {escape(c['benchmark'])}. Cash earns zero.
    Reversal trades against last period’s cross-sectional ranks. Dashes mark undefined ratios.</p>
    <h2>Sampling uncertainty and stress</h2>{table(summary.iloc[:,11:])}
    <p>{c['simulations']} resamples use blocks of {c['block']} observations. The Monte Carlo horizon is {c['years_factor']} observations.</p>
    <p>Low and high give 95% circular block-bootstrap bounds on annualized arithmetic mean.
    One-sided centered p tests positive mean against zero. Holm covers all displayed strategies.
    Stress05 is the simulated fifth percentile of one year of independent zero-mean Student-t
    returns at twice realized volatility. Simulations are scenarios. Neither exercise repeats
    universe selection or accounts for unrecorded trials.</p>
    <h2>CAGR by one-way cost in basis points</h2>{table(costs)}
    <p>At the lowest tested trading fee ({min(costs.columns)} bps), rolling OLS earned
    {costs.loc['rolling',min(costs.columns)]:.3%} CAGR and Kalman earned
    {costs.loc['kalman',min(costs.columns)]:.3%}. Short borrow is included at every fee level.</p>
    <p>Entry variants change only the exploratory static threshold. Sensitivities are descriptive.</p>
    <h2>Filtered market regimes</h2>{table(regimes)}
    <p>Size counts bars. Mean and standard deviation are per-bar net returns grouped by decision-time
    high-volatility probability above or equal to 50% versus below.</p>
    <h2>Strict selections</h2>{selection}
    <h2>Design and limitations</h2><p>Each fold trains on the preceding {c['train']} bars,
    resets positions in the signal model, and evaluates up to {c['test']} returns after a one-bar execution lag.
    Net trading includes drift, final liquidation and constant short fees. Limits apply at rebalancing.
    The universe was chosen retrospectively and carries survivorship bias. Vendor adjustments were not independently reconstructed. Missing names, revisions, borrow availability,
    market impact and financing can materially change results. No independent final holdout.</p>
    <pre>{escape(str(c)).replace(', ', ',<br>')}</pre>"""
    (out/'report.html').write_text(html)


def embedded_chart(out):
    import base64
    png = base64.b64encode((out/'performance.png').read_bytes()).decode()
    return f'<img width="100%" alt="Net value and drawdown" src="data:image/png;base64,{png}">'
