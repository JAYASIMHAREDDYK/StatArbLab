# StatArbLab

[![Research checks](https://github.com/JAYASIMHAREDDYK/StatArbLab/actions/workflows/research.yml/badge.svg)](https://github.com/JAYASIMHAREDDYK/StatArbLab/actions/workflows/research.yml)

**Can mean reversion survive trading costs?** StatArbLab tests US stock and ETF pairs with historical membership, rolling and Kalman hedges, and a cost-aware portfolio simulator.

The [daily study](reports/daily.md) covered 192 eligible instruments across 14 walk-forward folds. No strategy showed a significant positive mean return after multiple-testing correction. The strict cointegration screen stayed in cash.

## Run the monthly example

Use Python 3.14 on Linux or macOS. The example reads Matplotlib’s bundled stock sample.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python sample.py
python -m statarblab.run monthly.json monthly_results
python research_report.py monthly --check
```

Open **monthly_results/dashboard.html** for interactive charts or **monthly_results/report.html** for the standalone report. Run `python -m pytest -q` to test the project.

## Explore

- [Monthly results](reports/monthly.md) · [Daily results](reports/daily.md)
- [Research methods and limitations](METHODS.md) · [Architecture diagrams](docs/architecture.md)
- [Reproduce the experiments](docs/reproduction.md) · [Data sources and permissions](docs/data-rights.md)

The daily study requires separately authorized historical inputs. Market data and generated dashboards stay local.
