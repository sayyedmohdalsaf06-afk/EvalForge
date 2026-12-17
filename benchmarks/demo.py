"""Generate the read-only portfolio page from the recorded CSV."""
import csv
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs" / "demo"
with (root / "results.csv").open(newline="") as file:
    reader = csv.DictReader(file)
    columns = reader.fieldnames
    rows = list(reader)

labels = {
    "case_id": "Test case", "variant": "Prompt", "status": "Status",
    "retrieval_ms": "Retrieval (ms)", "model_ms": "Model (ms)",
    "input_tokens": "Input tokens", "output_tokens": "Output tokens",
    "correctness": "Correctness", "faithfulness": "Faithfulness", "abstention": "Abstention",
}
headers = "".join(f'<th scope="col">{escape(labels[column])}</th>' for column in columns)
body = ""
for row in rows:
    cells = []
    for column in columns:
        value = row[column]
        if column in ("retrieval_ms", "model_ms"):
            value = f"{float(value):.1f}"
        cells.append(f"<td>{escape(value)}</td>")
    body += "<tr>" + "".join(cells) + "</tr>\n"

(root / "index.html").write_text('''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>EvalForge · Saved evaluation</title>
<style>
:root{font-family:system-ui,-apple-system,sans-serif;color:#172d29;background:#f4f7f5}
*{box-sizing:border-box}body{margin:0}main{max-width:1280px;margin:auto;padding:40px 24px 64px}
nav{color:#356759;font-weight:700;border-bottom:1px solid #dce7e1;padding-bottom:22px}
h1{font-size:clamp(2rem,5vw,3.2rem);letter-spacing:-.04em;line-height:1.1;margin:16px 0}
p{line-height:1.6;color:#526b63}.intro{max-width:690px;margin-bottom:32px}
.card{background:white;border:1px solid #dce7e1;border-radius:14px;overflow:hidden}
.heading{padding:22px 24px;border-bottom:1px solid #e5eeea}.heading h2{font-size:1.15rem;margin:0}
.heading p{margin:5px 0 0;font-size:.9rem}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.88rem}
th,td{padding:14px 16px;text-align:left;border-bottom:1px solid #edf2ef;white-space:nowrap}
th{color:#58766b;font-size:.75rem;letter-spacing:.02em}tr:last-child td{border:0}
footer{margin-top:22px;font-size:.9rem}a{color:#14634f;font-weight:600}
</style></head><body><main>
<nav>EvalForge</nav><div class="intro"><p>READ-ONLY EVALUATION</p>
<h1>Seat-hold policy comparison</h1>
<p>Two prompts answered three questions. This saved evaluation records timings, token usage and human review grades.</p></div>
<section class="card" aria-labelledby="results-title"><div class="heading"><h2 id="results-title">Recorded results</h2>
<p>One answer was marked incorrect. Retrieval timing is shared by each pair.</p></div>
<div class="scroll"><table><thead><tr>''' + headers + '</tr></thead><tbody>' + body + '''</tbody></table></div></section>
<footer><p>Unreviewed fields have no recorded human grade. Timings are rounded to one decimal place.</p>
<a href="results.csv" download>Download results as CSV</a></footer></main></body></html>
''')
