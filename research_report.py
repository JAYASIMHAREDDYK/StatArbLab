"""Render aggregate Markdown from a completed local run."""
import argparse
import json
from pathlib import Path
import pandas as pd


def render(study, folder):
    c = json.loads((folder/'config.json').read_text())
    stats = pd.read_csv(folder/'summary.csv',index_col=0)
    dates = pd.read_csv(folder/'market.csv',index_col=0,parse_dates=True).index
    folds = pd.read_csv(folder/'screens.csv').cutoff.nunique()
    daily = study=='daily'
    title = 'Daily US equities and ETFs' if daily else 'Monthly replication study'
    lines = [f'# {title}', '',
             f"From {dates.min().date()} through {dates.max().date()}, "
             f"{folds} chronological folds produced {len(dates):,} out-of-sample returns. "
             f"Each fold trained on {c['train']} observations and tested up to {c['test']}. "
             f"Trading cost was {c['cost_bps']} bps per side and annual borrow was {c['borrow_bps']} bps.",'']
    if daily:
        comparison = pd.read_csv(folder/'comparison.csv',index_col=0)
        audit = pd.read_csv(folder/'training_audit.csv')
        lines += [f"Restoring prices returned {audit.status.eq('included').sum()} of "
                  f"{len(audit)} excluded windows to the study. The others began before the "
                  "spin-offs had sufficient standalone history. Change measures CAGR in "
                  "basis points relative to the preceding sector-complete run.",'']
    else:
        lines += ['This small, retrospectively selected sample tests reproducibility. '
                  'Its stock universe and frequency differ from the daily study.','']
    lines += ['| Strategy | CAGR | Sharpe | Max drawdown | Holm p |'+(' Change (bp) |' if daily else ''),
              '|---|---:|---:|---:|---:|'+('---:|' if daily else '')]
    for name,r in stats.iterrows():
        sharpe = '—' if pd.isna(r.Sharpe) else f'{r.Sharpe:.2f}'
        change = f' {comparison.loc[name,"delta_CAGR"]*10000:+.2f} |' if daily else ''
        lines.append(f'| {name} | {r.CAGR:.2%} | {sharpe} | {abs(r.MDD):.2%} | {r.holm:.3f} |'+change)
    lines += ['',f"Holm p tests for positive mean returns across strategies using {c['simulations']:,} "
              f"circular bootstrap samples with {c['block']}-observation blocks. "
              f"{(stats.holm<.05).sum()} strategies passed at 5%. "
              "A zero return with an undefined Sharpe reflects no trading.",'',
              'Strict selection requires corrected cointegration evidence. Static, rolling and '
              'Kalman strategies use exploratory pair rankings. Entry variants change the z-score '
              'threshold. Refresh variants sample targets less often while risk controls run daily.', '',
              'See [methods](../METHODS.md) and [reproduction instructions](../docs/reproduction.md).','']
    return '\n'.join(lines)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('study',choices=['daily','monthly'])
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--input',type=Path)
    args = parser.parse_args()
    dest = Path('reports')/(args.study+'.md')
    content = render(args.study,args.input or Path('results' if args.study=='daily' else 'monthly_results'))
    if args.check:
        if dest.read_text()!=content:
            raise SystemExit(f'{dest} differs from computed results')
    else:
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(content)
