# StatArbLab methods

## Observations and inference

Let $P_t$ denote a synchronized price or total-return index. For raw closes $C$,
share multiplier $m$ and dividend $D$ per old share, initialize $P_0=C_0$ and
compound $P_t/P_{t-1}=(m_t C_t+D_t)/C_{t-1}$. This assumes frictionless reinvestment
at the close. With $x_t=\log P_t$, model returns are $\Delta x_t$ and portfolio
returns use $R_t=\exp(\Delta x_t)-1$. Pearson correlation
$\rho_{ij}=\operatorname{cov}(\Delta x_i,\Delta x_j)/(s_i s_j)$ measures linear
co-movement. Outliers and asynchronous prices distort it. Common short-term shocks
do not imply a stable spread.

For each alphabetically oriented pair, fit $y=a+bx+s$ by minimizing
$\sum s_t^2$. The slope is $\operatorname{cov}(x,y)/\operatorname{var}(x)$
and $a=\bar y-b\bar x$. A log slope approximates relative dollar sensitivity.
OLS needs variation in the regressor and a stable conditional relationship.
Endogeneity and unrelated stochastic trends invalidate ordinary regression inference.
The orientation is fixed before looking at test outcomes.

* **ADF** fits $\Delta s_t=c+\gamma s_{t-1}+\sum_{j=1}^p d_j\Delta s_{t-j}+e_t$.
  The lower-tail t statistic tests $\gamma=0$ against $\gamma<0$ with unit-root
  critical values and AIC lag selection. Residual serial dependence, short histories
  and breaks reduce reliability.
* **KPSS** tests level stationarity using $\sum_t S_t^2/(T^2\hat\omega^2)$,
  with $S_t=\sum_{i\le t}(s_i-\bar s)$ and automatic bandwidth long-run variance
  $\hat\omega^2$. Persistent short memory and bandwidth choice affect size.
  Tabulated p values are capped at the table boundaries. Both spread tests are
  descriptive because hedge parameters were estimated on the same observations.
* **Engle–Granger** tests no cointegration using an intercept in levels and the
  residual ADF statistic with MacKinnon cointegration p values. This allows for
  fitting the hedge. It presumes I(1) inputs, stable coefficients and weakly
  dependent innovations. Integration order is an assumption, not enforced here.
* **Johansen** represents $X=(y,x)'$ as
  $\Delta X_t=\Pi X_{t-1}+\Gamma\Delta X_{t-1}+c+u_t$.
  Rank of $\Pi$ counts equilibrium directions. The reported rank-zero trace
  $-T_{\rm eff}\sum_i\log(1-\lambda_i)$ uses squared partial canonical correlations
  and the 95% critical value with constant deterministic specification. One lag of
  differences is fixed. Poor lag choice, near-singularity, non-I(1) inputs or
  changing covariance can invalidate asymptotics. This is a cross-check.
* **Break diagnostic** uses residual CUSUM $\max_t|\sum_{i\le t}s_i|/
  (\hat\sigma\sqrt T)$ against a Brownian bridge with two fitted coefficients.
  A low p flags instability. Autocorrelation and integrated regressors compromise
  calibration. It neither dates the break nor vetoes trades.
* **Selection** applies Benjamini–Yekutieli to all $m$ Engle–Granger p values
  within each training fold. For sorted rank $i$, use
  $q_i=\min(1,\min_{j\ge i} m H_m p_{(j)}/j)$ with $H_m=\sum_{j=1}^m1/j$.
  BY allows dependent valid p values. Its guarantee concerns the original rejection
  set, not a further ranked subset, repeated folds or a retrospectively chosen universe.
  Strict trades up to the configured count by q after requiring positive slope,
  bounded half-life and the FDR threshold. Exploratory comparisons rank by raw p
  using the same slope and half-life conditions without requiring rejection.

## Dynamics and trading

**Ornstein–Uhlenbeck.** For $ds=\theta(\mu-s)dt+\sigma dW$ at unit intervals,
$s_t=a+\phi s_{t-1}+\epsilon_t$ with $\phi=e^{-\theta}$,
$a=\mu(1-\phi)$ and $v=\sigma^2(1-\phi^2)/(2\theta)$. Conditional normal
log likelihood is $-\frac n2\log(2\pi v)-\sum\epsilon_t^2/(2v)$.
OLS maximizes it with $v={\rm SSE}/n$. Recover $\theta=-\log\phi$,
$\mu=a/(1-\phi)$, $\sigma=\sqrt{2\theta v/(1-\phi^2)}$ and
half-life $\log(2)/\theta$ from exponential decay of the conditional mean.
Outside $0<\phi<1$ report infinite half-life and no OU fit. Gaussian independent
innovations, equal spacing and constant equilibrium are strong assumptions.
Near unit roots yield unstable estimates and small samples bias persistence.

