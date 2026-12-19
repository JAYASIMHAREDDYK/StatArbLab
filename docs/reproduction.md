# Reproduction guide

## Monthly study from a clean clone

Follow the [quick start](../README.md). This uses the installed Matplotlib
sample with no external data request. Run these checks after generating the sample.

```sh
python -m pytest -q -m "not reference"
python research_report.py monthly --check
```

The report check compares the rounded aggregate output with [the versioned result](../reports/monthly.md).
The generated standalone report and interactive dashboard remain in monthly_results/.

## Daily study with authorized inputs

Read [data rights](data-rights.md) before obtaining any files. The complete daily
experiment is conditional on matching snapshots. A clean clone alone cannot
recreate historical vendor responses. Current downloads can change the universe.
Use Python 3.14 and the same requirements as the monthly study. Run commands from
the repository root in a fresh workspace. Each output directory is overwritten.

For exact offline reruns, restore the inputs listed in [reference.sha256](reference.sha256)
from your own permitted archive, keeping the listed paths. These are hashes,
not download links. The baseline panel is data/pit/prices.csv. The dated
classification files follow data/pit/sectors.json. Restore the three processed
price panels and the settlement inputs before running the sequence.

```sh
sha256sum --check docs/reference.sha256
export OPENBLAS_NUM_THREADS=1
python -m statarblab.run prior.json prior_results
python -m statarblab.run mark.json mark_results
python -m statarblab.run event.json event_results
python -m statarblab.run sector.json sector_results
python -m statarblab.run config.json results
python verify_pit.py
python research_report.py daily --check
```

For the complete integration test suite also restore data/raw, data/sources.csv,
data/daily.csv and data/recovery/archive.csv, then run python sample.py and
python -m pytest -q --require-reference. To generate the processed inputs instead
of restoring them, run daily.py then expand.py and the assembly command below
after preparing the dated membership files. Run recover.py after prior_results,
build_events.py after mark_results and recover_training.py before the final run.
Preserve the original cached responses, including failed and truncated downloads,
to reproduce the historic comparison. The versioned daily report summarizes
the final run only.

## Expanded point-in-time experiment

The default reads data/history/prices.csv and the historical membership and
sector snapshots in data/pit. The original incomplete backtest is preserved in prior_results/
with prior.json and the original data/pit/prices.csv. The immediate comparison baseline is sector_results/ with sector.json. The prior merger update is in event_results/ with event.json.
The earlier last-quote run remains in mark_results/ with mark.json. Preserve all
archived runs. The paired comparison in results/comparison.csv uses identical test dates,
costs and signal settings. The default includes merger consideration in data/events/payouts.csv
and [dated sector corrections](../data/events/sectors.csv). See the [source ledger](../data/events/SOURCES.md).
To regenerate the event table run python build_events.py /path/to/prices.parquet
with the December release and cached data/events/OVV.json.
The seven recovered observations use the sector in effect at the time.
The [sector supplement](../data/pit/sector_updates.csv) covers 17 additional symbols.
The audit in results/sector_changes.csv identifies the 23 affected symbol–folds,
with publication dates, effective dates, predecessor evidence and source links.
The training audit in results/training_audit.csv reconciles the 43 previously
incomplete training windows. Restoring AVB, LEG and TECH resolved 28 of them.
The remaining 15 windows start before the respective spin-offs could trade.
The first quote is the observed vendor date. Some issuer notices give approximate
when-issued start dates. See [listing evidence](../data/history/spinoffs.csv).
Use python recover_training.py /path/to/prices.parquet after recover.py to
rebuild the new price panel. The original inputs remain in data/recovery.
The extractor checks the archive SHA-256 and the trading calendar. It writes
the selected archive observations to data/history/verification.csv.
The comparison holds the 16 event payouts fixed. The history delta equals the
full CAGR difference. The mark counterfactual replaces merger proceeds with
last quotes on the new targets and is only a sensitivity check.

The [December 2026 release](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12)
provides adjusted histories and membership intervals. Symbol mappings in data/recovery/mapping.csv
follow the archive's [normalization rules](https://github.com/Johnbrick123/sp500-data/blob/main/bridge_membership.py).
The 30 historical symbols map to 29 archive codes because CBS and VIAC use
different periods of one lineage. DISCK and DISCA remain separate. NFX uses
NFX-201902. The release labels observations by source in data/recovery/archive.csv.
The independent interval check covers all 202 sampled symbol-folds.
All 202 are included in the current experiment.

Optional regeneration from the release files verifies their SHA-256 digests.

```sh
python recover.py /path/to/prices.parquet /path/to/membership_intervals.parquet
```

Each fold uses a different
subset. Never drop incomplete rows across the full universe. A locally restored
panel supports offline replication. The verification script checks the default
run using its original dates and limits.

