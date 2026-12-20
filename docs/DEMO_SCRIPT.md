# Demo video script — StockCast (Taylan Emre Timur, 230408026)

Target length: about 3–4 minutes. Start MongoDB on `127.0.0.1:27017`
(`mongod --dbpath C:\data\stockcast-db` or `docker compose up -d`).

1. **Show the architecture** (20 s)
   - Open `docs/architecture.png`.
   - Explain the loop: `sales.csv` → MongoDB `sales` (8,760 documents) → feature builder (lag 7,
     lag 14, rolling mean, calendar, promotion) → Gradient Boosting → `forecasts` (1,728 documents)
     and `model_runs` → dashboard on port 8061.

2. **Run the data and database/ML pipeline** (35 s)
   ```powershell
   python -m src.generate_data
   python -m src.pipeline --seed-db --train
   ```
   - Mention 3 stores × 4 categories × 730 days, chronological cutoff 2026-08-10, 6,864 train /
     1,728 test rows, and metrics RMSE 3.0118, MAE 2.2365, R² 0.9022, MAPE 5.50%.

3. **Inspect the database state** (30 s)
   ```powershell
   python -m src.queries
   ```
   - Show collections `sales`, `forecasts`, `model_runs`, counts 8,760 / 1,728 / 1, data stored as
     BSON dates, indexes and a sample forecast for 2026-12-31 (S1 Bakery: actual 35, predicted
     35.73, error 0.73).

4. **Show the index benchmark** (25 s)
   ```powershell
   python -m src.benchmark
   ```
   - The series range query took 2.153 ms with `idx_store_category_date` and 8.607 ms after
     dropping the compound/date indexes (4.0× faster).

5. **Open the dashboard** (45 s)
   ```powershell
   python -m src.app
   ```
   - Open `http://127.0.0.1:8061/`: left sidebar with RMSE / MAE / R² / MAPE and store filter,
     actual-vs-predicted line chart, store breakdown, recent forecasts table and top model drivers.
   - Click `S1` or `S2` in the sidebar to show the filter re-querying MongoDB.
   - Optional: open `http://127.0.0.1:8061/api/forecast` to show the JSON from MongoDB.
   - Mention the three largest features: rolling_7_mean 0.403, lag_7 0.253, lag_14 0.184.

6. **Close** (15 s)
   - Stop with `Ctrl+C`.
   - Mention `docs/report.pdf`, the GitHub repository and the Medium draft.
