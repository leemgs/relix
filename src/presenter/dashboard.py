from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn
import pandas as pd
from pathlib import Path

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
def home():
    p = Path("data/traces/predictions.csv")
    if not p.exists():
        body = "<p>Run <code>make demo</code> first to generate predictions.</p>"
    else:
        df = pd.read_csv(p).tail(50)
        rows = "".join(f"<tr><td>{int(r.t)}</td><td>{r.score:.3f}</td><td>{int(r.label)}</td></tr>" for r in df.itertuples())
        body = f"""
        <h2>ReLiX Demo Dashboard</h2>
        <p>Last 50 predictions</p>
        <table border="1" cellpadding="6">
          <tr><th>t</th><th>score</th><th>label</th></tr>
          {rows}
        </table>
        <p>Threshold at 0.6 (demo). Higher scores indicate predicted incident risk.</p>
        """
    html = f"""
    <html><body style="font-family:sans-serif;max-width:900px;margin:2rem auto;">
      {body}
    </body></html>
    """
    return HTMLResponse(html)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
