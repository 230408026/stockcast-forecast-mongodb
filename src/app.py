# -*- coding: utf-8 -*-
"""StockCast dashboard: sidebar layout with an aggregated actual-vs-predicted chart."""
import html
import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from src.database import database
from src.settings import APP_PORT

STORES = ["All", "S1", "S2", "S3"]


def build_payload(store="All"):
    db = database()
    run = db.model_runs.find_one(sort=[("created_at", -1)], projection={"_id": 0})
    if not run:
        return None
    run_id = run["run_id"]
    base_match = {"run_id": run_id}
    if store in ("S1", "S2", "S3"):
        base_match["store_id"] = store

    date_rows = list(db.forecasts.aggregate([
        {"$match": base_match},
        {"$group": {"_id": "$date"}},
        {"$sort": {"_id": -1}},
        {"$limit": 14},
    ]))
    dates = sorted(r["_id"] for r in date_rows)
    daily = []
    if dates:
        daily = list(db.forecasts.aggregate([
            {"$match": {**base_match, "date": {"$gte": dates[0], "$lte": dates[-1]}}},
            {"$group": {
                "_id": "$date",
                "actual": {"$avg": "$actual_units"},
                "predicted": {"$avg": "$predicted_units"},
            }},
            {"$sort": {"_id": 1}},
        ]))

    recent = list(
        db.forecasts.find(base_match, {"_id": 0}).sort([("date", -1), ("store_id", 1), ("category", 1)]).limit(10)
    )
    for r in recent:
        r["date"] = r["date"].strftime("%Y-%m-%d") if hasattr(r["date"], "strftime") else str(r["date"])[:10]

    store_stats = list(db.forecasts.aggregate([
        {"$match": {"run_id": run_id}},
        {"$group": {
            "_id": "$store_id",
            "avg_actual": {"$avg": "$actual_units"},
            "avg_predicted": {"$avg": "$predicted_units"},
            "avg_abs_error": {"$avg": "$abs_error"},
        }},
        {"$sort": {"_id": 1}},
    ]))
    for s in store_stats:
        for k in ("avg_actual", "avg_predicted", "avg_abs_error"):
            s[k] = round(float(s[k]), 2)
    return {"run": run, "store": store, "recent": recent, "daily": daily, "store_stats": store_stats}


