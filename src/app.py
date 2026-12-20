# -*- coding: utf-8 -*-
"""Read-only StockCast forecast dashboard (port 8061)."""
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.database import database
from src.settings import APP_PORT


def build_payload():
    db = database()
    run = db.model_runs.find_one(sort=[("created_at", -1)], projection={"_id": 0})
    if not run:
        return None
    run_id = run["run_id"]
    recent = list(db.forecasts.find(
        {"run_id": run_id}, {"_id": 0}
    ).sort("date", -1).limit(12))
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
    return {"run": run, "recent_forecasts": recent, "store_stats": store_stats}


def page(data):
    run = data["run"]
    m = run["metrics"]
    rows = []
    for r in data["recent_forecasts"]:
        err = r["abs_error"]
        cls = "ok" if err <= 4 else ("mid" if err <= 8 else "bad")
        rows.append(
            "<tr>"
            f"<td>{r['date']}</td><td>{r['store_id']}</td><td>{r['category']}</td>"
            f"<td class='num'>{r['actual_units']}</td><td class='num'>{r['predicted_units']:.1f}</td>"
            f"<td class='num {cls}'>{err:.1f}</td>"
            "</tr>"
        )
    stores = []
    for s in data["store_stats"]:
        stores.append(
            f"<div class='store'><b>{s['_id']}</b><span>actual mean {s['avg_actual']}</span>"
            f"<span>predicted mean {s['avg_predicted']}</span><span>MAE {s['avg_abs_error']}</span></div>"
        )
    imp = list(run.get("feature_importances", {}).items())[:6]
    mx = max(v for _, v in imp) if imp else 1
    imp_html = "".join(
        f"<div class='imp'><span class='iname'>{html.escape(k)}</span>"
        f"<span class='itrack'><span style='width:{v / mx * 100:.1f}%'></span></span>"
        f"<span class='ival'>{v:.3f}</span></div>" for k, v in imp
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>StockCast | Retail Demand Forecasts</title>
<style>
body {{ margin:0; font-family: Georgia, 'Times New Roman', serif; background:#f5f3ee; color:#2b2a27; }}
header {{ background:#4a2545; color:#fdf8f2; padding:24px 36px; }}
header h1 {{ margin:0; font-size:27px; letter-spacing:.2px; }}
header p {{ margin:7px 0 0; font-family:'Segoe UI',Arial,sans-serif; font-size:13px; color:#e4d3df; }}
main {{ max-width:1080px; margin:24px auto; padding:0 18px; }}
.stats {{ display:grid; grid-template-columns:repeat(5,1fr); gap:12px; margin-bottom:18px; }}
.stat {{ background:#fff; border:1px solid #e0dbe8; border-top:4px solid #1f7a8c; border-radius:6px; padding:12px 14px; }}
.stat .lab {{ font-family:'Segoe UI',Arial,sans-serif; font-size:11px; text-transform:uppercase; letter-spacing:.5px; color:#7a6f82; }}
.stat .val {{ font-size:25px; font-weight:bold; color:#4a2545; margin-top:4px; }}
.panel {{ background:#fff; border:1px solid #e0dbe8; border-radius:6px; padding:18px 20px; margin-bottom:18px; }}
.panel h2 {{ font-size:18px; margin:0 0 10px; color:#4a2545; }}
table {{ width:100%; border-collapse:collapse; font-family:'Segoe UI',Arial,sans-serif; font-size:13px; }}
th {{ background:#f0ebf4; text-align:left; padding:7px 8px; color:#4a2545; border-bottom:2px solid #d6c9de; }}
td {{ padding:7px 8px; border-bottom:1px solid #eee9f2; }}
.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
.ok {{ color:#1c7a52; font-weight:600; }} .mid {{ color:#b8791b; font-weight:600; }} .bad {{ color:#b23a3a; font-weight:600; }}
.two {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.store {{ display:flex; gap:10px; padding:8px 0; border-bottom:1px dashed #e3dce9; font-family:'Segoe UI',Arial,sans-serif; font-size:13px; flex-wrap:wrap; }}
.store b {{ color:#1f7a8c; width:35px; }} .store span {{ color:#5d5766; }}
.imp {{ display:flex; align-items:center; gap:8px; margin:7px 0; font-family:'Segoe UI',Arial,sans-serif; font-size:12.5px; }}
.iname {{ width:150px; }} .itrack {{ flex:1; height:10px; background:#ede8f2; border-radius:3px; overflow:hidden; }}
.itrack span {{ display:block; height:10px; background:#1f7a8c; }} .ival {{ width:44px; text-align:right; color:#6b6475; }}
footer {{ text-align:center; color:#8a8292; font-family:'Segoe UI',Arial,sans-serif; font-size:12px; margin:14px 0 26px; }}
</style></head><body>
<header><h1>StockCast &mdash; Daily Demand Forecast</h1>
<p>CMP307 Database Management Systems &middot; forecasts read from MongoDB (run {html.escape(run['run_id'])}, cutoff {html.escape(run['cutoff_date'])})</p></header>
<main>
  <div class="stats">
    <div class="stat"><div class="lab">RMSE</div><div class="val">{m['rmse']:.2f}</div></div>
    <div class="stat"><div class="lab">MAE</div><div class="val">{m['mae']:.2f}</div></div>
    <div class="stat"><div class="lab">R&sup2;</div><div class="val">{m['r2']:.3f}</div></div>
    <div class="stat"><div class="lab">MAPE</div><div class="val">{m['mape_percent']:.1f}%</div></div>
    <div class="stat"><div class="lab">Test rows</div><div class="val">{run['test_size']}</div></div>
  </div>
  <div class="panel"><h2>Recent forecasts stored in <code>forecasts</code></h2>
    <table><thead><tr><th>Date</th><th>Store</th><th>Category</th><th class="num">Actual units</th><th class="num">Predicted</th><th class="num">Abs. error</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table>
  </div>
  <div class="two">
    <div class="panel"><h2>Error by store (test period)</h2>{''.join(stores)}</div>
    <div class="panel"><h2>Feature importance (Gradient Boosting)</h2>{imp_html}</div>
  </div>
  <footer>StockCast &middot; Taylan Emre Timur &middot; 230408026 &middot; MongoDB 8.0 + scikit-learn</footer>
</main></body></html>"""


class App(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, status, body, ctype="text/html; charset=utf-8"):
        raw = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.startswith("/api/forecast"):
            data = build_payload()
            self.reply(200 if data else 404, json.dumps(data, default=str), "application/json")
            return
        if self.path not in ("/", "/index.html"):
            self.reply(404, "not found", "text/plain")
            return
        data = build_payload()
        if not data:
            self.reply(503, "No forecast run yet. Run src.pipeline --train first.", "text/plain")
            return
        self.reply(200, page(data))


if __name__ == "__main__":
    print(f"StockCast dashboard: http://127.0.0.1:{APP_PORT}")
    ThreadingHTTPServer(("127.0.0.1", APP_PORT), App).serve_forever()
