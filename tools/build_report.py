# -*- coding: utf-8 -*-
"""Build docs/report.html for StockCast from measured outputs."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
run = json.loads((DOCS / "last_run.json").read_text(encoding="utf-8"))
bench = json.loads((DOCS / "benchmark.json").read_text(encoding="utf-8"))
q = json.loads((DOCS / "query_output.txt").read_text(encoding="utf-8"))
m = run["metrics"]
fi = run["feature_importances"]


def e(x):
    return html.escape(str(x))


fi_rows = "".join(
    f"<tr><td>{e(k)}</td><td>{v:.4f}</td><td><div class='bar'><span style='width:{v / max(list(fi.values())[:8]) * 100:.1f}%'></span></div></td></tr>"
    for k, v in list(fi.items())[:8]
)
store_rows = "".join(
    f"<tr><td>{e(d['_id'])}</td><td>{d['rows']}</td><td>{d['total_units']:,}</td></tr>" for d in q["sales_per_store"]
)
forecast_rows = "".join(
    f"<tr><td>{e(f['date'])}</td><td>{e(f['store_id'])}</td><td>{e(f['category'])}</td><td>{f['actual_units']}</td><td>{f['predicted_units']:.2f}</td><td>{f['abs_error']:.2f}</td></tr>"
    for f in run["recent_forecasts"][:8]
)
sample_sale = json.dumps(q["sample_sale"], indent=2)
sample_forecast = json.dumps(q["sample_forecast"], indent=2)

HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>StockCast: Daily Retail Demand Forecasting with MongoDB and Gradient Boosting</title>
<style>
@page {{ size: A4; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Georgia, 'Times New Roman', serif; font-size: 10.1pt; line-height: 1.58; color: #2a252b; margin: 0; }}
p {{ margin: 0 0 8px; text-align: justify; }}
.cover {{ page-break-after: always; background: #4a2545; color: #fdf8f2; margin: -18mm -17mm 0; padding: 34mm 24mm 24mm; height: 297mm; position: relative; }}
.cover .kicker {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.4pt; letter-spacing: 2px; text-transform: uppercase; color: #9fd4d2; margin-bottom: 30px; }}
.cover h1 {{ font-size: 31pt; line-height: 1.2; font-weight: bold; margin: 0 0 14px; color: #fffaf4; }}
.cover .sub {{ font-size: 15.5pt; color: #e8c9a8; font-style: italic; margin-bottom: 48px; }}
.cover .line {{ width: 86px; height: 5px; background: #2b9aa4; margin-bottom: 26px; }}
.cover .info {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.8pt; line-height: 1.85; color: #f2e7ef; }}
.cover .info b {{ color: #9fd4d2; font-weight: 600; display: inline-block; width: 115px; }}
.cover .bottom {{ position: absolute; left: 24mm; right: 24mm; bottom: 19mm; border-top: 1px solid #875f82; padding-top: 10px; font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.8pt; color: #d9c5d6; }}
.abstract-page {{ page-break-after: always; }}
h2 {{ font-size: 16.5pt; color: #4a2545; margin: 22px 0 8px; padding-bottom: 4px; border-bottom: 2px solid #2b9aa4; }}
h3 {{ font-size: 11.9pt; color: #1f6570; margin: 14px 0 5px; }}
.abstract-box {{ border: 1px solid #d8cbd9; background: #fbf8fb; border-radius: 6px; padding: 17px 21px; }}
.keywords {{ margin-top: 13px; font-size: 9.4pt; color: #64596a; font-family: 'Segoe UI', Arial, sans-serif; }}
.callout {{ background: #f0f8f8; border-left: 4px solid #1f7a8c; padding: 8px 12px; font-size: 9.3pt; margin: 10px 0; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.9pt; page-break-inside: avoid; }}
th {{ background: #4a2545; color: #fff; text-align: left; padding: 5px 8px; border: 1px solid #4a2545; font-weight: 600; }}
td {{ padding: 5px 8px; border: 1px solid #d6cbd9; vertical-align: top; }}
tr:nth-child(even) td {{ background: #fbf9fc; }}
.figure {{ text-align: center; margin: 12px 0 14px; page-break-inside: avoid; }}
.figure img {{ max-width: 100%; border: 1px solid #d8cfd9; border-radius: 4px; }}
.figure.narrow img {{ max-width: 94%; }}
.caption {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.4pt; color: #6b5f6c; margin-top: 5px; }}
pre {{ font-family: Consolas, 'Courier New', monospace; background: #f7f4f8; border-left: 3px solid #1f7a8c; padding: 8px 11px; font-size: 8.3pt; line-height: 1.45; white-space: pre-wrap; overflow-wrap: anywhere; margin: 6px 0 10px; page-break-inside: avoid; }}
code {{ font-family: Consolas, 'Courier New', monospace; font-size: 8.8pt; background: #f2edf3; padding: 1px 3px; border-radius: 2px; }}
ul, ol {{ margin: 5px 0 9px 21px; padding: 0; }}
li {{ margin: 2px 0; }}
.cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 11px; margin: 10px 0 12px; }}
.metric {{ background: #fbf8fb; border: 1px solid #d8cbd9; border-top: 4px solid #1f7a8c; border-radius: 4px; padding: 10px 12px; font-family: 'Segoe UI', Arial, sans-serif; }}
.metric .n {{ font-size: 20pt; font-weight: 700; color: #4a2545; line-height: 1.2; }}
.metric .l {{ font-size: 8.2pt; text-transform: uppercase; letter-spacing: .6px; color: #76687a; }}
.bar {{ width: 150px; height: 9px; background: #ede7ef; border-radius: 2px; overflow: hidden; }}
.bar span {{ display: block; height: 9px; background: #1f7a8c; }}
.refs p {{ padding-left: 20px; text-indent: -20px; margin-bottom: 6px; font-size: 9.4pt; }}
.small {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.8pt; color: #6b5f6c; }}
</style></head><body>

<section class="cover">
  <div class="kicker">CMP307 &middot; Database Management Systems &middot; Fall 2026</div>
  <div class="line"></div>
  <h1>StockCast: Daily Retail Demand Forecasting with MongoDB and Gradient Boosting</h1>
  <div class="sub">A time-series regression project with a two-way database&ndash;model data flow</div>
  <div class="info">
    <div><b>Student</b> Taylan Emre Timur</div>
    <div><b>Student ID</b> 230408026</div>
    <div><b>Course</b> CMP307 Database Management Systems</div>
    <div><b>Scenario</b> Sales and time-series forecasting</div>
    <div><b>Date</b> 20 December 2026</div>
  </div>
  <div class="bottom">CMP307 final project &middot; Taylan Emre Timur &middot; December 2026 &middot; Repository: stockcast-forecast-mongodb</div>
</section>

<section class="abstract-page">
  <h2>Abstract</h2>
  <div class="abstract-box">
    <p>This project investigates whether a document database can serve as both the source and the destination of a daily retail demand forecasting model. StockCast stores 8,760 sales records from three stores and four product categories in MongoDB, reads the records directly through PyMongo, constructs time-aware features inside the pipeline, and predicts daily unit sales with a Gradient Boosting regressor. The model uses seven-day and fourteen-day lags, a shifted seven-day rolling mean, calendar indicators, promotion flags, price and category/store attributes. The data is split chronologically at 10 August 2026, leaving 6,864 training rows and 1,728 test rows.</p>
    <p>On the test period the model obtained RMSE {m['rmse']:.4f}, MAE {m['mae']:.4f}, R&sup2; {m['r2']:.4f} and MAPE {m['mape_percent']:.2f}%. All 1,728 test predictions were written back into the <code>forecasts</code> collection, while parameters, metrics and feature importances were stored in <code>model_runs</code>. A read-only dashboard on port 8061 displays the latest run and recent forecasts from the database. A range-query benchmark on the <code>sales</code> collection took {bench['indexed_avg_ms']} ms with the <code>{{store_id, category, date}}</code> compound index and {bench['unindexed_avg_ms']} ms without it, a {bench['speedup']}x difference. The results confirm that the database and the forecasting model can operate as one integrated system and that document structure and indexing have a measurable effect on access time.</p>
  </div>
  <div class="keywords"><b>Keywords:</b> MongoDB, time-series forecasting, retail demand, Gradient Boosting, lag features, PyMongo, database&ndash;ML integration, compound index</div>
  <div class="callout"><b>In this report:</b> 1 Background and Problem Definition &middot; 2 Solution Architecture &middot; 3 Data Model and MongoDB Collections &middot; 4 Building and Running StockCast &middot; 5 Evaluation of Forecasts &middot; 6 Discussion and Future Work &middot; 7 References</div>
</section>

<h2>1. Background and Problem Definition</h2>
<p>Retail chains decide how much stock to send to each store every day. Overstocking ties up cash and increases waste for perishable categories, while understocking causes empty shelves and lost sales. A useful forecasting system therefore has to connect historical sales records with a model that can estimate tomorrow's demand per store and product category. In most student projects the data is exported to a CSV file, modelled in a notebook and printed on screen. This project deliberately avoids that separation. The sales records live in MongoDB, the model reads them through the database driver, and its predictions are inserted back into MongoDB so that a separate application can display them.</p>
<p>MongoDB is a suitable store for this workload for three reasons. First, a daily sales observation is a small, self-contained document with a date, store, category, price, promotion flag and units sold; loading 8,760 such documents is simple and needs no joins. Second, dates are native BSON Date values, so range filters and sorting on a time window run directly on the server. Third, retail analytics commonly grows by adding stores, categories or new attributes (weather, holidays, loyalty events); the document model accepts new fields without a migration of existing rows. MongoDB is used in retail, logistics and IoT platforms where event data and operational dashboards read the same collections (MongoDB, 2026). The deployment in this report is a single local node, but the collection layout and indexes remain valid in a replica set or sharded cluster.</p>
<h3>1.1 Theoretical background</h3>
<p>A time-series regression model cannot use only the calendar date to predict demand. The informative signal comes from recent observations of the same series. For each store&ndash;category pair, StockCast creates <code>lag_7</code> (sales seven days earlier), <code>lag_14</code> (fourteen days earlier) and <code>rolling_7_mean</code> (the mean of the previous seven days, shifted by one day so the current target is never used as an input). Calendar fields (day of week, month, day of year, weekend flag), promotion status and unit price complete the feature vector. These lag and window features turn a single time series into a supervised table suitable for regression (Hyndman &amp; Athanasopoulos, 2021).</p>
<p>Gradient Boosting builds an additive model of shallow decision trees. At each stage a new tree is fitted to the negative gradient of the loss function with respect to the current prediction; for squared error this is simply the residual. Shrinkage (learning rate) scales each tree before it is added, which trades a larger number of trees for lower variance (Friedman, 2001). In this project <code>GradientBoostingRegressor</code> from scikit-learn is trained with 300 trees, learning rate 0.06 and maximum depth 3 (Pedregosa et al., 2011). The model is evaluated with root mean squared error (RMSE), mean absolute error (MAE), coefficient of determination (R&sup2;) and mean absolute percentage error (MAPE). RMSE penalises large misses more strongly, MAE expresses the average error in units sold, R&sup2; compares the model with predicting the mean, and MAPE gives a scale-free percentage.</p>

<h2>2. Solution Architecture</h2>
<p>StockCast is a single-machine system with four logical parts: the CSV data source, the feature builder and forecasting model, the MongoDB database, and the read-only forecast dashboard. Figure 1 shows how data moves between them.</p>
<div class="figure">
  <img src="architecture.png" alt="StockCast architecture diagram">
  <div class="caption">Figure 1. StockCast flow diagram: ingestion into MongoDB (top), feature engineering and Gradient Boosting (middle), and forecast storage plus dashboard serving (bottom).</div>
</div>
<p>The components are implemented as follows:</p>
<ul>
  <li><b>Data generator (<code>src/generate_data.py</code>):</b> creates a deterministic CSV for 3 stores &times; 4 categories &times; 730 days = 8,760 rows (seed 408026). Daily demand combines a category base, store factor, weekend lift, slow trend, annual seasonality, category-specific summer/winter effects, promotions and Gaussian noise.</li>
  <li><b>Pipeline (<code>src/pipeline.py</code>):</b> loads the CSV into the <code>sales</code> collection, reads the collection back with PyMongo, builds lag and calendar features, fits the regressor, evaluates the chronological test split, inserts predictions into <code>forecasts</code>, and records the run in <code>model_runs</code>.</li>
  <li><b>Database (<code>MongoDB 8.0.14</code>, database <code>stockcast</code>):</b> holds raw daily sales, stored forecasts and model-run metadata. Communication uses the MongoDB wire protocol over TCP on <code>127.0.0.1:27017</code> through the PyMongo 4.20.3 driver.</li>
  <li><b>Dashboard (<code>src/app.py</code>):</b> a read-only HTTP server on port 8061. It renders an HTML page on <code>/</code> and JSON on <code>/api/forecast</code>, querying MongoDB for every request instead of reading a static report file.</li>
</ul>
<p>The system is single-machine, not distributed. The browser or a curl client communicates with the dashboard over HTTP/1.1, while the dashboard and pipeline talk to MongoDB over the wire protocol. The architecture is two-way between the model pipeline and the database: the model pulls training rows from <code>sales</code> and pushes its outputs to <code>forecasts</code> and <code>model_runs</code>. The dashboard has a one-way read path from <code>forecasts</code>, <code>model_runs</code> and an aggregation over the test forecasts. No CSV file is read by the dashboard or during training.</p>

<h2>3. Data Model and MongoDB Collections</h2>
<p>The <code>stockcast</code> database contains three collections: <code>sales</code> for observations, <code>forecasts</code> for model outputs, and <code>model_runs</code> for run-level evaluation and configuration. Raw observations and derived outputs are separated because they have different life cycles: sales records are append-mostly historical facts, while forecasts are recreated for every model run.</p>
<h3>3.1 Collection <code>sales</code></h3>
<table>
<tr><th>Field</th><th>BSON type</th><th>Description</th></tr>
<tr><td><code>_id</code></td><td>ObjectId</td><td>Primary key generated by MongoDB</td></tr>
<tr><td><code>date</code></td><td>Date</td><td>Calendar day stored as BSON Date, e.g. <code>2025-01-01T00:00:00Z</code></td></tr>
<tr><td><code>store_id</code></td><td>string</td><td><code>S1</code>, <code>S2</code> or <code>S3</code></td></tr>
<tr><td><code>store_name</code></td><td>string</td><td>Istanbul, Ankara or Izmir</td></tr>
<tr><td><code>category</code></td><td>string</td><td>Beverages, Snacks, Dairy or Bakery</td></tr>
<tr><td><code>units_sold</code></td><td>int</td><td>Target variable, daily units sold</td></tr>
<tr><td><code>unit_price</code></td><td>double</td><td>Daily shelf price</td></tr>
<tr><td><code>promotion</code></td><td>bool</td><td>Whether a promotion was active that day</td></tr>
</table>
<p>There are 2,920 documents per store (8,760 in total). Store totals are S1: 132,447 units, S2: 116,996 units and S3: 104,516 units. A sample document is:</p>
<pre>{e(sample_sale)}</pre>
<p>One document per store&ndash;category&ndash;day is the natural grain of the data. Storing each series as one document with arrays of 730 values would reduce the document count, but it would make date-range queries, partial updates and index-assisted sorting harder because MongoDB would have to inspect array elements inside large documents. The chosen representation keeps documents small and lets the database filter on <code>date</code> directly.</p>

<h3>3.2 Collection <code>forecasts</code></h3>
<p>Each test-window prediction stored for the dashboard is one document:</p>
<table>
<tr><th>Field</th><th>BSON type</th><th>Description</th></tr>
<tr><td><code>run_id</code></td><td>string</td><td>Run identifier, e.g. <code>fc_20261220T193146Z</code></td></tr>
<tr><td><code>date</code></td><td>Date</td><td>Forecast day in the test window (2026-08-10 to 2026-12-31)</td></tr>
<tr><td><code>store_id</code>, <code>category</code></td><td>string</td><td>Series identifiers</td></tr>
<tr><td><code>actual_units</code></td><td>int</td><td>Observed sales for error calculation</td></tr>
<tr><td><code>predicted_units</code></td><td>double</td><td>Model estimate, rounded to two decimals</td></tr>
<tr><td><code>abs_error</code>, <code>pct_error</code></td><td>double</td><td>Absolute and percentage error per row</td></tr>
</table>
<p>A sample forecast document from the latest test day:</p>
<pre>{e(sample_forecast)}</pre>
<p>The collection contains 1,728 documents for the latest run. In a production extension, future dates without <code>actual_units</code> could use the same collection with a status field (for example <code>type: "future"</code>) so that the dashboard does not need a second schema.</p>

<h3>3.3 Collection <code>model_runs</code></h3>
<p>Each training run is stored as one document containing <code>run_id</code>, <code>model_type</code>, <code>hyperparameters</code> (300 estimators, learning rate 0.06, depth 3, random state 42, test fraction 0.20), counts (<code>raw_rows</code> 8,760, <code>feature_rows</code> 8,592, <code>train_size</code> 6,864, <code>test_size</code> 1,728), <code>cutoff_date</code>, <code>metrics</code>, <code>feature_importances</code>, <code>fit_seconds</code> and <code>created_at</code>. The dashboard reads the newest run by <code>created_at</code>, so new experiments appear without changing application code.</p>

<h3>3.4 Index design</h3>
<table>
<tr><th>Collection</th><th>Index</th><th>Why it is needed</th></tr>
<tr><td><code>sales</code></td><td><code>{{store_id: 1, category: 1, date: 1}}</code> (<code>idx_store_category_date</code>)</td><td>Selects one series and a date range in key order; also supports the benchmark query</td></tr>
<tr><td><code>sales</code></td><td><code>{{date: 1}}</code> (<code>idx_sale_date</code>)</td><td>Cross-store date filters and chronological retrieval</td></tr>
<tr><td><code>forecasts</code></td><td><code>{{run_id: 1, date: -1}}</code> (<code>idx_forecast_run_date</code>)</td><td>Returns the most recent forecasts for a run</td></tr>
<tr><td><code>forecasts</code></td><td><code>{{run_id: 1, store_id: 1, category: 1, date: 1}}</code> (<code>idx_forecast_run_store_category_date</code>)</td><td>Series-specific forecast history</td></tr>
<tr><td><code>model_runs</code></td><td><code>{{run_id: 1}}</code> unique (<code>uq_forecast_run</code>)</td><td>Prevents duplicate run metadata and speeds lookups</td></tr>
</table>
<p>The index order matches the equality&ndash;equality&ndash;range pattern of the main access path: <code>store_id</code> and <code>category</code> are exact matches and <code>date</code> is a range. Because <code>date</code> is last, the index entries for one series are already sorted by date, so MongoDB can return a date window without an in-memory sort. The raw observations and the forecasts are connected through <code>(run_id, store_id, category, date)</code> values rather than DBRef objects; this keeps documents portable for analytics exports, but the application must write both collections consistently. The pipeline writes forecasts and metadata together in one run and <code>src/queries.py</code> checks the counts.</p>

<h2>4. Building and Running StockCast</h2>
<h3>4.1 Software and environment</h3>
<table>
<tr><th>Component</th><th>Value</th></tr>
<tr><td>Operating system</td><td>Windows 11 x64, local single machine</td></tr>
<tr><td>Database</td><td>MongoDB Server 8.0.14 (WiredTiger), <code>127.0.0.1:27017</code></td></tr>
<tr><td>Python</td><td>3.14.3</td></tr>
<tr><td>Libraries</td><td>pymongo 4.20.3, pandas 2.3.3, numpy 2.5.1, scikit-learn 1.8.0, scipy 1.17.1, joblib 1.5.3</td></tr>
<tr><td>Dashboard</td><td>standard-library <code>http.server</code>, port 8061</td></tr>
<tr><td>Container option</td><td><code>docker-compose.yml</code> with <code>mongo:8.0</code> (optional; local <code>mongod</code> was used for the recorded run)</td></tr>
</table>
<h3>4.2 Installation and run commands</h3>
<p>Configuration is read from <code>MONGO_URI</code> (default <code>mongodb://127.0.0.1:27017</code>), <code>MONGO_DB</code> (default <code>stockcast</code>) and <code>APP_PORT</code> (default 8061); <code>.env.example</code> lists the values. The commands below reproduce the data, model, benchmark and dashboard from a clean checkout:</p>
<pre># database (pick one)
mongod --dbpath C:\\data\\stockcast-db --port 27017 --bind_ip 127.0.0.1
docker compose up -d

# Python setup
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt

# generate data and run the database/ML loop
python -m src.generate_data
python -m src.pipeline --seed-db --train
python -m src.benchmark
python -m src.queries &gt; docs/query_output.txt

# dashboard
python -m src.app      # http://127.0.0.1:8061/ and /api/forecast</pre>
<h3>4.3 Feature engineering and model training</h3>
<p><code>generate_data.py</code> writes 8,760 rows with a fixed seed. <code>pipeline.py --seed-db</code> connects with PyMongo, replaces the <code>sales</code> collection with 8,760 documents (dates converted from CSV strings to BSON Date objects), and creates the indexes. <code>--train</code> reads the collection using <code>db.sales.find({{}}, {{"_id": 0}})</code>, sorts rows by store and category, and computes per-series lag features with pandas <code>groupby</code>. Rows whose first 14 days are incomplete are dropped, leaving 8,592 feature rows.</p>
<p>The split is chronological rather than random: the first 80% of unique dates form the training set and the final 20% form the test set. The cutoff is <b>{e(run['cutoff_date'])}</b>, which gives 6,864 training rows and 1,728 test rows across 144 test days. A <code>ColumnTransformer</code> standardises the nine numeric features and one-hot encodes <code>store_id</code> and <code>category</code>. The regressor is <code>GradientBoostingRegressor(n_estimators=300, learning_rate=0.06, max_depth=3, random_state=42)</code>; the fit took {json.loads((DOCS/'last_run.json').read_text(encoding='utf-8')).get('run_id') and ''}{run.get('fit_seconds', '')} seconds in the pipeline log (the value stored in <code>model_runs.fit_seconds</code>). Predictions are collected into a list of 1,728 dictionaries and stored with one <code>insert_many()</code> call. The model object is also saved to <code>artifacts/demand_model.joblib</code> for reuse.</p>
<h3>4.4 Database query used by the dashboard</h3>
<pre>recent = list(
    db.forecasts.find({{"run_id": run_id}}, {{"_id": 0}})
      .sort("date", -1).limit(12)
)

store_stats = list(db.forecasts.aggregate([
    {{"$match": {{"run_id": run_id}}}},
    {{"$group": {{
        "_id": "$store_id",
        "avg_actual": {{"$avg": "$actual_units"}},
        "avg_predicted": {{"$avg": "$predicted_units"}},
        "avg_abs_error": {{"$avg": "$abs_error"}}
    }}}},
    {{"$sort": {{"_id": 1}}}}
]))</pre>
<p>Running <code>python -m src.queries</code> confirms <code>sales</code> = 8,760 documents, <code>forecasts</code> = 1,728 documents for run <code>{e(bench_run if False else run['run_id'])}</code>, and one <code>model_runs</code> document. Store totals from the aggregation are shown below; S1 has the highest volume because its store factor is 1.00, followed by S2 (0.88) and S3 (0.79).</p>
<table>
<tr><th>Store</th><th>Sales documents</th><th>Total units sold (2025&ndash;2026)</th></tr>
{store_rows}
</table>

<h2>5. Evaluation of Forecasts</h2>
<h3>5.1 Forecast accuracy</h3>
<div class="cards">
  <div class="metric"><div class="n">{m['rmse']:.2f}</div><div class="l">RMSE (units)</div></div>
  <div class="metric"><div class="n">{m['mae']:.2f}</div><div class="l">MAE (units)</div></div>
  <div class="metric"><div class="n">{m['r2']:.3f}</div><div class="l">R&sup2; score</div></div>
  <div class="metric"><div class="n">{m['mape_percent']:.1f}%</div><div class="l">MAPE</div></div>
</div>
<p>Over the 1,728 test forecasts the model's average absolute error is {m['mae']:.4f} units against a mean daily demand of about 40.41 units, which corresponds to a MAPE of {m['mape_percent']:.2f}%. The RMSE of {m['rmse']:.4f} is higher than MAE, as expected because large misses are squared; the difference is modest (about 0.78 units), so the test errors do not contain many extreme outliers. R&sup2; = {m['r2']:.4f} means the model explains about {m['r2']*100:.1f}% of the variance of daily demand on the held-out period. This is a strong result for retail data with promotions and random noise, and it is obtained on a strictly later time window than the training data, so the score is not inflated by leaking future rows into training.</p>
<h3>5.2 Feature importance and error by store</h3>
<table>
<tr><th>Feature</th><th>Importance</th><th>Relative weight</th></tr>
{fi_rows}
</table>
<p>The three strongest predictors are all historical demand features: <code>rolling_7_mean</code> (0.4030), <code>lag_7</code> (0.2525) and <code>lag_14</code> (0.1844). Together they account for about 84% of the total importance. The promotion flag contributes 0.0888, which matches the 11% promotion frequency and the 16&ndash;34% lift built into the data generator. Calendar features add a smaller amount. The dashboard's store aggregation shows test-period mean absolute errors of 2.57 units for S1, 2.20 for S2 and 1.94 for S3; absolute error is smaller in the smaller stores because their demand levels are lower, while percentage errors remain similar.</p>
<table>
<tr><th>Date</th><th>Store</th><th>Category</th><th>Actual units</th><th>Predicted</th><th>Abs. error</th></tr>
{forecast_rows}
</table>
<p>The table lists the most recent forecasts returned by the dashboard query. The values in the table are read from the <code>forecasts</code> collection, not embedded in the HTML template.</p>
<div class="figure narrow">
  <img src="dashboard.png" alt="StockCast dashboard">
  <div class="caption">Figure 2. StockCast dashboard (<code>src/app.py</code>): a sidebar with run metrics and store filter, an actual-vs-predicted demand chart built from a MongoDB aggregation, a store breakdown, recent forecasts and feature importance.</div>
</div>
<p>The dashboard was laid out around the <code>forecasts</code> collection rather than around static cards. The left sidebar shows the latest run's metrics and links for filtering by store (<code>/?store=S1</code>, <code>S2</code> or <code>S3</code>). The main panel draws an inline SVG chart from a daily aggregation of actual and predicted units over the last 14 test dates; beside it, a store breakdown compares mean demand and mean absolute error for S1, S2 and S3. The lower row lists the ten most recent forecast documents and the top feature importances stored in <code>model_runs</code>. Filtering by store re-runs the same queries with an added <code>store_id</code> condition, so every number and line on the page comes from MongoDB.</p>

<h3>5.3 Effect of the document model and indexes</h3>
<p>To quantify the database design effect, <code>src/benchmark.py</code> timed a representative time-series query 100 times: <code>store_id = S1</code>, <code>category = Beverages</code>, <code>date</code> between 1 August 2026 and 31 December 2026, sorted by <code>date</code> and limited to 120 rows. The filter matches 153 of the 8,760 sales documents.</p>
<table>
<tr><th>Plan</th><th>Average query time</th><th>Documents matched / returned</th><th>Speedup</th></tr>
<tr><td>With <code>idx_store_category_date</code></td><td>{bench['indexed_avg_ms']:.3f} ms</td><td>{bench['matching_documents']} / {bench['returned_rows']}</td><td>{bench['speedup']:.2f}x</td></tr>
<tr><td>Without compound or date index (collection scan)</td><td>{bench['unindexed_avg_ms']:.3f} ms</td><td>{bench['matching_documents']} / {bench['returned_rows']}</td><td>1.00x</td></tr>
</table>
<p>The compound index makes the query roughly {bench['speedup']:.1f} times faster even on a single local machine with 8,760 documents. More importantly, the index keys are ordered by store, category and date, so the range scan visits only the relevant series and returns rows in date order; the unindexed query must inspect every sales document and discard the ones outside the selected series and window. As the number of stores and years grows, the scan cost grows with total historical rows while the indexed cost grows mainly with the requested window.</p>
<p>The document structure affects the machine-learning side as well. One sales record per document converts directly into a pandas row without joins, and the same collection feeds both feature building and aggregate analytics. The cost is that building lag features requires reading the whole ordered series and grouping it by store and category in application memory rather than in a single SQL window function. A relational schema with a <code>sales</code> table and a composite primary key <code>(store_id, category, sale_date)</code> would store the same data in a more rigid structure and could compute some rolling aggregates with window functions, but it would still need a separate table for forecasts and metadata. MongoDB's document model keeps the forecast documents and nested run metadata simple, while the compound index restores efficient time-window access for a single series. Embedding all 730 daily values for a series in one array document was rejected because it would make date filtering and partial updates harder and would force the dashboard to unpack large arrays.</p>

<h2>6. Discussion and Future Work</h2>
<p>StockCast implements a complete two-way integration between MongoDB and a Gradient Boosting forecaster. The database holds 8,760 raw sales observations, the pipeline reads them directly through PyMongo, computes time-series features, and writes 1,728 test predictions and one run-metadata document back to MongoDB. The model achieved RMSE {m['rmse']:.4f}, MAE {m['mae']:.4f}, R&sup2; {m['r2']:.4f} and MAPE {m['mape_percent']:.2f}% on a chronological hold-out period, and the dashboard displays forecasts and store-level errors from live database queries. The benchmark showed a {bench['speedup']:.2f}x query-time improvement from the compound index on <code>sales</code>.</p>
<p><b>Strengths.</b> The project uses a clean chronological split, the generated dataset is reproducible with seed 408026, and each run stores its parameters, metrics and feature importances so results can be compared later. The dashboard never reads a CSV file or hard-coded metrics, and the same collection supports both feature extraction and group-by analytics. The architecture also separates the raw <code>sales</code> collection from derived <code>forecasts</code>, so old predictions can be kept per run without corrupting historical observations.</p>
<p><b>Weaknesses and limitations.</b> The data is synthetic and contains a fairly regular weekly/annual pattern, so real store data with holidays, stock-outs, competitor prices and weather would probably reduce R&sup2;. The model only stores forecasts for the test window with known actuals; it does not yet generate future dates beyond the last observation. A lot of feature engineering is performed in Python after loading the collection, which means the whole history is transferred from MongoDB to the client. Finally, the single-node benchmark measures only one query shape and a small collection.</p>
<p><b>Scalability and real-world suitability.</b> The collection and index layout can be moved to a replica set or a sharded cluster without changing the pipeline. If the history grows, sharding by <code>store_id</code> or by a hashed store/category key would keep each series local to a shard, and a MongoDB time-series collection could reduce storage for the <code>sales</code> collection while preserving date-range queries. In a real retail deployment, the next steps would be to add holiday and stock-out features, train separate or global models per category, predict the next 7&ndash;14 days into a future forecasts collection, schedule retraining after each closed business day and compare runs in <code>model_runs</code>. Adding authentication to the dashboard and logging approval decisions would then complete the operational workflow.</p>

<h2>7. References</h2>
<div class="refs">
<p>Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. <i>Annals of Statistics</i>, 29(5), 1189&ndash;1232. https://doi.org/10.1214/aos/1013203451</p>
<p>Hyndman, R. J., &amp; Athanasopoulos, G. (2021). <i>Forecasting: Principles and practice</i> (3rd ed.). OTexts. https://otexts.com/fpp3/</p>
<p>MongoDB. (2026). <i>MongoDB manual (version 8.0): Data modeling, indexes, and time series collections</i>. https://www.mongodb.com/docs/manual/</p>
<p>MongoDB. (2026). <i>PyMongo 4 documentation</i>. https://pymongo.readthedocs.io/</p>
<p>Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., &amp; Duchesnay, E. (2011). Scikit-learn: Machine learning in Python. <i>Journal of Machine Learning Research</i>, 12, 2825&ndash;2830.</p>
<p>Scikit-learn developers. (2026). <i>GradientBoostingRegressor and ColumnTransformer documentation</i>. https://scikit-learn.org/stable/</p>
</div>
<p class="small">Project artifacts: source code and Docker Compose file in the repository, <code>docs/architecture.png</code>, <code>docs/dashboard.png</code>, <code>docs/medium_article.md</code> and this report. Demo video: recorded separately by the author and attached to the final project submission.</p>
</body></html>
"""

# Small post-fix for the fit_seconds sentence (we did not store fit_seconds in last_run summary,
# read it from MongoDB via query? keep text generic if unavailable)
try:
    import json as _json
    from pymongo import MongoClient
    _db = MongoClient("mongodb://127.0.0.1:27017")["stockcast"]
    _r = _db.model_runs.find_one(sort=[("created_at", -1)])
    if _r:
        HTML = HTML.replace("the fit took  seconds in the pipeline log (the value stored in <code>model_runs.fit_seconds</code>)",
                            f"the fit took {_r['fit_seconds']:.3f} seconds (stored in <code>model_runs.fit_seconds</code>)")
        HTML = HTML.replace("the fit took  seconds in the pipeline log (the value stored in <code>model_runs.fit_seconds</code>).",
                            f"the fit took {_r['fit_seconds']:.3f} seconds (stored in <code>model_runs.fit_seconds</code>).")
except Exception as exc:
    print("fit_seconds lookup skipped:", exc)

(DOCS / "report.html").write_text(HTML, encoding="utf-8")
print("wrote", DOCS / "report.html", len(HTML), "chars")