**Rolling and Kalman hedges.** Static parameters freeze for each fold.
Rolling OLS repeats the regression over the preceding hedge window, excluding
the decision observation. Short windows adapt faster but amplify noise.
For the Kalman model, $\beta=(a,b)'$ follows a random walk with covariance
$Q=\mathrm{drift}\,R I$, observation row $H=(1,x)$ and observation variance
$R$ from the first hedge window. Initialize with that window's OLS and $P=RI$.
Predict $P^-=P+Q$, $K=P^-H'/(HP^-H'+R)$, then update
$\beta^+=\beta^-+K(y-H\beta^-)$ and $P^+=(I-KH)P^-$.
Use the prior innovation as spread before incorporating the observation.
Independent Gaussian shocks justify this filter. Fixed drift and scale can
overfit deviations or adapt too slowly. No backward smoothing is used.

**PCA residuals.** Center training log returns at $\bar r$ and retain leading
covariance eigenvectors $V$. The residual $(I-VV')(r-\bar r)$ removes common
linear factors. Cumulate these errors by asset and apply the spread rule.
Unscaled PCA favors volatile assets. Rotating factors or persistent omitted
risk can create trending residuals. Dollar neutralization can restore factor exposure.

**Market regimes.** A two-state HMM has zero-mean Gaussian market emissions
with scales $(s/d,sd)$, training standard deviation $s$, equal initial probabilities
and transition matrix $A$ with 0.95 diagonal and 0.05 off diagonal.
Compute $u_t=(p_{t-1}A)\odot f(r_t)$, $p_t=u_t/\sum u_t$.
Choose $d$ from 1.15, 1.5, 2, 3 by maximizing training $\sum_t\log\sum u_t$.
The first missing market return is filled with zero. Filtered high-state probability
at least 0.5 labels a high-risk decision for attribution only. Fixed persistence,
Gaussian tails and few transitions can misclassify jumps.

**Chronology.** At close $t$ calculate $z_t=(s_t-\bar s_{t-k:t-1})/
{\rm sd}(s_{t-k:t-1})$. Open $-\operatorname{sign}(z_t)$ at the entry magnitude,
exit when the signed state times z reaches minus the exit threshold, and flatten
at the absolute stop or an invalid score. Stops are observed at closes and can gap.
No immediate reversal on exit. Refit every test block on the preceding training
window including its final decision close. Reset signal states at the boundary.
Execute at $t+1$ and earn the return ending $t+2$. Carry drifted holdings into the
next rebalance for costs. Static training spreads and PCA scores use fold estimates
for historical normalization only. They never generate retroactive trades.
Cash and negative cross-sectional ranks of the latest log return provide baselines.

**Allocation.** Normalize signed pair legs $(1,-b)$ by $1+|b|$, divide by
trailing realized leg volatility floored at $10^{-6}$ and sum across pairs.
Subtract the cross-sectional mean from aggregate weights, including idle names,
then normalize to unit gross $u$. This introduces a universe hedge and can dilute
the original pair ratio. PCA and reversal start from their asset signals.
For $F$ bars per year set
$w=u\min(G,L/\max|u_i|,\sigma_*/(\sqrt F\,{\rm sd}(Ru)))$
using the last k simple returns through the decision. Zero vectors stay cash.
Gross cap $G$, name cap $L$, zero net and forecast risk apply at rebalance only.
Realized volatility can exceed target after jumps or covariance changes.

**Accounting.** For pre-trade drifted weights $v$, turnover $T=\sum|w-v|$.
Last turnover also includes liquidation $\sum|w_i(1+R_i)|$.
Net return $r=w'R-cT-b\sum\max(-w_i,0)/F$ uses decimal one-way fee c and
annual borrow rate b. Next drifted weights are $w_i(1+R_i)/(1+r)$.
All holdings are fractional with zero cash yield. Financing spreads, changing
availability, nonlinear impact and execution slippage beyond the fee are omitted.

## Risk and inference

NAV compounds $V_t=V_0\prod(1+r_i)$. Drawdown is $V_t/\max_{0\le j\le t}V_j-1$.
MDD is its largest loss magnitude. CAGR is $(V_T/V_0)^{F/T}-1$.
Calmar divides CAGR by MDD. Sharpe is $\sqrt F\bar r/s_r$ at zero risk-free rate.
Sortino replaces $s_r$ with $\sqrt{\operatorname{mean}(\min(r,0)^2)}$.
Undefined denominators produce missing ratios. Rolling volatility is $\sqrt F s_r$,
and market factor beta is $\operatorname{cov}(r,M)/\operatorname{var}(M)$
both over rolling windows and globally. Beta captures linear exposure only.
Square-root annualization ignores serial dependence. Annual turnover and cost
burdens multiply bar means by F. Historical 95% VaR is minus the 5% sample
quantile and ES averages losses over the worst $\lceil .05T\rceil$ bars.
Rare extremes and changing regimes undermine both.

Circular block resampling draws uniform starting indices and concatenates contiguous
blocks modulo T, truncating to T. Common draws preserve cross-strategy dependence.
Percentile bounds use $F\bar r^*$ and one-sided null p is
$(1+\#\{\bar r^*-\bar r\ge\bar r\})/(B+1)$ over B simulations.
Holm adjusted p at sorted rank i is
$\min(1,\max_{j\le i}(m-j+1)p_{(j)})$ across all strategy columns.
This assumes valid marginal tests. Short blocks miss long dependence and sparse
returns weaken inference. These are conditional on the recorded experiment family.
Monte Carlo compounds F independent draws $\max(-1,2s_r\sqrt{3/5}\,t_5)$
per path and reports the 5th percentile. Unit-variance rescaling and doubled
volatility define a hypothetical heavy-tail stress, not a calibrated forecast.

## Expanded historical membership experiment

At each cutoff sort the effective S&P 500 ticker list by SHA-256 of the
ticker, retaining the first 135 without replacement or backfilling failures.
This stable deterministic sampling rule avoids ranking on future performance.
The download list is the union of fold samples. Rebuild eligibility separately
at each cutoff using only its membership, 504 training closes and an earlier
sector vintage. Require complete training data. An unverified gap in an eligible security
during evaluation stops the run instead of dropping the name after observing
the gap. Missing prices in inactive columns carry zero weight. The archive is
a reconstructed history, not an original publication-time feed. Ticker reuse,
renames, missing delisted prices and stale sectors remain potential biases.

Evaluate up to five highest Pearson return correlations per sector, including
stock–sector ETF combinations. QQQ and IWM have no single-sector mandate and
do not enter the pair pool. Test BY over the full within-sector family per
fold by assigning skipped hypotheses p=1. This conservative adjustment
retains the original test count despite training-period screening. Rank five
eligible exploratory spreads across sectors. No claim of sector neutrality
is made. The dollar-neutral projection uses the live universe. On a removal,
mask the security and suppress its pair at decision time, subject to the
usual one-bar execution lag. New additions wait for the next fold. PCA and
reversal use the fold universe for scores and only live names for allocation.

For refresh interval h, the frozen raw vector on fold day t is the daily
static sleeve vector observed at h floor(t/h), with t starting at zero.
Any intervening membership loss clears it until the next scheduled review.
The underlying signal state evolves daily, so a stop or exit between reviews
may be missed by the actual position. Risk scaling, cap enforcement and
constant-weight rebalancing still run daily. The ledger measures all trading,
including drift. The 5- and 21-session variants share the static pair set,
execution lag, costs and bootstrap draws. Both enter the same Holm family.
Comparisons against the earlier fixed universe conflate changes in sampling
and screening. The current experiment does not isolate a causal sector effect.

## Recovered listings and matched backtest

The prior price matrix is unchanged. Historical symbols index the added
columns, and membership, sampling, vintage sectors and all trading parameters
remain fixed. The data archive supplies adjusted prices through the last
quoted session. No return from an unrelated acquirer or recycled ticker is
spliced onto a delisted series. Normalized aliases are used only in their
sampled membership windows.

Only trailing missing quotes after a verified final close can receive a cash
mark. The original price file retains missing values. The fold model freezes
the mark for matrix continuity and masks the name when quotes stop. The
execution check removes an unavailable leg before projecting the remaining
weights to neutrality. A position carried into the first unquoted session earns
zero additional return on that leg, with normal trading and borrowing costs.
This assumes immediate settlement at the final mark. It ignores actual deal
terms, exchange ratios and payment delays. There are 17 series endings, of
which XEC had already left the active fold. See results/terminal_weights.csv.

For a sensitivity check add or subtract 0.10 times the sum of absolute
terminal weights to the portfolio return on each settlement day and compound
the modified path. This is a deliberately adverse or favorable mark scenario,
not an observed payout. The comparison CSV uses new minus old differences.
The interval and Holm columns use the same block bootstrap as above applied
to paired daily differences, testing positive improvement separately from
positive returns. CAGR differences are geometric. Their intervals are not
estimated by the arithmetic mean test. The effect includes changes to pair
rankings, portfolio construction and risk estimates, so it cannot measure
all survivorship bias in the original market universe.

## Contract consideration and historical sector corrections

The preceding last-mark method is the archived mark_results baseline.
The current experiment uses the [deal evidence](data/events/SOURCES.md)
and local valuation ledger in data/events/payouts.csv. For cash C and exchange
ratio h per original share, use the first post-target US close S of the
successor and last unadjusted target close P. The event return is
(C + h S) / P − 1. This is applied once to signed holdings. Using adjusted
target levels as the denominator would mix price bases. Earlier daily
returns still use adjusted prices. The transaction model assumes fractional
ownership, liquidation at that close, ordinary portfolio turnover costs
and no taxes, delivery delays or separate fractional-share commissions.
Actual account execution prices are unknown. The price table remains sparse
after delisting. No successor return is used for selection or future signals.

Abiomed holders received $380 plus one non-tradable CVR. Walgreens holders
received $11.45 plus one non-transferable DAP right. No cash distribution on
either right was verified within the study ending December 2025. The main
ledger recognizes only confirmed closing cash. The rights_cap scenario adds
$35 and $3 respectively at settlement as a sensitivity test. This is neither
observed cash nor fair value. Signed short positions can lose in this scenario.

The sector supplement is applied only when an earlier snapshot lacks a label
and the effective date precedes or equals the training cutoff. It covers
ABMD and FLT in January 2019, July 2019 and January 2020 and VIAC in January
2020. The VIAC assignment uses the December 2019 CBS continuity announcement
and the Communication Services sector fund's year-end holdings as corroboration.
The filing itself was published later. Historical sector corrections change
the tradable set, training tests, hedges and portfolio weights.

First rerun with the supplemented universe and the prior cash marks.
Then apply deal returns to the same targets, recomputing drift and fees.
The two sequential differences in geometric CAGR are sector_delta and
payout_delta. This decomposition is exact under the engine's price-only
signals, which do not depend on realized portfolio wealth. Paired inference
uses the full change. Columns adverse and favorable shock event returns by
ten percentage points against or with each position, holding costs fixed.

## Remaining point-in-time sector records

The default sector_updates run adds records only where the original snapshot
and earlier supplement had no label. The effective date and publication date
must both be on or before the decision close. The 2019–2024 source links,
dates and names are in [sector_updates.csv](data/pit/sector_updates.csv).
Sector names are normalized to match the existing GICS labels.

Twelve tickers use contemporaneous S&P index notices. For META and WTW,
issuer notices establish the ticker changes from FB and WLTW. Their prior
sectors are in the October 2021 snapshot. The three combinations use historical
predecessor classifications as proxies. LHX uses Harris in the March 2019
Industrial Select Sector SPDR holdings and L-3 in the April 2018 snapshot.
VTRS uses Mylan and Pfizer in August 2020. SW uses WestRock in July 2024.
Issuer announcements establish the combination or new listing. These proxies
are less direct than a licensed point-in-time classification feed.

The comparison now references event_results, which already used contract
settlements. Pair selection, portfolio weights and returns are recomputed
after adding the missing names. Both arms have identical event terms.
Differences can still reflect changes in exposure to those events. The paired
bootstrap tests improvement against the immediately preceding run. It does
not adjust for informal comparisons across older research iterations.

## Training-window recovery

The current comparison uses sector_results as the previous run. Recompute
the 504-session window ending at each original cutoff, including that session.
For each previously incomplete window report the two non-null counts and
the difference between 504 and the new count. All 43 rows are traceable
by cutoff and historical symbol. Cached Yahoo responses for AvalonBay,
Leggett & Platt and Bio-Techne each contained one observation dated in
2026. They produced entirely empty columns on the 2017–2025 calendar.
Replace only those columns with complete adjusted closes from the pinned
December 2026 archive. Its source tags are Tiingo for AVB and LEG and
Yahoo for TECH. The original observed price series are unchanged.

The available trading calendars for CEG, CTVA, OTIS and SOLV match the
archive. They include early when-issued sessions where reported. An issuer's
anticipated trading start can differ slightly from the first recorded quote.
Even the closest failed window for each of the four begins before that
security could trade. The excluded windows therefore cannot be completed
with an earlier quote or two. Parent-company returns, unrelated former
tickers and backfilled pre-listing values are inappropriate for this test.
No changes were made to the sampling, training requirement, prior sector
evidence, transaction model, settlement terms or bootstrap settings.
The comparison measures the effect of restoring histories including any
consequent changes in pair selection, weights and exposures.
