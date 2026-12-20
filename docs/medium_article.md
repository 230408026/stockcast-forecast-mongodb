# Forecasting Daily Retail Demand with MongoDB and Gradient Boosting

*Medium article draft for the CMP307 Database Management Systems project — Taylan Emre Timur, 230408026*

Retail demand forecasting is usually taught as a modelling exercise: load a CSV, create lag
features, fit a regressor and print an error score. For my CMP307 project I wanted the database to
be part of the workflow instead of a file that sits on disk. The result is **StockCast**, a daily
demand forecasting project where MongoDB stores the sales history, the model reads its training data
from the database, and the predictions are written back into MongoDB for a dashboard to display.

## Data and database layout

The dataset is synthetic and reproducible: three stores in Istanbul, Ankara and Izmir sell four
product categories (Beverages, Snacks, Dairy and Bakery) over 730 days, giving 8,760 daily
documents. Each document keeps the date as a BSON `Date`, the store and category, units sold, the
unit price and a promotion flag. Storing one observation per document makes daily filtering and
date-range queries natural.

Three collections organise the system:

- `sales`: the raw daily observations (8,760 documents)
- `forecasts`: test-window predictions (1,728 documents per run) with actual units and errors
- `model_runs`: one document per training run with parameters, the cutoff date, metrics and feature
  importances

The main index on `sales` is a compound index on `(store_id, category, date)`. Exact matches on
store and category followed by a range on date make it useful for pulling one series over a time
window.

## Building time-series features from the database

The pipeline reads the collection with PyMongo and sorts each store–category series by date. It
computes `lag_7`, `lag_14` and a seven-day rolling mean shifted by one day so that the current
day's target never leaks into its own input. It also derives day-of-week, month, day-of-year and
weekend flags from the BSON date. After dropping the first 14 incomplete days per series, 8,592
rows remain.

The split is chronological: the first 80% of dates train the model and the last 20% test it. The
cutoff is **10 August 2026**, with 6,864 training rows and 1,728 test rows from 144 days.

## Model and results

A scikit-learn `ColumnTransformer` standardises the numeric columns and one-hot encodes store and
category. The regressor is `GradientBoostingRegressor` with 300 trees, learning rate 0.06 and
maximum depth 3. On the test window the model achieved:

| Metric | Value |
|---|---:|
| RMSE | 3.0118 units |
| MAE | 2.2365 units |
| R² | 0.9022 |
| MAPE | 5.50% |

The mean absolute error is about 2.24 units against a mean daily demand of roughly 40 units. The
three historical-demand features dominate the model: `rolling_7_mean` (0.4030), `lag_7` (0.2525)
and `lag_14` (0.1844). Promotion is next at 0.0888, which fits the 11% promotion frequency and the
sales lift built into the generator.

Every test prediction is written to the `forecasts` collection with one `insert_many()` call. A
forecast document looks like this:

```json
{
  "run_id": "fc_20261220T193146Z",
  "date": "2026-12-31T00:00:00Z",
  "store_id": "S1",
  "category": "Bakery",
  "actual_units": 35,
  "predicted_units": 35.73,
  "abs_error": 0.73,
  "pct_error": 2.08
}
```

The dashboard (`src/app.py`, port 8061) uses a dark sidebar for the run metrics and store filter.
Its main area draws an actual-vs-predicted line chart from a daily MongoDB aggregation, shows a
store-level error breakdown, lists the ten most recent forecasts and displays the top feature
drivers. Choosing a store in the sidebar re-queries `forecasts` with a `store_id` filter. Nothing on
the page is hard-coded; the values come from MongoDB on each request.

## Why the index matters

I benchmarked a typical time-series query — one store and category over a five-month date range,
sorted by date — 100 times. With the compound index the average was **2.153 ms**; after dropping
the compound and date indexes, the same query averaged **8.607 ms**. That is a 4× slowdown on only
8,760 documents. As history grows over more stores and years, a collection scan keeps growing while
the index visits only the requested series window.

The project also showed a trade-off on the modelling side. One document per sale makes ingestion
and range queries simple, but lags and rolling windows have to be computed after loading each
series into Python. Embedding a whole 730-day series inside one document would avoid that in
Python, but it would make date filters and partial updates harder. The current schema keeps the
database flexible and lets the pipeline do the time-series shaping.

## Conclusion

StockCast connects both directions of the database–ML loop: MongoDB supplies the observations and
receives the forecasts, and the dashboard reads only from the database. The model explains about
90% of the variance in the held-out period with a 5.5% MAPE, and the compound index cuts the
representative query time to a quarter. Future work would add holiday and stock-out features,
forecast future dates beyond the last observation, and schedule the pipeline after each business
day closes.

*Source code, architecture diagram and full report are in the project repository
(`stockcast-forecast-mongodb`).*
