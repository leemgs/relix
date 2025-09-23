from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from relix.common import Alert
from relix.presenter.slack_notifier import send
from typing import List
import time, html

app = FastAPI(title="ReLiX Presenter")
ALERTS: List[dict] = []

@app.post("/notify")
async def notify(a: Alert):
    ALERTS.append(a.model_dump())
    text = f"[{a.level}] {a.service}: {a.reason} {a.details}"
    send(text)
    return {"status":"ok"}

@app.get("/", response_class=HTMLResponse)
def dashboard():
    rows = "".join([f"<tr><td>{html.escape(x['level'])}</td><td>{html.escape(x['service'])}</td><td>{x['ts']:.3f}</td><td>{html.escape(x['reason'])}</td><td>{html.escape(str(x['details']))}</td></tr>" for x in ALERTS[-200:]])
    html_doc = f"""
    <html><head><title>ReLiX Dashboard</title>
    <style>body{{font-family:sans-serif}} table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #ddd;padding:6px}}</style>
    </head><body>
    <h2>ReLiX Alerts</h2>
    <table><tr><th>Level</th><th>Service</th><th>Timestamp</th><th>Reason</th><th>Details</th></tr>
    {rows}
    </table>
    </body></html>
    """
    return HTMLResponse(html_doc)

@app.get("/alerts")
def get_alerts(limit: int = 200):
    return ALERTS[-limit:]
