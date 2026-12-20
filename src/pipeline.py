# -*- coding: utf-8 -*-
"""StockCast: CSV -> MongoDB -> feature engineering -> Gradient Boosting -> MongoDB."""
import argparse
import json
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.database import database
from src.settings import DOCS_DIR, MODEL_DIR, RAW_CSV

NUM_COLS = [
    "day_of_week", "month", "day_of_year", "is_weekend", "promotion",
    "unit_price", "lag_7", "lag_14", "rolling_7_mean",
]
CAT_COLS = ["store_id", "category"]


def seed_database(csv_path=RAW_CSV):
    frame = pd.read_csv(csv_path)
    frame["date"] = pd.to_datetime(frame["date"])
    docs = []
    for row in frame.itertuples(index=False):
        docs.append({
            "date": row.date.to_pydatetime(),
            "store_id": row.store_id,
            "store_name": row.store_name,
            "category": row.category,
            "units_sold": int(row.units_sold),
            "unit_price": float(row.unit_price),
            "promotion": bool(row.promotion),
        })
    db = database()
    db.sales.delete_many({})
    db.sales.insert_many(docs)
    db.sales.create_index(
        [("store_id", 1), ("category", 1), ("date", 1)], name="idx_store_category_date"
    )
    db.sales.create_index([("date", 1)], name="idx_sale_date")
    return len(docs)


def read_sales():
    db = database()
    frame = pd.DataFrame(list(db.sales.find({}, {"_id": 0})))
    if frame.empty:
        raise RuntimeError("sales collection is empty; run --seed-db first")
    frame["date"] = pd.to_datetime(frame["date"])
    frame["promotion"] = frame["promotion"].astype(int)
    return frame


def add_time_features(frame):
    frame = frame.sort_values(["store_id", "category", "date"]).copy()
    grouped = frame.groupby(["store_id", "category"], group_keys=False)
    frame["lag_7"] = grouped["units_sold"].shift(7)
    frame["lag_14"] = grouped["units_sold"].shift(14)
    frame["rolling_7_mean"] = grouped["units_sold"].transform(lambda s: s.shift(1).rolling(7).mean())
    frame["day_of_week"] = frame["date"].dt.day_of_week
    frame["month"] = frame["date"].dt.month
    frame["day_of_year"] = frame["date"].dt.day_of_year
    frame["is_weekend"] = (frame["day_of_week"] >= 5).astype(int)
    frame = frame.dropna(subset=["lag_7", "lag_14", "rolling_7_mean"]).reset_index(drop=True)
    return frame


def make_model():
    transform = ColumnTransformer([
        ("num", StandardScaler(), NUM_COLS),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
    ])
    regressor = GradientBoostingRegressor(
        n_estimators=300, learning_rate=0.06, max_depth=3, random_state=42
    )
    return Pipeline([("prep", transform), ("gbr", regressor)])


def mape(y_true, y_pred):
    y_true = np.asarray(y_true, dtype=float)
    return float(np.mean(np.abs((y_true - y_pred) / np.maximum(y_true, 1.0))) * 100.0)


