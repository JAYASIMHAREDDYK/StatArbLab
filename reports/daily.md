# Daily US equities and ETFs

From 2019-01-07 through 2025-12-31, 14 chronological folds produced 1,757 out-of-sample returns. Each fold trained on 504 observations and tested up to 126. Trading cost was 10 bps per side and annual borrow was 150 bps.

Restoring prices returned 28 of 43 excluded windows to the study. The others began before the spin-offs had sufficient standalone history. Change measures CAGR in basis points relative to the preceding sector-complete run.

| Strategy | CAGR | Sharpe | Max drawdown | Holm p | Change (bp) |
|---|---:|---:|---:|---:|---:|
| strict | 0.00% | — | 0.00% | 1.000 | +0.00 |
| static | -4.76% | -0.69 | 31.35% | 1.000 | +44.62 |
| rolling | -8.64% | -1.30 | 47.33% | 1.000 | -78.43 |
| kalman | -6.84% | -1.05 | 39.41% | 1.000 | +14.88 |
| pca | -4.41% | -0.56 | 31.00% | 1.000 | +24.95 |
| reversal | -34.44% | -4.97 | 94.77% | 1.000 | -4.18 |
| cash | 0.00% | — | 0.00% | 1.000 | +0.00 |
| entry_1.0 | -5.74% | -0.85 | 35.26% | 1.000 | -9.61 |
| entry_2.0 | -4.34% | -0.63 | 27.75% | 1.000 | -4.36 |
| refresh_5 | -5.40% | -0.78 | 34.71% | 1.000 | +103.96 |
| refresh_21 | -4.99% | -0.82 | 31.39% | 1.000 | +79.43 |

Holm p tests for positive mean returns across strategies using 2,000 circular bootstrap samples with 21-observation blocks. 0 strategies passed at 5%. A zero return with an undefined Sharpe reflects no trading.

Strict selection requires corrected cointegration evidence. Static, rolling and Kalman strategies use exploratory pair rankings. Entry variants change the z-score threshold. Refresh variants sample targets less often while risk controls run daily.

See [methods](../METHODS.md) and [reproduction instructions](../docs/reproduction.md).
