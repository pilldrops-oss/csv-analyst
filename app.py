"""CSV analyst: drop in a CSV, get a summary and charts. Runs in a PillDrops sandbox."""

import base64
import html
import io
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

MAX_BYTES = 20 * 1024 * 1024
MAX_CHARTS = 6
HERE = os.path.dirname(os.path.abspath(__file__))

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>CSV analyst</title>
<style>
body{font-family:system-ui,sans-serif;max-width:960px;margin:0 auto;padding:24px 16px;color:#1b1b1b;background:#fafafa}
h1{font-size:24px;margin:0 0 4px}p.sub{color:#666;margin:0 0 20px}
.drop{border:2px dashed #bbb;border-radius:10px;padding:28px;text-align:center;background:#fff}
button{font:inherit;padding:8px 14px;border-radius:8px;border:1px solid #333;background:#111;color:#fff;cursor:pointer}
button.alt{background:#fff;color:#111}
table{border-collapse:collapse;width:100%;font-size:13px;background:#fff;margin:8px 0 20px}
th,td{border:1px solid #e3e3e3;padding:5px 8px;text-align:left}th{background:#f2f2f2}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}
.charts img{width:100%;background:#fff;border:1px solid #e3e3e3;border-radius:8px}
.err{color:#b00020}#out{margin-top:24px;overflow-x:auto}
</style></head><body>
<h1>CSV analyst</h1><p class="sub">Drop a CSV file to get its shape, column types, missing values, statistics and charts.</p>
<div class="drop" id="drop"><p>Drop a CSV here, or</p>
<input type="file" id="file" accept=".csv,text/csv"> <button class="alt" id="sample">Try the sample data</button></div>
<div id="out"></div>
<script>
const out = document.getElementById('out')
async function analyse(body, name) {
  out.textContent = 'Analysing ' + name + '…'
  const res = await fetch('/analyse', {method: 'POST', body})
  out.innerHTML = await res.text()
}
document.getElementById('file').onchange = e => { const f = e.target.files[0]; if (f) analyse(f, f.name) }
document.getElementById('sample').onclick = () => fetch('/sample.csv').then(r => r.blob()).then(b => analyse(b, 'sample.csv'))
const drop = document.getElementById('drop')
drop.ondragover = e => e.preventDefault()
drop.ondrop = e => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) analyse(f, f.name) }
</script></body></html>"""


def chart(draw):
    fig, ax = plt.subplots(figsize=(4.2, 3))
    draw(ax)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return '<img alt="" src="data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode() + '">'


def report(raw: bytes) -> str:
    df = pd.read_csv(io.BytesIO(raw))
    numeric = df.select_dtypes("number")
    parts = [f"<h2>{len(df):,} rows × {len(df.columns)} columns</h2>"]

    columns = pd.DataFrame({
        "type": df.dtypes.astype(str),
        "missing": df.isna().sum(),
        "unique": df.nunique(),
        "example": df.iloc[0] if len(df) else "",
    })
    parts.append("<h3>Columns</h3>" + columns.to_html(escape=True))
    if not numeric.empty:
        parts.append("<h3>Statistics</h3>" + numeric.describe().round(3).to_html(escape=True))

    charts = []
    for col in numeric.columns[:MAX_CHARTS]:
        charts.append(chart(lambda ax, c=col: (numeric[c].dropna().plot.hist(ax=ax, bins=20), ax.set_title(c))))
    for col in df.select_dtypes(exclude="number").columns:
        if len(charts) >= MAX_CHARTS:
            break
        counts = df[col].value_counts().head(10)
        if 1 < len(counts) and df[col].nunique() <= 50:
            charts.append(chart(lambda ax, c=col, v=counts: (v[::-1].plot.barh(ax=ax), ax.set_title(c))))
    if numeric.shape[1] >= 2:
        corr = numeric.corr().round(2)
        parts.append("<h3>Correlations</h3>" + corr.to_html(escape=True))
    if charts:
        parts.append('<h3>Charts</h3><div class="charts">' + "".join(charts) + "</div>")
    parts.append("<h3>First rows</h3>" + df.head(10).to_html(escape=True, index=False))
    return "".join(parts)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, ctype="text/html; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE)
        elif self.path == "/sample.csv":
            with open(os.path.join(HERE, "sample.csv"), "rb") as f:
                self.send(200, f.read(), "text/csv")
        else:
            self.send(404, "not found", "text/plain")

    def do_POST(self):
        if self.path != "/analyse":
            return self.send(404, "not found", "text/plain")
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BYTES:
            return self.send(413, '<p class="err">Send a CSV file up to 20 MB.</p>')
        try:
            self.send(200, report(self.rfile.read(length)))
        except Exception as e:  # the page shows why a file could not be read
            self.send(400, f'<p class="err">Could not analyse that file: {html.escape(str(e))}</p>')


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"CSV analyst on port {port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