def chart_svg(daily):
    w, h = 720, 250
    left, right, top, bottom = 42, 14, 14, 34
    pw, ph = w - left - right, h - top - bottom
    if not daily:
        return f"<svg viewBox='0 0 {w} {h}' width='100%' height='{h}'></svg>"
    values = [float(d["actual"]) for d in daily] + [float(d["predicted"]) for d in daily]
    lo = min(values) - 4
    hi = max(values) + 4
    if hi - lo < 8:
        hi = lo + 8
    n = len(daily)

    def x(i):
        return left + (pw * i / max(1, n - 1))

    def y(v):
        return top + ph - (v - lo) / (hi - lo) * ph

    parts = [f"<svg viewBox='0 0 {w} {h}' width='100%' height='{h}' xmlns='http://www.w3.org/2000/svg' style='font-family:Segoe UI,Arial,sans-serif'>"]
    parts.append(f"<rect x='0' y='0' width='{w}' height='{h}' fill='#fffdf8'/>")
    for k in range(5):
        val = lo + (hi - lo) * k / 4
        yy = round(y(val), 1)
        parts.append(f"<line x1='{left}' y1='{yy}' x2='{w-right}' y2='{yy}' stroke='#e8e1d5' stroke-width='1'/>")
        parts.append(f"<text x='{left-7}' y='{yy+4}' text-anchor='end' font-size='10' fill='#7b7368'>{val:.0f}</text>")
    xa = [left + pw * i / (n - 1) for i in range(n)]
    ya = [y(float(d["actual"])) for d in daily]
    yp = [y(float(d["predicted"])) for d in daily]
    parts.append("<polyline fill='none' stroke='#1f7a8c' stroke-width='3' points='" + " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(xa, ya)) + "'/>")
    parts.append("<polyline fill='none' stroke='#c9791f' stroke-width='3' stroke-dasharray='7 5' points='" + " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(xa, yp)) + "'/>")
    for a, b in zip(xa, ya):
        parts.append(f"<circle cx='{a:.1f}' cy='{b:.1f}' r='3.2' fill='#1f7a8c'/>")
    for a, b in zip(xa, yp):
        parts.append(f"<circle cx='{a:.1f}' cy='{b:.1f}' r='3.2' fill='#c9791f'/>")
    step = max(1, n // 5)
    for i, d in enumerate(daily):
        if i % step == 0 or i == n - 1:
            label = d["_id"].strftime("%d %b") if hasattr(d["_id"], "strftime") else str(d["_id"])[5:10]
            parts.append(f"<text x='{x(i):.1f}' y='{h-12}' text-anchor='middle' font-size='10' fill='#7b7368'>{label}</text>")
    parts.append("</svg>")
    return "".join(parts)


def render(data):
    run = data["run"]
    m = run["metrics"]
    store = data["store"]
    recent_rows = []
    for r in data["recent"]:
        err = float(r["abs_error"])
        cls = "good" if err <= 3 else ("warn" if err <= 6 else "bad")
        recent_rows.append(
            "<tr>"
            f"<td>{r['date']}</td><td>{r['store_id']}</td><td>{r['category']}</td>"
            f"<td class='r'>{r['actual_units']}</td><td class='r'>{r['predicted_units']:.1f}</td>"
            f"<td class='r {cls}'>{err:.1f}</td>"
            "</tr>"
        )
    tabs = "".join(
        f"<a class='tab{' on' if s == store else ''}' href='/?store={s}'>{s if s != 'All' else 'All stores'}</a>"
        for s in STORES
    )
    store_cards = []
    max_mean = max((max(s["avg_actual"], s["avg_predicted"]) for s in data["store_stats"]), default=1)
    for s in data["store_stats"]:
        aw = s["avg_actual"] / max_mean * 100
        pw = s["avg_predicted"] / max_mean * 100
        store_cards.append(
            f"<div class='storecard'><div class='storehead'><b>{s['_id']}</b><span>MAE {s['avg_abs_error']:.2f}</span></div>"
            f"<div class='brow'><span>actual</span><div class='track'><i class='b1' style='width:{aw:.0f}%'></i></div><em>{s['avg_actual']:.1f}</em></div>"
            f"<div class='brow'><span>pred.</span><div class='track'><i class='b2' style='width:{pw:.0f}%'></i></div><em>{s['avg_predicted']:.1f}</em></div></div>"
        )
    imp = list(run.get("feature_importances", {}).items())[:6]
    mx = max(v for _, v in imp) if imp else 1
    imp_html = "".join(
        f"<div class='imp'><span class='iname'>{html.escape(k)}</span>"
        f"<span class='itrack'><span style='width:{v / mx * 100:.1f}%'></span></span>"
        f"<span class='ival'>{v:.3f}</span></div>" for k, v in imp
    )
    run_date = str(run.get("created_at", ""))[:16].replace("T", " ")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>StockCast — Demand Forecasts</title>
<style>
* {{ box-sizing: border-box; }}
body {{ margin:0; background:#f4efe4; color:#2c2a26; font-family:'Segoe UI',Arial,sans-serif; }}
.side {{ position:fixed; left:0; top:0; bottom:0; width:238px; background:#143f47; color:#f8f1e3; padding:28px 22px; }}
.brand {{ font-family:Georgia,serif; font-size:29px; font-weight:700; color:#fff9ec; letter-spacing:.5px; }}
.tag {{ font-size:11.5px; color:#a9c9c9; margin:6px 0 22px; line-height:1.5; }}
.nav {{ border-top:1px solid #2f5e66; padding-top:16px; margin-bottom:22px; }}
.navlabel {{ font-size:10px; letter-spacing:1.4px; text-transform:uppercase; color:#9ab9bc; margin-bottom:8px; }}
.tab {{ display:block; padding:7px 10px; margin:3px 0; border-radius:4px; color:#e7dfcf; text-decoration:none; font-size:13px; }}
.tab.on, .tab:hover {{ background:#215964; color:#fff; }}
.kpi {{ border-top:1px solid #2f5e66; padding:9px 0; display:flex; align-items:baseline; justify-content:space-between; }}
.kpi span {{ font-size:11.5px; color:#a9c9c9; letter-spacing:.5px; }}
.kpi b {{ font-family:Georgia,serif; font-size:20px; color:#fff9ec; }}
.sidefoot {{ position:absolute; left:22px; right:22px; bottom:22px; font-size:10.5px; color:#9ab9bc; line-height:1.6; border-top:1px solid #2f5e66; padding-top:12px; }}
.main {{ margin-left:238px; padding:26px 30px 26px; }}
.topline {{ display:flex; align-items:flex-end; justify-content:space-between; margin-bottom:16px; }}
h1 {{ font-family:Georgia,serif; font-size:25px; margin:0; color:#143f47; }}
.sub {{ font-size:12px; color:#766f62; margin-top:5px; }}
.badge {{ font-size:11px; background:#e3d9c6; color:#4c463b; padding:6px 10px; border-radius:3px; }}
.grid {{ display:grid; grid-template-columns:1.55fr 1fr; gap:16px; margin-bottom:16px; }}
.panel {{ background:#fffdf8; border:1px solid #e3dac9; border-radius:5px; padding:16px 18px; }}
.panel h2 {{ font-family:Georgia,serif; font-size:16px; margin:0 0 3px; color:#143f47; }}
.panel .psub {{ font-size:11px; color:#81786b; margin-bottom:10px; }}
.legend {{ display:flex; gap:16px; font-size:11px; color:#635d53; margin-bottom:2px; }}
.legend i {{ display:inline-block; width:20px; height:3px; vertical-align:middle; margin-right:5px; }}
.storecard {{ border-bottom:1px dashed #e5ddce; padding:7px 0; }}
.storecard:last-child {{ border-bottom:0; }}
.storehead {{ display:flex; justify-content:space-between; font-size:12.5px; margin-bottom:5px; color:#3e3a32; }}
.storehead span {{ color:#857c6d; }}
.brow {{ display:flex; align-items:center; gap:7px; font-size:10.5px; color:#70695d; margin:3px 0; }}
.brow span {{ width:36px; }}
.brow em {{ font-style:normal; width:35px; text-align:right; color:#4f4a40; }}
.track {{ flex:1; height:8px; background:#f0eadf; border-radius:3px; overflow:hidden; }}
.track i {{ display:block; height:8px; }}
.b1 {{ background:#1f7a8c; }} .b2 {{ background:#c9791f; }}
table {{ width:100%; border-collapse:collapse; font-size:12px; }}
th {{ text-align:left; font-size:10.5px; letter-spacing:.5px; text-transform:uppercase; color:#81786b; padding:5px 5px; border-bottom:1px solid #d9cfbd; }}
td {{ padding:5px 5px; border-bottom:1px solid #efe8dc; }}
.r {{ text-align:right; font-variant-numeric:tabular-nums; }}
.good {{ color:#1c7a52; font-weight:600; }} .warn {{ color:#b9791b; font-weight:600; }} .bad {{ color:#b23a3a; font-weight:600; }}
.imp {{ display:flex; align-items:center; gap:8px; margin:8px 0; font-size:11.5px; }}
.iname {{ width:145px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.itrack {{ flex:1; height:9px; background:#efe8dc; border-radius:2px; overflow:hidden; }}
.itrack span {{ display:block; height:9px; background:#1f7a8c; }}
.ival {{ width:42px; text-align:right; color:#756d60; }}
.foot {{ font-size:10.5px; color:#8a8173; margin-top:6px; }}
</style></head><body>
<aside class="side">
  <div class="brand">StockCast</div>
  <div class="tag">Daily retail demand<br>forecasting dashboard</div>
  <div class="nav"><div class="navlabel">View</div>{tabs}</div>
  <div class="navlabel">Latest run metrics</div>
  <div class="kpi"><span>RMSE</span><b>{m['rmse']:.2f}</b></div>
  <div class="kpi"><span>MAE</span><b>{m['mae']:.2f}</b></div>
  <div class="kpi"><span>R&sup2;</span><b>{m['r2']:.3f}</b></div>
  <div class="kpi"><span>MAPE</span><b>{m['mape_percent']:.1f}%</b></div>
  <div class="sidefoot">Run <b>{html.escape(run['run_id'])}</b><br>Cutoff {html.escape(run['cutoff_date'])}<br>Test rows {run['test_size']}<br>{html.escape(run['model_type'])}<br>{html.escape(run_date)} UTC</div>
</aside>
<main class="main">
  <div class="topline">
    <div><h1>Forecast performance</h1><div class="sub">MongoDB collection <b>forecasts</b> &middot; filter: {html.escape(store)}</div></div>
    <div class="badge">MongoDB 8.0 &nbsp;|&nbsp; source: forecasts + model_runs</div>
  </div>
  <div class="grid">
    <div class="panel">
      <h2>Actual vs predicted demand</h2>
      <div class="psub">Mean units per day across the 12 store-category series, last {len(data['daily'])} test dates (MongoDB avg aggregation)</div>
      <div class="legend"><span><i style="background:#1f7a8c"></i>Actual units</span><span><i style="background:#c9791f"></i>Predicted units</span></div>
      {chart_svg(data['daily'])}
    </div>
    <div class="panel">
      <h2>Store breakdown</h2>
      <div class="psub">Test-period means and mean absolute error (all categories)</div>
      {''.join(store_cards)}
      <div class="foot">Mean demand is lower in S3 (store factor 0.79), so both its bars and its MAE are smaller.</div>
    </div>
  </div>
  <div class="grid">
    <div class="panel">
      <h2>Recent forecasts</h2>
      <div class="psub">Latest 10 records returned by <code>find({{run_id, store_id?}}).sort(date desc)</code></div>
      <table><thead><tr><th>Date</th><th>Store</th><th>Category</th><th class="r">Actual</th><th class="r">Predicted</th><th class="r">Abs err</th></tr></thead>
      <tbody>{''.join(recent_rows)}</tbody></table>
    </div>
    <div class="panel">
      <h2>Top model drivers</h2>
      <div class="psub">Feature importance stored in <code>model_runs</code></div>
      {imp_html}
      <div class="foot" style="margin-top:12px">Lag features and the shifted 7-day rolling mean carry most of the signal; promotion and calendar flags add the rest.</div>
    </div>
  </div>
</main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, code, body, ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        store = q.get("store", ["All"])[0]
        if store not in STORES:
            store = "All"
        data = build_payload(store)
        if self.path.startswith("/api/forecast"):
            self.reply(200 if data else 404, json.dumps(data, default=str), "application/json")
            return
        if urlparse(self.path).path not in ("/", "/index.html"):
            self.reply(404, "not found", "text/plain")
            return
        if not data:
            self.reply(503, "No forecast run yet. Run src.pipeline --train first.", "text/plain")
            return
        self.reply(200, render(data))


if __name__ == "__main__":
    print(f"StockCast dashboard: http://127.0.0.1:{APP_PORT}")
    ThreadingHTTPServer(("127.0.0.1", APP_PORT), Handler).serve_forever()