- [Historical S&P 500 membership](https://github.com/fja05680/sp500) comes from
  S&P 500 Historical Components & Changes (Updated).csv. Each decision uses
  the last effective snapshot on or before that date.
- [Sector vintages](https://github.com/datasets/s-and-p-500-companies) use
  data/constituents.csv at the Git revisions in data/pit/sectors.json. Snapshot
  dates precede cutoffs. Stored classifications may lag actual changes.
- Yahoo Finance adjusted closes are cached under data/raw. The optional
  python expand.py fetches missing symbols using curl. data/pit/download.log
  records original attempts. Rebuild the old Yahoo panel only when intentionally changing
  the snapshot with the following command. Revisions can change the sample.

```sh
python -c "import json; from statarblab.universe import assemble; assemble(json.load(open('prior.json')))"
```

See results/membership.csv for every sampled symbol, sector vintage and exclusion.
The 12 fixed ETFs include 10 sector funds plus IWM and QQQ for the broad
cross-sectional models. SPY supplies the calendar and benchmark. Dashboard price
and correlation panels show ten illustrative ranked symbols and SPY.
See [METHODS.md](../METHODS.md) for selection, membership exits and slower signal updates.

## Earlier daily experiment

The original fixed-universe run is archived in daily_results/. Use daily.json
with that output directory for the two original notebooks and CLI.
The earlier run reads data/daily.csv. The optional daily.py step rebuilds it from
cached Yahoo Finance chart responses in data/raw. Missing responses require curl
and internet access. The vendor URL uses a rolling ten-year range. Preserve the
cache for exact reproduction. data/sources.csv records URLs, response SHA-256,
coverage, counts of differences from close and maximum absolute daily returns.
The download reads indicators.adjclose directly and never substitutes close.
Dates are exchange-local sessions. All 17 USD series have the same 2,262 dates
from January 2017 through December 2025. The end date excludes partial 2026.
Vendor adjustments have not been independently reconstructed.

Ten stocks (AAPL MSFT JPM BAC XOM CVX KO PEP HD LOW) and six ETFs (QQQ IWM XLK
XLF XLE XLP) form a fixed convenience universe. SPY is reserved for benchmark
and regime calculations. Sector overlap, ETF holdings and survivorship limit
generalization. Each fold screens 120 pairs on 504 sessions and evaluates up
to 126 returns. The 60-day risk and z-score window, 126-day hedge window,
63-day half-life cap, five-pair limit and three PCA components are research
choices. Bootstrap blocks span 21 sessions. Annualization uses 252 sessions.
The dashboard includes trading cost and Holm significance panels.

The original monthly example remains in monthly_results/ and can be reproduced
with python sample.py followed by python -m statarblab.run monthly.json monthly_results.

Use the two notebooks in notebooks/ with a Jupyter kernel using this environment
(install ipykernel separately for interactive use). The scripts need no notebook server.

## Bring historical prices

Copy daily.json for a fixed panel, change file and benchmark, then supply the config and a fresh
output directory as the two CLI arguments. Use a long CSV with date, symbol and
adj_close, or close with optional split and dividend columns. A supplied adj_close
takes precedence. Split is new shares per old share, dividend is cash per old share,
both on the ex-date. Use 1 and 0 on ordinary bars. Provide every action, including
on dates other assets lack observations. Use common currency, synchronized closes,
uniform intervals, positive levels, a benchmark and at least two distinct tradable
assets with nondegenerate training histories. Exact duplicates collapse, conflicting
or invalid quotes fail, timestamps convert to UTC and only complete rows survive.
Check the resulting calendar yourself. Gaps count as one bar. No delisting,
stale-price or FX model is inferred.

Set years_factor to observations per year. All windows and half-lives count bars.
Capital sets initial NAV. Exposure and risk budgets are fractions. Borrow is annual
bps and costs are bps per traded dollar. Keep net at zero for dollar neutrality.
It is an upper bound, so raising it still leaves portfolios neutral. The seed controls
simulations. Use separate output directories to preserve prior experiments.

## Audit trail

- data.py handles pricing. models.py fits estimators. engine.py produces weights and ledgers.
- risk.py computes statistics and simulations. report.py only consumes results.
- screens.csv gives every training test and cutoff. paths.csv gives model diagnostics
  with decision and realized-return dates. Spread charts use the most frequently
  represented exploratory pair for illustration. Price and correlation charts are descriptive.
- weights.csv contains beginning target weights by return end date. books.csv records
  net returns, exposures, costs and risk. market.csv includes filtered probabilities.
- summary.csv, costs.csv and regimes.csv support the report. Each run saves its configuration.
  Keep the original input with the output for reproducibility.

The demo is historical research. It has no order routing, borrow sourcing or investment mandate.
