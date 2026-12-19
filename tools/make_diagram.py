# -*- coding: utf-8 -*-
"""Draw the StockCast architecture diagram (docs/architecture.png)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "architecture.png"
FD = Path(r"C:\Windows\Fonts")
W, H = 1700, 940
PLUM = (74, 37, 69)
TEAL = (31, 122, 140)
MINT = (232, 246, 244)
SAND = (250, 247, 241)
INK = (48, 43, 47)
GRAY = (112, 103, 113)
AMBER = (180, 112, 32)
LINE = (180, 168, 184)


def f(name, size):
    return ImageFont.truetype(str(FD / name), size)


F_T = f("georgiab.ttf", 36)
F_S = f("segoeui.ttf", 18)
F_B = f("segoeuib.ttf", 21)
F_X = f("segoeui.ttf", 16)
F_SM = f("segoeui.ttf", 14)
F_L = f("segoeuib.ttf", 15)

img = Image.new("RGB", (W, H), (253, 252, 249))
d = ImageDraw.Draw(img)


def ctext(cx, y, text, font, fill=INK):
    w = d.textlength(text, font=font)
    d.text((cx - w / 2, y), text, font=font, fill=fill)


def box(x, y, w, h, title, lines, fill=MINT, border=TEAL):
    d.rounded_rectangle([x, y, x + w, y + h], radius=20, fill=fill, outline=border, width=3)
    d.rounded_rectangle([x, y, x + w, y + 44], radius=20, fill=border)
    d.rectangle([x, y + 24, x + w, y + 44], fill=border)
    ctext(x + w / 2, y + 8, title, F_B, (255, 255, 255))
    yy = y + 60
    for ln in lines:
        ctext(x + w / 2, yy, ln, F_X, INK)
        yy += 25


def arrow(pts, color=TEAL, width=5, head=13):
    import math
    for i in range(len(pts) - 2):
        d.line(pts[i:i + 2], fill=color, width=width)
    a, b = pts[-2], pts[-1]
    d.line([a, b], fill=color, width=width)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    p1 = (b[0] - head * math.cos(ang - .45), b[1] - head * math.sin(ang - .45))
    p2 = (b[0] - head * math.cos(ang + .45), b[1] - head * math.sin(ang + .45))
    d.polygon([b, p1, p2], fill=color)


def text(x, y, t, font=F_L, fill=GRAY):
    d.text((x, y), t, font=font, fill=fill)


# Header
d.rectangle([0, 0, W, 118], fill=SAND)
d.rectangle([0, 114, W, 118], fill=TEAL)
d.text((52, 28), "StockCast — Retail Demand Forecasting Platform", font=F_T, fill=PLUM)
d.text((54, 78), "MongoDB 8.0  |  Gradient Boosting Regression  |  CMP307 Database Management Systems  |  Taylan Emre Timur (230408026)", font=F_S, fill=GRAY)

# Boxes
box(50, 220, 260, 285, "Sales Data Source", ["sales.csv", "8,760 daily records", "3 stores × 4 categories", "× 730 days", "2025-01-01 → 2026-12-31"], fill=(249, 246, 251), border=(125, 103, 133))
box(390, 205, 320, 315, "Feature Builder + Model", ["src/generate_data.py", "src/pipeline.py", "lag_7, lag_14", "rolling_7_mean (shifted)", "OneHotEncoder + Scaler", "GradientBoostingRegressor", "300 trees, lr=0.06, depth=3"], fill=MINT, border=TEAL)

# MongoDB cylinder (plum)
dx, dy, dw, dh = 800, 195, 390, 345
d.ellipse([dx, dy, dx + dw, dy + 56], fill=(236, 229, 238), outline=PLUM, width=3)
d.rectangle([dx, dy + 28, dx + dw, dy + dh - 28], fill=(244, 239, 246), outline=PLUM, width=3)
d.line([(dx, dy + 28), (dx, dy + dh - 28)], fill=PLUM, width=3)
d.line([(dx + dw, dy + 28), (dx + dw, dy + dh - 28)], fill=PLUM, width=3)
d.ellipse([dx, dy + dh - 56, dx + dw, dy + dh], fill=(244, 239, 246), outline=PLUM, width=3)
d.arc([dx, dy + dh - 56, dx + dw, dy + dh], 0, 180, fill=PLUM, width=3)
ctext(dx + dw / 2, dy + 60, "MongoDB 8.0 — database: stockcast", F_B, PLUM)
cols = [
    ("sales", "8,760 docs · BSON Date + compound index"),
    ("forecasts", "1,728 docs · test window 2026-08-10+" ),
    ("model_runs", "metrics, cutoff, feature importance"),
]
yy = dy + 104
for name, desc in cols:
    d.rounded_rectangle([dx + 24, yy, dx + dw - 24, yy + 46], radius=9, fill=(255, 255, 255), outline=LINE, width=2)
    d.text((dx + 38, yy + 4), name, font=F_L, fill=PLUM)
    d.text((dx + 38, yy + 23), desc, font=F_SM, fill=GRAY)
    yy += 58

box(1290, 205, 360, 315, "Forecast Dashboard", ["src/app.py  ·  :8061", "GET /  → HTML view", "GET /api/forecast → JSON", "RMSE / MAE / R² / MAPE cards", "recent forecasts table", "error by store + importances"], fill=(253, 247, 238), border=AMBER)

# arrows
arrow([(310, 365), (390, 365)], (125, 103, 133), 4)
text(322, 333, "read CSV")
arrow([(710, 325), (800, 325)], TEAL, 5)
text(741, 293, "find()", fill=TEAL)
arrow([(800, 425), (710, 425)], AMBER, 5)
text(704, 435, "insert_many()", fill=AMBER)
arrow([(1190, 350), (1290, 350)], AMBER, 5)
text(1224, 318, "read", fill=AMBER)

# bottom info
iy = 610
d.rounded_rectangle([50, iy, 835, 890], radius=16, fill=(255, 255, 255), outline=(223, 214, 225), width=2)
d.text((76, iy + 18), "Forecasting pipeline and two-way data flow", font=F_B, fill=PLUM)
left = [
    "1. generate_data.py builds a deterministic daily sales file (seed 408026).",
    "2. pipeline.py --seed-db inserts 8,760 documents with BSON dates into sales.",
    "3. --train reads sales from MongoDB and groups by store_id + category.",
    "4. Feature builder adds lag_7, lag_14, shifted rolling_7_mean, calendar flags.",
    "5. Chronological split at 2026-08-10: 6,864 train rows, 1,728 test rows.",
    "6. 1,728 predictions are written back to forecasts; metrics go to model_runs.",
]
for i, s in enumerate(left):
    d.text((76, iy + 60 + i * 32), s, font=F_X, fill=INK)

d.rounded_rectangle([870, iy, 1650, 890], radius=16, fill=(255, 255, 255), outline=(223, 214, 225), width=2)
d.text((896, iy + 18), "Storage, indexing and deployment notes", font=F_B, fill=PLUM)
right = [
    "• MongoDB wire protocol over TCP 127.0.0.1:27017; PyMongo 4.x driver.",
    "• Single-machine local deployment (Windows + MongoDB 8.0.14); docker-compose.yml optional.",
    "• sales index: {store_id: 1, category: 1, date: 1} for range queries per series.",
    "• forecasts indexes: {run_id: 1, date: -1} and {run_id, store_id, category, date}.",
    "• Dates stored as BSON Date, so range filters and $sort operate natively.",
    "• Flow is two-way: DB → model for training features, model → DB for forecasts.",
]
for i, s in enumerate(right):
    d.text((896, iy + 60 + i * 32), s, font=F_X, fill=INK)

d.line([(50, 910), (1650, 910)], fill=(210, 202, 212), width=1)
OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print("saved", OUT)
