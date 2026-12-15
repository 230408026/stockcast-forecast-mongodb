# -*- coding: utf-8 -*-
"""Generate the daily retail sales dataset for StockCast (3 stores x 4 categories x 730 days)."""
import numpy as np
import pandas as pd

from src.settings import RAW_CSV

STORES = [("S1", "Istanbul"), ("S2", "Ankara"), ("S3", "Izmir")]
CATEGORIES = ["Beverages", "Snacks", "Dairy", "Bakery"]
BASE_DEMAND = {"Beverages": 46.0, "Snacks": 35.0, "Dairy": 39.0, "Bakery": 31.0}
BASE_PRICE = {"Beverages": 2.80, "Snacks": 3.40, "Dairy": 4.10, "Bakery": 2.35}
STORE_FACTOR = {"S1": 1.00, "S2": 0.88, "S3": 0.79}


def build_frame():
    rng = np.random.default_rng(408026)
    dates = pd.date_range("2025-01-01", "2026-12-31", freq="D")
    rows = []
    for store_id, store_name in STORES:
        for category in CATEGORIES:
            base = BASE_DEMAND[category]
            price_base = BASE_PRICE[category]
            for day in dates:
                day_index = (day - dates[0]).days
                weekday_factor = 1.20 if day.dayofweek >= 5 else 1.0
                trend_factor = 1.0 + 0.00022 * day_index
                annual_factor = 1.0 + 0.10 * np.sin(2 * np.pi * (day.dayofyear - 55) / 365.0)
                seasonal = 1.0
                if category == "Beverages" and day.month in (6, 7, 8):
                    seasonal = 1.25
                if category == "Bakery" and day.month in (12, 1):
                    seasonal = 1.12
                promo = bool(rng.random() < 0.11)
                promo_factor = rng.uniform(1.16, 1.34) if promo else 1.0
                noise = float(rng.normal(1.0, 0.055))
                units = (
                    base * STORE_FACTOR[store_id] * weekday_factor * trend_factor
                    * annual_factor * seasonal * promo_factor * noise
                )
                rows.append({
                    "date": day.strftime("%Y-%m-%d"),
                    "store_id": store_id,
                    "store_name": store_name,
                    "category": category,
                    "units_sold": int(max(2, round(units))),
                    "unit_price": round(price_base * float(rng.uniform(0.97, 1.04)), 2),
                    "promotion": int(promo),
                })
    return pd.DataFrame(rows)


def main():
    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    df = build_frame()
    df.to_csv(RAW_CSV, index=False)
    print(f"wrote {RAW_CSV} rows={len(df)} dates={df['date'].min()}..{df['date'].max()}")
    print(f"stores={df['store_id'].nunique()} categories={df['category'].nunique()} mean_units={df['units_sold'].mean():.2f}")


if __name__ == "__main__":
    main()
