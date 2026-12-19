# Monthly replication study

From 1998-02-28 through 2022-05-31, 25 chronological folds produced 292 out-of-sample returns. Each fold trained on 96 observations and tested up to 12. Trading cost was 10 bps per side and annual borrow was 150 bps.

This small, retrospectively selected sample tests reproducibility. Its stock universe and frequency differ from the daily study.

| Strategy | CAGR | Sharpe | Max drawdown | Holm p |
|---|---:|---:|---:|---:|
| strict | 0.43% | 0.33 | 1.83% | 0.940 |
| static | -1.05% | -0.08 | 46.12% | 1.000 |
| rolling | -0.93% | -0.08 | 34.26% | 1.000 |
| kalman | 1.09% | 0.18 | 31.84% | 1.000 |
| pca | -3.40% | -0.30 | 63.67% | 1.000 |
| reversal | -2.28% | -0.18 | 55.09% | 1.000 |
| cash | 0.00% | — | 0.00% | 1.000 |
| entry_1.0 | -1.81% | -0.16 | 53.52% | 1.000 |
| entry_2.0 | -0.84% | -0.07 | 41.08% | 1.000 |

Holm p tests for positive mean returns across strategies using 2,000 circular bootstrap samples with 6-observation blocks. 0 strategies passed at 5%. A zero return with an undefined Sharpe reflects no trading.

Strict selection requires corrected cointegration evidence. Static, rolling and Kalman strategies use exploratory pair rankings. Entry variants change the z-score threshold. Refresh variants sample targets less often while risk controls run daily.

See [methods](../METHODS.md) and [reproduction instructions](../docs/reproduction.md).