def train_and_forecast():
    started = time.perf_counter()
    raw = read_sales()
    engineered = add_time_features(raw)
    dates = np.sort(engineered["date"].unique())
    cutoff = pd.Timestamp(dates[int(len(dates) * 0.8)])
    train = engineered[engineered["date"] < cutoff].copy()
    test = engineered[engineered["date"] >= cutoff].copy()

    features = NUM_COLS + CAT_COLS
    model = make_model()
    fit_start = time.perf_counter()
    model.fit(train[features], train["units_sold"])
    fit_seconds = time.perf_counter() - fit_start

    test_pred = model.predict(test[features])
    test_actual = test["units_sold"].to_numpy()
    rmse = float(np.sqrt(mean_squared_error(test_actual, test_pred)))
    mae = float(mean_absolute_error(test_actual, test_pred))
    r2 = float(r2_score(test_actual, test_pred))
    mape_val = mape(test_actual, test_pred)
    metrics = {
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "r2": round(r2, 4),
        "mape_percent": round(mape_val, 2),
    }

    # Importance table from the trained pipeline
    prep = model.named_steps["prep"]
    names = prep.get_feature_names_out().tolist()
    values = model.named_steps["gbr"].feature_importances_
    importance = {
        n.replace("num__", "").replace("cat__", ""): round(float(v), 4)
        for n, v in sorted(zip(names, values), key=lambda pair: pair[1], reverse=True)
    }

    run_id = "fc_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    created_at = datetime.now(timezone.utc).isoformat()
    db = database()
    run_doc = {
        "run_id": run_id,
        "model_type": "GradientBoostingRegressor",
        "hyperparameters": {
            "n_estimators": 300, "learning_rate": 0.06, "max_depth": 3,
            "random_state": 42, "test_fraction": 0.20,
        },
        "raw_rows": int(len(raw)),
        "feature_rows": int(len(engineered)),
        "train_size": int(len(train)),
        "test_size": int(len(test)),
        "cutoff_date": cutoff.strftime("%Y-%m-%d"),
        "metrics": metrics,
        "feature_importances": importance,
        "fit_seconds": round(fit_seconds, 3),
        "total_seconds": round(time.perf_counter() - started, 3),
        "created_at": created_at,
    }
    db.model_runs.create_index("run_id", unique=True, name="uq_forecast_run")
    db.model_runs.insert_one(run_doc)

    forecasts = []
    for row, pred in zip(test.itertuples(index=False), test_pred):
        forecasts.append({
            "run_id": run_id,
            "date": row.date.to_pydatetime(),
            "store_id": row.store_id,
            "category": row.category,
            "actual_units": int(row.units_sold),
            "predicted_units": round(float(pred), 2),
            "abs_error": round(float(abs(row.units_sold - pred)), 2),
            "pct_error": round(float(abs(row.units_sold - pred) / max(row.units_sold, 1) * 100), 2),
        })
    db.forecasts.delete_many({"run_id": run_id})
    db.forecasts.insert_many([dict(f) for f in forecasts])
    db.forecasts.create_index([("run_id", 1), ("date", -1)], name="idx_forecast_run_date")
    db.forecasts.create_index(
        [("run_id", 1), ("store_id", 1), ("category", 1), ("date", 1)],
        name="idx_forecast_run_store_category_date",
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_DIR / "demand_model.joblib")

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    recent = sorted(forecasts, key=lambda f: f["date"], reverse=True)[:12]
    summary = {
        "run_id": run_id,
        "metrics": metrics,
        "cutoff_date": run_doc["cutoff_date"],
        "raw_rows": run_doc["raw_rows"],
        "feature_rows": run_doc["feature_rows"],
        "train_size": run_doc["train_size"],
        "test_size": run_doc["test_size"],
        "feature_importances": importance,
        "recent_forecasts": [
            {**f, "date": f["date"].strftime("%Y-%m-%d")} for f in recent
        ],
    }
    (DOCS_DIR / "last_run.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps({
        "run_id": run_id, "cutoff_date": run_doc["cutoff_date"],
        "raw_rows": run_doc["raw_rows"], "engineered_rows": run_doc["feature_rows"],
        "train_size": run_doc["train_size"], "test_size": run_doc["test_size"],
        "metrics": metrics, "fit_seconds": run_doc["fit_seconds"],
    }, indent=2))
    print("\nFeature importances (top 8):")
    for k, v in list(importance.items())[:8]:
        print(f"  {k}: {v:.4f}")


def main():
    parser = argparse.ArgumentParser(description="StockCast pipeline")
    parser.add_argument("--seed-db", action="store_true")
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    if args.seed_db:
        print("seeded sales collection with", seed_database(), "documents")
    if args.train:
        train_and_forecast()


if __name__ == "__main__":
    main()
