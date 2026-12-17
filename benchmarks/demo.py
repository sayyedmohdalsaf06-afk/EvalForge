"""Generate the read-only portfolio page from the recorded CSV."""
import csv
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs" / "demo"
with (root / "results.csv").open(newline="") as file:
    rows = list(csv.DictReader(file))

cases = {
    "hold-default": ("Default seat hold", "Answerable"),
    "hold-exception": ("Hold exception", "Answerable"),
    "refreshments": ("Refreshments", "Unanswerable"),
}


def rating(value):
    labels = {"pass": "Pass", "fail": "Fail", "unreviewed": "Unreviewed"}
    return f'<span class="rating {escape(value)}">{labels.get(value, escape(value))}</span>'


cards = []
for case_id, (name, kind) in cases.items():
    pair = [row for row in rows if row["case_id"] == case_id]
    variants = []
    for row in pair:
        variant = escape(row["variant"])
        criteria = ("Abstention", row["abstention"]) if kind == "Unanswerable" else ("Correctness", row["correctness"])
        variants.append(f'''
        <div class="variant">
          <div class="variant-top"><span class="variant-label"><span class="letter">{variant}</span> Prompt {variant}</span><span class="completed"><span></span>Completed</span></div>
          <div class="verdict"><span>{criteria[0]}</span>{rating(criteria[1])}</div>
          <div class="verdict"><span>Faithfulness</span>{rating(row["faithfulness"])}</div>
          <div class="numbers"><div><strong>{float(row["model_ms"]):.0f}<small> ms</small></strong><span>Model time</span></div><div><strong>{escape(row["input_tokens"])}<small> in</small> / {escape(row["output_tokens"])}<small> out</small></strong><span>Tokens</span></div></div>
        </div>''')
    cards.append(f'''
    <article class="case">
      <div class="case-header"><div><span class="case-kind">{escape(kind)}</span><h3>{escape(name)}</h3></div><span class="case-id">{escape(case_id)}</span></div>
      <div class="variants">{''.join(variants)}</div>
      <div class="case-footer">Shared retrieval time <strong>{float(pair[0]["retrieval_ms"]):.0f} ms</strong></div>
    </article>''')

