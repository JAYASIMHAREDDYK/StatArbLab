# Architecture

## From observations to reports

The simulation takes data frames and configuration values. It has no dependency on Plotly, Matplotlib or HTML. The command-line runner saves ledgers before rendering.

```mermaid
flowchart TD
    A[Monthly example or user CSV] --> B[data.py · clean and align]
    C[Daily prices and dated records] --> D[universe.py · eligibility and sector matching]
    B --> E[engine.py · walk-forward simulation]
    D --> E
    E <--> F[models.py · training and filtering]
    E --> G[engine.py · account for costs and drift]
    G --> H[risk.py · metrics and resampling]
    H --> I[run.py · local CSV ledgers]
    I --> J[report.py · offline charts and HTML]
    K[Previous experiment] --> L[compare.py · paired inference]
    I --> L
    L --> J
    I --> M[research_report.py · aggregate Markdown]
    L --> M
```

## Decision and execution timing

```mermaid
sequenceDiagram
    participant U as Universe
    participant M as Models
    participant P as Portfolio
    participant A as Accounting
    U->>M: Dated membership and prices through training cutoff
    M->>M: Screen pairs and fit parameters
    loop Each out-of-sample return
        M->>P: Signal using information through close t
        U->>P: Apply membership and tradability rules
        P->>P: Size, neutralize and enforce limits
        P->>A: Execute targets at close t+1
        A->>A: Book return through t+2, costs and settlements
        A->>P: Carry drifted holdings to next rebalance
    end
```

A fold resets the signal state. The ledger retains prior holdings for turnover. See [the mathematical notes](../METHODS.md) for assumptions and [reproduction](reproduction.md) for the order of runs.
