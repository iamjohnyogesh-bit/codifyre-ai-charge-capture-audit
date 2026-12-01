"""Self-contained HTML dashboard (dark default, light toggle) for the charge capture audit."""

import html


def esc(s):
    return html.escape("" if s is None else str(s))


def money(v):
    return f"${v:,.2f}"


CSS = """
:root{--bg:#0d1117;--card:#161b22;--fg:#e6edf3;--mut:#8b949e;--acc:#58a6ff;--bad:#f85149;--warn:#d29922;--ok:#3fb950;--bd:#30363d}
body.light{--bg:#f6f8fa;--card:#fff;--fg:#1f2328;--mut:#59636e;--acc:#0969da;--bad:#cf222e;--warn:#9a6700;--ok:#1a7f37;--bd:#d0d7de}
*{box-sizing:border-box}body{margin:0;font:14px system-ui,sans-serif;background:var(--bg);color:var(--fg)}
header{display:flex;justify-content:space-between;align-items:center;padding:18px 28px;border-bottom:1px solid var(--bd)}
h1{font-size:18px;margin:0}h2{font-size:13px;margin:0 0 12px;color:var(--mut);text-transform:uppercase;letter-spacing:.05em}
button{background:var(--card);color:var(--fg);border:1px solid var(--bd);border-radius:6px;padding:6px 12px;cursor:pointer}
main{padding:24px 28px;display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(380px,1fr))}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:18px}.wide{grid-column:1/-1}
.kpis{grid-column:1/-1;display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.kpi b{display:block;font-size:24px;margin-top:4px}.muted{color:var(--mut)}
.col{display:flex;align-items:flex-end;gap:14px;height:190px;padding-top:10px}
.col div{flex:1;text-align:center;display:flex;flex-direction:column;justify-content:flex-end;height:100%}
.col i{display:block;border-radius:4px 4px 0 0;background:var(--acc)}.col .o i{background:var(--warn)}.col .r i{background:var(--bad)}
.col small{color:var(--mut)}
table{width:100%;border-collapse:collapse}td,th{padding:6px 6px;border-bottom:1px solid var(--bd);text-align:left;white-space:nowrap}
td.n,th.n{text-align:right}.bad{color:var(--bad)}.warn{color:var(--warn)}
.scroll{overflow-x:auto}footer{padding:18px 28px;color:var(--mut)}
"""


EXTRA = """
.pill{padding:2px 8px;border-radius:10px;font-size:12px;border:1px solid var(--bd)}
.sev-high{color:var(--bad)}.sev-medium{color:var(--warn)}.sev-low{color:var(--mut)}
.bar{display:flex;align-items:center;gap:10px;margin:6px 0}.bar span{width:170px;color:var(--mut)}
.bar div{flex:1;background:var(--bd);border-radius:4px;height:14px;overflow:hidden}.bar i{display:block;height:100%;background:var(--acc)}
.bar b{width:34px;text-align:right}
"""

JS = """
const b=document.body,t=document.getElementById('theme-toggle');
function get(){try{return localStorage.getItem('codifyre-theme')}catch(e){return null}}
function put(v){try{localStorage.setItem('codifyre-theme',v)}catch(e){}}
function lbl(){t.textContent=b.classList.contains('light')?'\\u263E Dark':'\\u2600 Light'}
if(get()==='light')b.classList.add('light');
lbl();
t.addEventListener('click',function(){b.classList.toggle('light');put(b.classList.contains('light')?'light':'dark');lbl()});
"""



def render(res, limit=40):
    s = res["summary"]
    kpis = [("Encounters", s["encounters"]), ("Flagged", s["encounters_flagged"]),
            ("Clean rate", "n/a" if s["clean_rate"] is None else f"{s['clean_rate']}%"), ("Findings", s["findings"]),
            ("Revenue at risk", money(s["revenue_at_risk"])), ("Overbilling", money(s["overbilling_exposure"]))]
    kpi_html = "".join(f"<div class='card kpi'><span class='muted'>{esc(k)}</span><b>{esc(v)}</b></div>" for k, v in kpis)
    top = max(s["by_type"].values(), default=1) or 1
    bars = "".join(f"<div class='bar'><span>{esc(k.replace('_', ' '))}</span><div><i style='width:{100 * v // top}%'></i></div><b>{v}</b></div>"
                   for k, v in sorted(s["by_type"].items(), key=lambda kv: -kv[1]))
    prow = "".join(f"<tr><td>{esc(p['provider'])}</td><td class='n'>{p['encounters']}</td><td class='n'>{p['findings']}</td>"
                   f"<td class='n'>{p['findings_per_100'] if p['findings_per_100'] is not None else ''}</td><td class='n'>{money(p['at_risk'])}</td></tr>"
                   for p in res["providers"])
    frow = "".join(f"<tr><td><span class='pill sev-{esc(f['severity'])}'>{esc(f['severity'])}</span></td><td>{esc(f['type'].replace('_', ' '))}</td>"
                   f"<td>{esc(f['encounter_id'])}</td><td>{esc(f['dos'])}</td><td>{esc(f['provider'])}</td><td>{esc(f['cpt'])}</td>"
                   f"<td class='n'>{money(f['amount'])}</td><td>{esc(f['detail'])}</td></tr>" for f in res["findings"][:limit])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Codifyre AI - Charge Capture Audit</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>{CSS}{EXTRA}</style></head><body>
<header><h1>Codifyre AI &middot; Charge Capture Audit</h1><button id="theme-toggle" type="button">Light</button></header>
<main><section class="kpis">{kpi_html}</section>
<section class="card"><h2>Findings by type</h2>{bars}</section>
<section class="card"><h2>By provider</h2><table><tr><th>Provider</th><th class="n">Enc.</th><th class="n">Findings</th><th class="n">Per 100</th><th class="n">At risk</th></tr>{prow}</table></section>
<section class="card wide"><h2>Top findings ({min(limit, len(res['findings']))} of {len(res['findings'])})</h2><div class="scroll"><table><tr><th>Severity</th><th>Type</th><th>Encounter</th><th>DOS</th><th>Provider</th><th>CPT</th><th class="n">Amount</th><th>Detail</th></tr>{frow}</table></div></section>
</main><footer>Generated by Codifyre AI Charge Capture Audit. Synthetic sample data.</footer>
<script>{JS}</script></body></html>"""
