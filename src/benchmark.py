# -*- coding: utf-8 -*-
"""Measure a store/category/date range query on sales with and without its compound index."""
import json
import time

from datetime import datetime

from src.database import database
from src.settings import DOCS_DIR

INDEX = "idx_store_category_date"


def run_query(coll, start, end, repeats=100):
    t0 = time.perf_counter()
    rows = []
    for _ in range(repeats):
        rows = list(
            coll.find(
                {"store_id": "S1", "category": "Beverages", "date": {"$gte": start, "$lte": end}},
                {"_id": 0, "date": 1, "units_sold": 1},
            ).sort("date", 1).limit(120)
        )
    return round((time.perf_counter() - t0) * 1000 / repeats, 3), len(rows)


def main():
    db = database()
    coll = db.sales
    start = datetime(2026, 8, 1)
    end = datetime(2026, 12, 31)
    total = coll.count_documents({})
    matched = coll.count_documents({"store_id": "S1", "category": "Beverages", "date": {"$gte": start, "$lte": end}})

    coll.create_index([("store_id", 1), ("category", 1), ("date", 1)], name=INDEX)
    indexed_ms, returned = run_query(coll, start, end)
    try:
        coll.drop_index(INDEX)
    except Exception:
        pass
    # date-only index still exists, so drop it as well to measure a real collection scan
    try:
        coll.drop_index("idx_sale_date")
    except Exception:
        pass
    unindexed_ms, returned2 = run_query(coll, start, end)
    coll.create_index([("store_id", 1), ("category", 1), ("date", 1)], name=INDEX)
    coll.create_index([("date", 1)], name="idx_sale_date")

    result = {
        "query": {"store_id": "S1", "category": "Beverages", "date_from": "2026-08-01", "date_to": "2026-12-31"},
        "total_sales_documents": total,
        "matching_documents": matched,
        "repeats": 100,
        "returned_rows": returned,
        "indexed_avg_ms": indexed_ms,
        "unindexed_avg_ms": unindexed_ms,
        "speedup": round(unindexed_ms / indexed_ms, 2) if indexed_ms else None,
    }
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
