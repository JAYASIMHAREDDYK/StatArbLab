# Data sources and redistribution

Review dated 19 December 2026. Public access alone does not grant permission to republish. This review records the evidence found, without certifying rights for any particular account or use.

| Source | Evidence and repository treatment |
|---|---|
| Yahoo Finance and the Matplotlib Stocks.csv example | [Yahoo's provider notice](https://help.yahoo.com/kb/account/SLN2310.html) prohibits redistribution. The bundled sample credits Yahoo. The [Matplotlib software license](https://matplotlib.org/stable/users/license.html) does not independently establish rights to third-party quotes. Read the sample locally. |
| Tiingo | [Terms of use](https://app.tiingo.com/tos/) require specific permission for redistribution. No permission was supplied. The price extract stays local. |
| Mixed historical archive | The [December release](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12) combines sources including Yahoo, Tiingo and CRSP. No blanket redistribution grant was established for the release or its extracts. Keep original files, price panels and cached responses private. |
| Historical membership | The [membership repository](https://github.com/fja05680/sp500/blob/master/LICENSE) has an MIT license. [S&P index terms](https://www.spglobal.com/spdji/en/disclaimers/) separately restrict content. No constituent history is bundled. |
| Sector snapshots | Current [package metadata](https://github.com/datasets/s-and-p-500-companies/blob/main/datapackage.json) lists CC BY-SA 4.0. Check the exact vintage, attribution and share-alike obligations before redistribution. The repository pins revisions without copying the snapshots. |
| Corporate actions | [Evidence links](../data/events/SOURCES.md), manually recorded transaction terms, classification corrections and [listing references](../data/history/spinoffs.csv) support the calculations. Full filings, vendor prices and index tables are excluded. |

The checked-in reports summarize the project's own aggregate calculations. HTML can embed individual prices and should stay local. No CI job publishes market data or uploads the generated dashboard. Confirm permissions with the relevant providers before distributing additional outputs, using a commercial feed or offering a hosted service.
