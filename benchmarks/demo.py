"""Generate a static portfolio page from the recorded CSV."""
import csv
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs" / "demo"
with (root / "results.csv").open(newline="") as file:
    reader = csv.DictReader(file)
    columns = reader.fieldnames
    rows = list(reader)
header = "".join("<th>" + escape(column.replace("_", " ")) + "</th>" for column in columns)
body = "".join("<tr>" + "".join("<td>" + escape(row[column]) + "</td>" for column in columns) + "</tr>" for row in rows)
(root / "index.html").write_text("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>EvalForge · Saved evaluation</title><style>body{font:1rem/1.5 system-ui;color:#193631;background:#f7faf8;margin:clamp(1rem,5vw,5rem)}main{max-width:76rem;margin:auto}h1{font-size:2.5rem}section{overflow:auto}table{border-collapse:collapse;background:white}td,th{padding:.7rem;text-align:left;border-bottom:1px solid #ccd9d5}</style>
<main><p>EvalForge / Saved evaluation</p><h1>Seat-hold policy comparison</h1>
<p>Three questions, two prompts and six recorded model calls. Human reviewers marked one answer incorrect.</p>
<section><table><caption>Recorded timings, token usage and human reviews</caption><thead><tr>""" + header +
"</tr></thead><tbody>" + body + """</tbody></table></section>
<p>Unreviewed fields have no recorded human grade. Retrieval is shared within each pair.</p>
</main></html>""")
