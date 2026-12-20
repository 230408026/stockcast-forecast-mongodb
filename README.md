# StockCast — Daily Retail Demand Forecasting with MongoDB and Gradient Boosting

**Course:** CMP307 Database Management Systems (2026–2027 Fall)  
**Student:** Taylan Emre Timur — 230408026  
**GitHub:** https://github.com/230408026/stockcast-forecast-mongodb  
**Project report:** [`docs/report.pdf`](docs/report.pdf)  
**Architecture diagram:** [`docs/architecture.png`](docs/architecture.png)  
**Medium article draft:** [`docs/medium_article.md`](docs/medium_article.md)  
**Demo video:** recorded separately by the author and attached to the final project submission.

StockCast is a time-series forecasting project built around a two-way MongoDB–model loop. Daily
retail sales for three stores and four product categories are stored in MongoDB, read back through
PyMongo to build lag features, predicted with a Gradient Boosting regressor, and written back to
the database as forecast documents. A read-only dashboard with a sidebar metric panel, an
actual-vs-predicted demand chart, a store filter and live tables displays the latest run from
MongoDB queries.

## Architecture

```
sales.csv ──► src/pipeline.py ──find()──► MongoDB (stockcast)
                      ▲                     │  sales (8,760)
                      └──insert_many()──────┤  forecasts (1,728)
                                            │  model_runs (1)
                                   read ───►└──► src/app.py (dashboard :8061)
```

## Dataset

- 8,760 daily records: 3 stores × 4 categories × 730 days (2025-01-01 – 2026-12-31).
- Stores: S1 Istanbul, S2 Ankara, S3 Izmir. Categories: Beverages, Snacks, Dairy, Bakery.
- Fields: `date`, `store_id`, `store_name`, `category`, `units_sold`, `unit_price`,
  `promotion`.
- Generated deterministically with seed 408026 by `python -m src.generate_data`.

## MongoDB model

Database: `stockcast`

| Collection | Documents | Purpose |
|---|---:|---|
| `sales` | 8,760 | Raw daily sales observations (BSON Date) |
| `forecasts` | 1,728 per run | Test-window predictions with actual and error fields |
| `model_runs` | 1 per run | Parameters, metrics, cutoff date, feature importances |

Indexes:

- `sales`: `idx_store_category_date` (`store_id`, `category`, `date`), `idx_sale_date` (`date`)
- `forecasts`: `idx_forecast_run_date` (`run_id`, `date` desc),
  `idx_forecast_run_store_category_date` (`run_id`, `store_id`, `category`, `date`)
- `model_runs`: `uq_forecast_run` (`run_id` unique)

## Feature pipeline and model

- Per store–category series: `lag_7`, `lag_14`, shifted `rolling_7_mean`.
- Calendar and context features: `day_of_week`, `month`, `day_of_year`, `is_weekend`,
  `promotion`, `unit_price`, plus one-hot `store_id` and `category`.
- 8,592 feature rows after dropping the first 14 incomplete days.
- Chronological split at **2026-08-10**: 6,864 train rows / 1,728 test rows.
- `GradientBoostingRegressor(n_estimators=300, learning_rate=0.06, max_depth=3, random_state=42)`.

| Metric (test window) | Value |
|---|---:|
| RMSE | 3.0118 units |
| MAE | 2.2365 units |
| R² | 0.9022 |
| MAPE | 5.50% |

Top features: `rolling_7_mean` 0.4030, `lag_7` 0.2525, `lag_14` 0.1844, `promotion` 0.0888.

Index benchmark (sales series range query, 100 repeats, 153 matches in 8,760 docs):

| Plan | Avg. query time |
|---|---:|
| With `idx_store_category_date` | 2.153 ms |
| Without compound/date index | 8.607 ms |
| Speedup | 4.00× |

## Setup and run

Requirements: Python 3.10+ (tested with 3.14.3), MongoDB 8.0 (local `mongod` or Docker).

```powershell
# 1) Start MongoDB (choose one)
mongod --dbpath C:\data\stockcast-db --port 27017 --bind_ip 127.0.0.1
docker compose up -d

# 2) Python environment
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3) Data, database load, training, forecasts and benchmark
python -m src.generate_data
python -m src.pipeline --seed-db --train
python -m src.benchmark
python -m src.queries

# 4) Dashboard
python -m src.app            # http://127.0.0.1:8061/  and  /api/forecast
```

Environment variables (see `.env.example`): `MONGO_URI` (default
`mongodb://127.0.0.1:27017`), `MONGO_DB` (default `stockcast`), `APP_PORT` (default `8061`).

## Project structure

```
stockcast-forecast-mongodb/
├── data/raw/sales.csv
├── docker-compose.yml
├── docs/
│   ├── architecture.png
│   ├── dashboard.png
│   ├── last_run.json
│   ├── benchmark.json
│   ├── query_output.txt
│   ├── medium_article.md
│   └── report.pdf
├── src/
│   ├── generate_data.py
│   ├── pipeline.py
│   ├── benchmark.py
│   ├── queries.py
│   └── app.py
├── tools/
│   ├── make_diagram.py
│   ├── screenshot_dashboard.js
│   ├── build_report.py
│   └── render_pdf.js
├── requirements.txt
└── README.md
```

## Report sections

The 12-page report (`docs/report.pdf`) includes a cover page, abstract, background and problem
definition, solution architecture with the three-stage flow diagram, data model and MongoDB
collection design, building and running StockCast, evaluation of forecasts (accuracy, feature
importance, dashboard, index benchmark and data-structure discussion), discussion and future work,
and references.
