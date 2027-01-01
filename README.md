# Stock Sentiment QA

A data quality case study for financial news. It checks which stocks a headline refers to, whether the tone is correct for each stock, and how syndicated articles change the overall reading. Python and PostgreSQL run the checks. An MT5 panel lets a trader review the results on a chart.

## Case study: Tesla deliveries, 2 January 2026

![Two charts showing the effect of removing repeated articles and Tesla's daily closes](docs/tesla-case.png)

In nine sampled documents, eight summaries carried a negative Tesla label and one highlighted a positive result in energy storage. Three pages carried the same Reuters report and two carried the same AP report. Counting each wire story once brought the sample from **9 documents to 6 stories**. The net tone moved from **−77.8% to −66.7%**, a change of **11.1 percentage points**.

Net tone is the share labeled positive minus the share labeled negative. The calculation uses reference labels so that the comparison isolates the effect of repeated coverage. Stories from different newsrooms can still cover the same event. They remain separate here because the check groups republication of the same wire copy.

- The [SEC filing](https://www.sec.gov/Archives/edgar/data/1318605/000162828026000016/0001628280-26-000016-index.htm) was accepted at 09:20 ET. The case uses the storage record in its attached release as a positive item.
- [TechCrunch](https://techcrunch.com/2026/01/02/tesla-annual-sales-decline-9-as-its-overtaken-by-byd-as-global-ev-leader/) published its delivery story at 11:17 ET. It was too late for an opening decision. The sample also includes documents whose exact publication time is missing.
- TSLA closed at **$438.07** on 2 January, down **2.59%** from the previous close of **$449.72**. The price chart gives historical context. The analysis does not measure a causal effect or strategy performance. [Daily prices](https://www.statmuse.com/money/ask/tesla-stock-price-from-dec-2025-to-jan-2026)

## Headline evaluation

| 37 evaluation documents, 36 reference mentions | Baseline | Context rules |
| --- | ---: | ---: |
| Ticker precision | 33/35 (94.3%) | 36/36 (100.0%) |
| Ticker recall | 33/36 (91.7%) | 36/36 (100.0%) |
| Tone accuracy on correctly matched tickers | 28/33 (84.8%) | 31/36 (86.1%) |
| Correct ticker and tone per reference mention | 28/36 (77.8%) | 31/36 (86.1%) |

The baseline identifies the first known company name or ticker and counts directional words. The context rules recognize common product aliases, exclude matches such as a museum's Tesla coil, consider multiple tracked companies, and add simple finance phrases. One miss illustrates the limits: the context rules read that Tesla beat delivery expectations as neutral. The vocabulary needs a way to handle comparisons with expectations.

The dataset contains **79 paraphrases of sourced material** about AAPL, NVDA and TSLA, including two negative controls. Original sources are linked in every row. The three groups contain 33 development documents, 37 evaluation documents and nine case-study documents. The date cutoff is 1 March 2026, apart from the separate Tesla case and one undated negative control assigned to evaluation. I curated and labeled the records for this project. This is a retrospective QA exercise based on a small, intentionally selected sample. It has no independent second annotator or blind validation set.

## Run locally

Requires Python 3.10 or later and Docker with Compose. Run these commands from the project directory.

1. Copy `.env.example` to `.env`. Replace the placeholder password in both `POSTGRES_PASSWORD` and `DATABASE_URL` with the same local password. Use a URL safe password, or percent encode special characters in the connection URL.
2. Start PostgreSQL 17 and install the Python dependency.

   ```bash
   docker compose up -d --wait
   python -m pip install -r requirements.txt
   ```

3. Load `DATABASE_URL` into your shell. In Bash or zsh, run:

   ```bash
   set -a
   . ./.env
   set +a
   ```

   In PowerShell, run:

   ```powershell
   $env:DATABASE_URL = ((Get-Content .env | Select-String '^DATABASE_URL=').Line -replace '^DATABASE_URL=', '')
   ```

4. Rebuild the database tables and export the reports. Run the test to check the exact evaluation counts.

   ```bash
   python analyze.py
   python -m unittest discover -s tests -v
   ```

Use a dedicated project database because the pipeline rebuilds its four tables on each run. The test uses a temporary schema. The generated metrics, Tesla case summary and MT5 review file are in `output/`. To rebuild the Tesla figure, install matplotlib and run `python plot_case.py`. Use `docker compose down` to stop PostgreSQL. The named volume retains its data.

### SQL changes

- Python inserts use psycopg’s `%s` placeholders and pass values separately.
- The schema uses `DATE` and `TIMESTAMP WITH TIME ZONE`. Missing source dates and times become SQL `NULL`.
- Price columns use `DOUBLE PRECISION` to match SQLite’s double precision storage.
- The Tesla query casts each true or false comparison to an integer before summing it.
- The existing metrics query works in PostgreSQL with the same arithmetic and rounding.
- The original schema has no `AUTOINCREMENT` columns, so no identity column is needed.

## Review in MT5

1. From **File > Open Data Folder**, copy `mt5/SentimentQA.mq5` into `MQL5\Experts`.
2. Copy `output/SentimentQA_review.tsv` and `output/case_summary.tsv` to the MetaTrader shared folder `%APPDATA%\MetaQuotes\Terminal\Common\Files`.
3. Compile the EA in MetaEditor with **F7** and attach it to any chart. For an event marker, use a Tesla chart and set **TeslaBrokerSymbol** to the broker's exact symbol. The marker shows the event date in chart time. It does not show the publication minute.
4. The panel starts in the Tesla case. Select **Previous** or **Next** to review sources. **All news** expands the list, and **Review flags** shows model errors, fixes and syndicated copies.

The MT5 source still needs a MetaEditor compile and chart test. The figure above was generated from the exported data.

## Related project

[Quant Direction MT5](https://www.mql5.com/en/market/product/175045) combines price signals across eight timeframes and shows where scalping, intraday and swing readings agree. This case study applies a related idea to financial news, with a record of what changed when the input data was cleaned.
