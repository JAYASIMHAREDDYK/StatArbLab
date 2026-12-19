import json
import sys
from pathlib import Path
import pandas as pd
from .data import load_prices
from .engine import walk, account
from .risk import risk, robustness


def run(c, output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    if c.get('pit'):
        from .universe import walk_pit
        prices = pd.read_csv(c['file'],index_col=0,parse_dates=True)
        weights, ret, market, prob, stats, paths = walk_pit(prices,c,out)
    else:
        prices = load_prices(c['file'])
        weights, ret, market, prob, stats, paths = walk(prices, c)
    books, metrics, regimes = {}, {}, {}
    for name, w in weights.items():
        book = account(w, ret, c)
        metrics[name], series = risk(book, market, c)
        books[name] = book.join(series)
        regimes[name] = book['return'].groupby(prob.ge(.5).map({True:'high',False:'low'})).agg(
            ['size','mean','std'])
    returns = pd.DataFrame({name:v['return'] for name,v in books.items()})
    summary = pd.DataFrame(metrics).T.join(robustness(returns,c))
    costs = pd.DataFrame({fee:{name:risk(account(w,ret,dict(c,cost_bps=fee)),market,c)[0]['CAGR']
        for name,w in weights.items()} for fee in c['cost_grid']})
    regimes = pd.concat(regimes,names=['strategy','regime'])
    for name, frame in dict(summary=summary, costs=costs, regimes=regimes, screens=stats,
                            paths=paths, books=pd.concat(books,names=['strategy','date']),
                            weights=pd.concat(weights,names=['strategy','date']),
                            market=pd.DataFrame(dict(benchmark=market,high_probability=prob))).items():
        frame.to_csv(out/f'{name}.csv',index=name not in ['screens','paths'])
    (out/'config.json').write_text(json.dumps(c,indent=2))
    from .report import render
    render(out, prices, books, stats, paths, summary, costs, regimes, c)
    print(summary.round(4).to_string())


if __name__ == '__main__':
    run(json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'config.json').read_text()),
        sys.argv[2] if len(sys.argv)>2 else 'results')
