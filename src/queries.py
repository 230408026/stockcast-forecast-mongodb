# -*- coding: utf-8 -*-
"""Print a compact verification of StockCast collections, indexes and sample output."""
import json

from src.database import database


def main():
    db = database()
    run = db.model_runs.find_one(sort=[("created_at", -1)], projection={"_id": 0})
    run_id = run["run_id"]
    per_store = list(db.sales.aggregate([
        {"$group": {"_id": "$store_id", "rows": {"$sum": 1}, "total_units": {"$sum": "$units_sold"}}},
        {"$sort": {"_id": 1}},
    ]))
    summary = {
        "database": db.name,
        "collections": sorted(db.list_collection_names()),
        "counts": {
            "sales": db.sales.count_documents({}),
            "forecasts": db.forecasts.count_documents({"run_id": run_id}),
            "model_runs": db.model_runs.count_documents({}),
        },
        "indexes": {name: list(db[name].index_information().keys()) for name in ("sales", "forecasts", "model_runs")},
        "sales_per_store": per_store,
        "sample_sale": db.sales.find_one({}, {"_id": 0}),
        "sample_forecast": db.forecasts.find_one({"run_id": run_id}, {"_id": 0}, sort=[("date", -1)]),
        "run_metrics": run["metrics"],
        "cutoff_date": run["cutoff_date"],
    }
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
