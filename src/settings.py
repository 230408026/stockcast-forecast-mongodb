# -*- coding: utf-8 -*-
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_CSV = DATA_DIR / "raw" / "sales.csv"
DOCS_DIR = ROOT / "docs"
MODEL_DIR = ROOT / "artifacts"

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "stockcast")
APP_PORT = int(os.environ.get("APP_PORT", "8061"))