(root / "index.html").write_text('''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="description" content="Explore a saved EvalForge prompt comparison.">
<title>EvalForge | Evaluation results</title>
<style>
:root{font-family:Inter,"Segoe UI",system-ui,sans-serif;color:#1a2a2a;background:#f3f6f4;font-synthesis:none}
*{box-sizing:border-box}body{margin:0}a{color:inherit}a:focus-visible{outline:3px solid #2d9176;outline-offset:4px}
.topbar{height:76px;background:#fff;border-bottom:1px solid #e1e9e5}.top-inner{max-width:1320px;margin:auto;height:100%;padding:0 48px;display:flex;align-items:center;justify-content:space-between;gap:20px}
.brand{display:flex;gap:12px;align-items:center;text-decoration:none;font-weight:750;letter-spacing:-.04em;font-size:21px}.brand-mark{width:34px;height:34px;border-radius:10px;background:#226c59;color:white;display:grid;place-items:center;font-size:17px}
.top-links{display:flex;align-items:center;gap:26px;font-size:13px;font-weight:600;color:#556d65}.top-links a{text-decoration:none}.top-links a:hover{color:#17654f}
main{max-width:1320px;padding:0 48px 80px;margin:auto}.hero{padding:65px 0 42px;display:grid;grid-template-columns:1fr auto;align-items:end;gap:30px}
.eyebrow{display:flex;align-items:center;gap:9px;color:#29745f;font-size:11px;font-weight:750;letter-spacing:.12em;text-transform:uppercase}.eyebrow:before{content:"";width:7px;height:7px;border-radius:50%;background:#49ab86}
h1{margin:18px 0 14px;font-size:clamp(36px,4.5vw,58px);line-height:1.08;letter-spacing:-.055em;font-weight:720}.hero p{margin:0;color:#64766e;font-size:16px;line-height:1.65;max-width:690px}.download{display:inline-flex;align-items:center;gap:10px;padding:13px 18px;background:#205f4f;border-radius:9px;color:white;text-decoration:none;font-size:13px;font-weight:700;white-space:nowrap}.download:hover{background:#174c3f}
.overview{background:#1d3c35;color:white;border-radius:16px;padding:27px 32px;display:grid;grid-template-columns:1.4fr repeat(3,1fr);gap:22px;align-items:center}.overview-title{font-size:15px;font-weight:700}.overview-sub{font-size:12px;color:#aac6b8;margin-top:6px;line-height:1.55}.stat{border-left:1px solid #537369;padding-left:27px}.stat strong{display:block;font-size:27px;letter-spacing:-.03em}.stat span{display:block;color:#bed0c7;font-size:12px;margin-top:4px}
.section-title{display:flex;align-items:end;justify-content:space-between;gap:20px;margin:52px 0 20px}.section-title h2{margin:0;font-size:24px;letter-spacing:-.035em}.section-title p{margin:7px 0 0;font-size:14px;color:#72837b}.section-note{font-size:12px;color:#64796e;white-space:nowrap}
.cases{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.case{background:#fff;border:1px solid #e1e9e5;border-radius:14px;overflow:hidden;box-shadow:0 4px 18px rgba(25,56,44,.025)}.case-header{padding:23px 22px 19px;display:flex;gap:8px;justify-content:space-between;align-items:start}.case-kind{text-transform:uppercase;letter-spacing:.09em;color:#799087;font-size:10px;font-weight:750}.case h3{font-size:17px;letter-spacing:-.03em;margin:9px 0 0}.case-id{font-family:ui-monospace,monospace;color:#8c9f96;font-size:10px;padding-top:3px}.variants{padding:0 14px 14px;display:grid;gap:10px}.variant{border:1px solid #e9efeb;background:#fbfcfb;border-radius:10px;padding:15px}.variant-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:17px;gap:8px}.variant-label{display:flex;align-items:center;gap:9px;font-size:13px;font-weight:700}.letter{display:grid;place-items:center;width:27px;height:27px;background:#e7f2ed;color:#246e58;border-radius:7px;font-weight:800}.completed{font-size:10px;color:#5b8873;font-weight:650;display:flex;align-items:center;gap:5px}.completed span{width:5px;height:5px;background:#5aa582;border-radius:50%}
.verdict{display:flex;justify-content:space-between;align-items:center;font-size:12px;color:#6d8077;padding:5px 0}.rating{font-size:10px;font-weight:750;padding:5px 8px;border-radius:6px}.pass{color:#267454;background:#e8f5ed}.fail{color:#a45c37;background:#fcf0e7}.unreviewed{color:#7f8c85;background:#f0f3f1}
.numbers{border-top:1px solid #e8efea;margin-top:12px;padding-top:13px;display:flex;gap:36px}.numbers strong{display:block;font-size:14px;letter-spacing:-.02em}.numbers strong small{font-size:10px;color:#8b9c93;font-weight:500}.numbers div>span{display:block;font-size:10px;color:#899a91;margin-top:4px}.case-footer{border-top:1px solid #edf2ee;padding:14px 22px;color:#84958c;font-size:11px}.case-footer strong{color:#5a7265}
.explainer{margin-top:20px;padding:20px 24px;border:1px solid #dbe9e1;background:#eaf3ed;border-radius:12px;display:flex;gap:14px;align-items:start}.info{background:#d8ebe0;color:#317657;border-radius:50%;width:23px;height:23px;display:grid;place-items:center;font-size:12px;font-weight:800;flex:none}.explainer strong{font-size:13px}.explainer p{font-size:12px;color:#657e70;line-height:1.6;margin:5px 0 0}
footer{margin-top:45px;padding-top:22px;border-top:1px solid #dfe8e2;display:flex;justify-content:space-between;gap:20px;color:#90a098;font-size:11px}footer a{color:#668477}
@media(max-width:1050px){.cases{grid-template-columns:1fr 1fr}.overview{grid-template-columns:1fr repeat(3,1fr)}.top-inner,main{padding-left:28px;padding-right:28px}}
@media(max-width:680px){.topbar{height:66px}.top-inner,main{padding-left:20px;padding-right:20px}.top-links{gap:15px}.top-links .source{display:none}.hero{padding:45px 0 30px;grid-template-columns:1fr}.download{justify-self:start}.overview{grid-template-columns:1fr 1fr;padding:24px;gap:22px}.overview-intro{grid-column:1/-1}.stat{padding-left:14px}.stat:nth-child(2){border-left:0;padding-left:0}.cases{grid-template-columns:1fr}.section-title{margin-top:38px;display:block}.section-note{display:block;margin-top:10px}.case-id{font-size:10px}footer{display:block}}
</style></head><body>
<header class="topbar"><div class="top-inner"><a class="brand" href="./"><span class="brand-mark" aria-hidden="true">✳</span>evalforge</a><nav class="top-links" aria-label="Page navigation"><a href="#results">Results</a><a class="source" href="https://github.com/sayyedmohdalsaf06-afk/EvalForge">View source</a><a href="results.csv" download>Export CSV</a></nav></div></header>
<main><section class="hero"><div><div class="eyebrow">Saved evaluation</div><h1>See how the answers<br>compare.</h1><p>A recorded prompt comparison against a seat-hold policy. Explore the review outcomes, model timings, and token usage for each response.</p></div><a class="download" href="results.csv" download>Download results <span aria-hidden="true">↓</span></a></section>
<section class="overview" aria-label="Evaluation summary"><div class="overview-intro"><div class="overview-title">Comparison at a glance</div><div class="overview-sub">A saved evaluation of two prompts<br>across three test cases.</div></div><div class="stat"><strong>3</strong><span>Test cases</span></div><div class="stat"><strong>6</strong><span>Completed calls</span></div><div class="stat"><strong>1</strong><span>Correctness failure</span></div></section>
<section id="results"><div class="section-title"><div><h2>Review the results</h2><p>Each case pairs the results of Prompt A and Prompt B.</p></div><span class="section-note">Human review grades</span></div><div class="cases">''' + ''.join(cards) + '''</div>
<div class="explainer"><span class="info" aria-hidden="true">i</span><div><strong>About this evaluation</strong><p>This page shows historical results from a three-question test. Unreviewed fields have no human grade. Timings are rounded to the nearest millisecond, and retrieval time is shared within each pair.</p></div></div></section>
<footer><span>EvalForge · Evaluation workspace</span><span>Read-only portfolio demo · <a href="https://github.com/sayyedmohdalsaf06-afk/EvalForge">GitHub repository</a></span></footer>
</main></body></html>
''')
