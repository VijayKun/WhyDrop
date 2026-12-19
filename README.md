# WhyDrop

**Why did customer ratings fall?** WhyDrop helps ecommerce operations teams compare delivery delays and reviews. The dashboard uses Streamlit, Snowflake SQL and optional Google Gemini reports.

Built by CodeBros for DrishtiConn at MITS Gwalior.

[Download the CodeBros pitch report](WhyDrop-Pitch.pdf)

![WhyDrop dashboard](preview.png)

## Live dashboard

[Open WhyDrop](https://whydrop-topaz.vercel.app). The public Streamlit application connects to Snowflake with restricted service credentials. Use Upload your data to preview and load the sample file into a session-specific temporary table. Use only non-sensitive records. Gemini receives aggregate summaries and questions. Production requires server-side WHYDROP_SNOWFLAKE and GEMINI_API_KEY secrets.

## Run locally

Use Python 3.12–3.14 in a virtual environment. The demo works without credentials.

```sh
python -m pip install -r requirements-local.txt
python launch.py --offline
```

Open [the offline app](http://127.0.0.1:8512). Offline mode uses SQLite with the same CSV and analytical queries. Start through the launcher so the connection is initialized.

## Run with Snowflake

Configure a named Snowflake Python connector profile called `whydrop` in your user connections.toml. Use a sandbox role with a warehouse and permission to create the database WHYDROP_OLIST and tables in its PUBLIC schema. Alternatively create an untracked account.local.json containing the fields account, user and warehouse. The launcher then prompts for credentials locally.

```sh
python launch.py
```

Open [the live app](http://127.0.0.1:8511). The first run loads 52,462 orders into a transient Snowflake table, checks row and distinct order counts, and reuses the table on later runs. Snowflake computes monthly changes using LAG, state aggregates and order evidence. SQL explorer shows query IDs for verification. Results are cached for 15 minutes. Compute and storage can consume credits. The Olist table persists after the app closes. Additional imports use temporary tables in the current connection.

For optional AI, supply GEMINI_API_KEY through your local environment, or run `python gemkey.py` on Windows for encrypted local storage. Gemini receives the question, monthly aggregates and selected state summaries. For imported CSVs, enable sharing only if permitted. Check AI interpretations against the SQL results. Never commit credentials.

## Demo in one minute

1. Choose March 2018. The average dropped from 3.88 to 3.81 stars while late deliveries rose from 14.0% to 18.7%.
2. Compare 1,296 late orders averaging 2.07 stars with 5,652 on-time orders averaging 4.21. Open SQL explorer to verify the source.
3. In What-if lab, move half the late orders to on time. The simulation assigns those orders the on-time group average. Route, seller and product mix can also affect ratings. This comparison cannot establish causality.
4. Generate an AI report or ask “Which states had the most late orders in March?”
5. Import example_olist.csv. March 2025 has no late orders, so the simulator explains why it cannot estimate an effect. Restore Olist afterwards.

## Source and preparation

[Olist, Brazilian E-Commerce Public Dataset, Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The included olist.csv is a derived dataset shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). For noncommercial use with attribution and share-alike.

To regenerate, download the original Kaggle archive and run `python prepare.py path/to/archive.zip`. The script joins orders, customers, payments and reviews, keeps delivered orders purchased January through August 2018 with payment and review data, sums payments in Brazilian reais, selects the latest review by response timestamp and flags delivery after the estimated calendar date. No review text or customer identifiers are included. The small import example is synthetic.

