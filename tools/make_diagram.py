# -*- coding: utf-8 -*-
"""Draw the StockCast flow diagram as three horizontal stages (docs/architecture.png)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "architecture.png"
FD = Path(r"C:\Windows\Fonts")
W, H = 1640, 930
CREAM = (251, 248, 241)
PLUM = (74, 37, 69)
TEAL = (31, 122, 140)
AMBER = (184, 112, 34)
INK = (43, 39, 43)
GRAY = (109, 100, 108)
LINE = (212, 202, 211)
WHITE = (255, 255, 255)


def f(name, size):
    return ImageFont.truetype(str(FD / name), size)


F_T = f("georgiab.ttf", 35)
F_S = f("segoeui.ttf", 17)
F_B = f("segoeuib.ttf", 19)
F_X = f("segoeui.ttf", 15.5)
F_SM = f("segoeui.ttf", 13.8)
F_N = f("georgiab.ttf", 22)
F_TAG = f("segoeuib.ttf", 13)

img = Image.new("RGB", (W, H), CREAM)
d = ImageDraw.Draw(img)


def text_c(cx, y, s, font, fill=INK):
    w = d.textlength(s, font=font)
    d.text((cx - w / 2, y), s, font=font, fill=fill)


def node(x, y, w, h, title, lines, border=TEAL, fill=WHITE, title_color=None):
    d.rounded_rectangle([x, y, x + w, y + h], radius=12, fill=fill, outline=border, width=2)
    d.rectangle([x + 1, y + 6, x + 7, y + 32], fill=border)
    tc = title_color or INK
    tw = d.textlength(title, font=F_B)
    d.text((x + (w - tw) / 2, y + 10), title, font=F_B, fill=tc)
    yy = y + 42
    for ln in lines:
        text_c(x + w / 2, yy, ln, F_SM, GRAY)
        yy += 22


def arrow(x1, y1, x2, y2, color=TEAL, width=4, head=11):
    import math
    d.line([(x1, y1), (x2, y2)], fill=color, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - head * math.cos(ang - 0.5), y2 - head * math.sin(ang - 0.5))
    p2 = (x2 - head * math.cos(ang + 0.5), y2 - head * math.sin(ang + 0.5))
    d.polygon([(x2, y2), p1, p2], fill=color)


def pill(x, y, w, h, num, label, color):
    d.rounded_rectangle([x, y, x + w, y + h], radius=11, fill=color)
    d.ellipse([x + 8, y + 7, x + 31, y + 30], fill=(255, 255, 255))
    text_c(x + 19.5, y + 8, num, F_N, color)
    d.text((x + 40, y + 10), label, font=F_TAG, fill=(255, 255, 255))


# Header
d.rectangle([0, 0, W, 96], fill=(255, 253, 248))
d.line([(48, 96), (W - 48, 96)], fill=PLUM, width=2)
d.text((48, 24), "StockCast — Data and Model Flow", font=F_T, fill=PLUM)
d.text((50, 68), "CMP307 Database Management Systems  |  Taylan Emre Timur (230408026)  |  MongoDB 8.0 + scikit-learn", font=F_S, fill=GRAY)

# Stage backgrounds
d.rounded_rectangle([44, 126, W - 44, 300], radius=14, fill=(255, 253, 248), outline=(231, 222, 208), width=1)
d.rounded_rectangle([44, 326, W - 44, 604], radius=14, fill=(245, 250, 249), outline=(210, 229, 226), width=1)
d.rounded_rectangle([44, 630, W - 44, 838], radius=14, fill=(253, 247, 240), outline=(237, 219, 199), width=1)

# Stage labels
pill(64, 155, 176, 40, "1", "INGEST", (122, 101, 128))
pill(64, 356, 176, 40, "2", "MODEL", TEAL)
pill(64, 658, 176, 40, "3", "SERVE", AMBER)

# Stage 1 nodes
node(270, 166, 390, 104, "Sales CSV file", ["data/raw/sales.csv", "8,760 rows = 3 stores x 4 categories x 730 days", "seed 408026, dates 2025-01-01 to 2026-12-31"], border=(122, 101, 128))
node(710, 166, 400, 104, "seed_database()", ["pandas read_csv -> BSON Date conversion", "delete_many({}) + insert_many(8,760 docs)", "creates store/category/date indexes"], border=(122, 101, 128))
node(1160, 166, 410, 104, "MongoDB collection: sales", ["database stockcast  /  8,760 documents", "index: (store_id, category, date)", "also date-only index for range queries"], border=PLUM)
arrow(660, 218, 706, 218, (122, 101, 128))
arrow(1110, 218, 1156, 218, (122, 101, 128))

# Stage 2 nodes
node(270, 382, 300, 172, "PyMongo read", ["read_sales()", "db.sales.find({}, {_id: 0})", "group rows by store_id +", "category, sort by date", "no CSV is read here"], border=TEAL)
node(610, 382, 330, 172, "Time-series features", ["lag_7  and  lag_14", "rolling_7_mean (shifted by 1)", "day_of_week, month, day_of_year", "is_weekend, promotion, unit_price", "8,592 rows after 14-day warm-up"], border=TEAL)
node(980, 382, 290, 172, "Gradient Boosting", ["GradientBoostingRegressor", "300 trees, learning_rate 0.06", "max_depth 3, random_state 42", "StandardScaler + OneHotEncoder", "chronological split at 2026-08-10"], border=TEAL)
node(1310, 382, 270, 172, "Test evaluation", ["6,864 train rows", "1,728 test rows (144 days)", "RMSE 3.0118  /  MAE 2.2365", "R2 0.9022  /  MAPE 5.50%", "1,728 predictions produced"], border=TEAL)
arrow(570, 468, 606, 468, TEAL)
arrow(940, 468, 976, 468, TEAL)
arrow(1270, 468, 1306, 468, TEAL)

# Stage 3 nodes
node(270, 674, 450, 126, "MongoDB collection: forecasts", ["database stockcast  /  1,728 test-window docs", "fields: date, store_id, category, actual_units,", "predicted_units, abs_error, pct_error", "index on (run_id, date desc)"], border=PLUM)
node(770, 674, 400, 126, "MongoDB collection: model_runs", ["one document for run fc_20261220T193146Z", "metrics + hyperparameters + cutoff_date", "feature_importances, fit_seconds, created_at"], border=PLUM)
node(1240, 674, 330, 126, "Dashboard  /  src/app.py", ["HTTP server on port 8061", "reads forecasts + model_runs live", "stores filter + recent forecast list", "figures are never hard-coded"], border=AMBER)
arrow(720, 737, 766, 737, PLUM)
arrow(1170, 737, 1236, 737, AMBER)

# Cross-stage arrows: sales -> PyMongo read; evaluation -> forecasts + model_runs
d.line([(1340, 270), (1340, 352), (420, 352)], fill=TEAL, width=4)
arrow(420, 352, 420, 380, TEAL)
d.text((720, 330), "read from MongoDB  (find)", font=F_TAG, fill=TEAL)
d.line([(1445, 554), (1445, 620), (1010, 620)], fill=AMBER, width=4)
arrow(1010, 620, 1010, 670, AMBER)
d.text((1015, 598), "insert_many()  ->  forecasts + model_runs", font=F_TAG, fill=AMBER)

# Footer
d.line([(44, 858), (W - 44, 858)], fill=LINE, width=1)
d.text((48, 872), "Two-way loop: MongoDB -> training features -> Gradient Boosting -> forecasts + model_runs in MongoDB -> dashboard reads from the database.", font=F_S, fill=GRAY)
d.text((W - 300, 872), "database: stockcast  |  port 8061", font=F_TAG, fill=PLUM)

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print("saved", OUT)
