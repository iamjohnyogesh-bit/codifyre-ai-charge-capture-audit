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

/* ---- Codifyre AI · craft pass ---------------------------------------------
   Light-first craft layer. Off-white canvas, flat white surfaces with no
   border and no shadow (separation is the surface step alone), one accent,
   Geist type with tracking that tightens as size grows, a 4/8/16/24/32/48
   spacing rhythm, pill controls, tabular numerals, visible focus.
   Codifyre name, logo and data stay as they are; only the craft changes.
   Appended after each dashboard's own CSS so it wins on equal specificity.
   -------------------------------------------------------------------------- */
:root{
  color-scheme:light;
  --canvas:#f6f6f4; --surface:#ffffff; --fill:#f0f0ee;
  --text:#0e0e0e; --secondary:#6b6b6b; --border:#e4e4e2;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.18);
  --ok:#1a7f37; --warn:#9a6700; --bad:#c02b1d;
  /* aliases: the dashboard CSS and markup already speak these names */
  --bg:var(--canvas); --panel:var(--surface); --panel2:var(--fill); --panel-2:var(--fill);
  --card:var(--surface); --fg:var(--text); --mut:var(--secondary); --bd:var(--border);
  --acc:var(--text); --good:var(--ok); --track:var(--fill);
  --border-subtle:var(--border); --muted:var(--secondary);
  --high:#c02b1d; --medium:#9a6700; --low:#6b6b6b;
  --brand:var(--accent); --brand-2:var(--accent);
  --radius-card:24px; --radius-pill:999px; --radius-sm:12px;
  --space-1:4px; --space-2:8px; --space-3:16px; --space-4:24px; --space-5:32px; --space-6:48px;
  --shadow:none;
  --font-sans:"Geist",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
body.dark{
  color-scheme:dark;
  --canvas:#0e0e0e; --surface:#161616; --fill:#1e1e1c;
  --text:#f6f6f4; --secondary:#9b9b96; --border:#2a2a28;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.2);
  --ok:#5fbf7a; --warn:#e0b341; --bad:#f2726a;
  --high:#f2726a; --medium:#e0b341; --low:#9b9b96;
  --shadow:none;
}
html,body{background:var(--canvas);}
body{
  font-family:var(--font-sans); font-size:16px; line-height:24px; letter-spacing:-.16px;
  color:var(--text); -webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;
  transition:background-color .2s ease,color .2s ease;
}
.wrap{max-width:1200px; margin:0 auto; padding:0 20px 96px;}
/* top bar: one hairline, generous air */
.topbar{display:flex; align-items:center; gap:12px; padding:28px 0 24px; border-bottom:1px solid var(--border); margin-bottom:48px;}
.brand{gap:12px;}
.logo{width:36px; height:36px; border-radius:12px; background:var(--accent); color:var(--accent-ink);
  font-size:16px; font-weight:600; letter-spacing:-.03em; box-shadow:none;}
.brand-name{font-size:16px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
.brand-sub{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px;}
/* controls: pill, quiet hover, visible focus */
.toggle,.btn,button.toggle{
  border:1px solid var(--border); background:var(--surface); color:var(--text);
  border-radius:var(--radius-pill); padding:8px 16px; font-size:14px; line-height:20px;
  font-weight:500; letter-spacing:-.14px; font-family:inherit; cursor:pointer;
  transition:background-color .18s ease,border-color .18s ease,color .18s ease;
}
.toggle:hover,.btn:hover{background:var(--fill); border-color:var(--border);}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px; border-radius:12px;}
/* display and section type: weight 500, tracking tightens with size */
h1{font-size:clamp(2rem,4.4vw,3.25rem); line-height:1.05; font-weight:500; letter-spacing:-.04em; margin:0 0 12px;}
.sub{color:var(--secondary); font-size:16px; line-height:24px; letter-spacing:-.16px; margin:0 0 32px; font-variant-numeric:tabular-nums;}
section{margin-bottom:48px;}
section>h2,section h2{font-size:1.5rem; line-height:1.15; font-weight:500; letter-spacing:-.03em;
  text-transform:none; color:var(--text); margin:0 0 20px;}
h3{font-size:17px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
a{color:inherit; text-decoration:underline; text-underline-offset:3px; text-decoration-thickness:1px;
  text-decoration-color:var(--border);}
a:hover{text-decoration-color:var(--text);}
/* stat cards: flat white on off-white, no border, no shadow */
.grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin-bottom:48px;}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
.card,.panel,.group,.issue,.day,.stat{
  background:var(--surface); border:none; border-radius:var(--radius-card); box-shadow:none;
}
.card{padding:24px 24px 22px;}
.card .k{font-size:11px; line-height:16px; font-weight:600; text-transform:uppercase; letter-spacing:.09em; color:var(--secondary);}
.card .v{font-size:2rem; line-height:1.1; font-weight:500; letter-spacing:-.03em; margin:12px 0 4px; font-variant-numeric:tabular-nums;}
.card .n{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px; overflow-wrap:anywhere;}
/* panels */
.panel{overflow:hidden; margin-bottom:16px;}
.panel h3{margin:0; padding:20px 24px; background:transparent; border-bottom:1px solid var(--border);
  display:flex; gap:12px; align-items:center; flex-wrap:wrap;}
.panel h3 .muted{color:var(--secondary); font-weight:400; font-size:13px; line-height:20px; letter-spacing:-.13px;}
/* tables: hairline rows, tabular figures, no vertical rules */
table{width:100%; border-collapse:collapse; font-size:14px; line-height:22px;}
th,td{text-align:left; padding:12px 24px; border-bottom:1px solid var(--border); white-space:nowrap;
  font-variant-numeric:tabular-nums;}
th{background:transparent; color:var(--secondary); font-size:11px; line-height:16px; font-weight:600;
  text-transform:uppercase; letter-spacing:.09em; border-bottom:1px solid var(--border);}
tbody tr{transition:background-color .15s ease;}
tbody tr:hover td{background:var(--fill);}
tbody tr:last-child td{border-bottom:none;}
.mono,code,pre{font-family:var(--font-mono);}
td.mono{font-size:13px; letter-spacing:-.1px;}
.note{padding:12px 24px; color:var(--secondary); font-size:13px; line-height:20px; letter-spacing:-.13px;
  border-top:1px solid var(--border);}
.panel>.note:first-child{border-top:none;}
.sample{border-top:1px solid var(--border);}
/* pills */
.tag,.badge,.chip{display:inline-flex; align-items:center; height:22px; padding:0 10px;
  border-radius:var(--radius-pill); border:none; background:var(--fill); color:var(--text);
  font-size:11px; line-height:16px; font-weight:500; letter-spacing:.02em; text-transform:none;}
.tag.pk{background:var(--accent); color:var(--accent-ink); font-weight:600; letter-spacing:.04em;}
.badge.high{background:rgba(192,43,29,.12); color:var(--high);}
.badge.medium{background:rgba(154,103,0,.12); color:var(--medium);}
.badge.low{background:var(--fill); color:var(--secondary);}
.chip{background:var(--fill); color:var(--text);}
.null{color:var(--secondary); font-style:normal;}
.scroll{overflow-x:auto;}
.track,.bar,.meter{border-radius:var(--radius-pill); background:var(--fill); overflow:hidden;}
.track>i,.bar>i,.meter>i{border-radius:var(--radius-pill);}
footer{border-top:1px solid var(--border); color:var(--secondary); font-size:13px; line-height:20px;
  letter-spacing:-.13px; padding-top:24px; margin-top:8px;}
.empty,.empty-state{color:var(--secondary); padding:24px;}
@media (max-width:640px){
  .wrap{padding:0 16px 64px;}
  .topbar{padding:20px 0 16px; margin-bottom:32px;}
  .grid{grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin-bottom:32px;}
  .card{padding:20px; border-radius:20px;}
  .card .v{font-size:1.65rem; margin:8px 0 2px;}
  .panel{border-radius:20px;}
  .panel h3{padding:16px;}
  th,td{padding:10px 16px;}
  .note{padding:10px 16px;}
  section{margin-bottom:32px;}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important; animation:none !important;}}

/* ---- craft bridge: this dashboard's own layout, wearing the craft tokens --- */
body{padding:0; background:var(--canvas);}
header{max-width:1200px; margin:0 auto 48px; padding:28px 20px 24px; border-bottom:1px solid var(--border);
  display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;}
main{max-width:1200px; margin:0 auto; padding:0 20px 96px;}
h1{font-size:clamp(1.75rem,3.6vw,2.5rem); font-weight:500; letter-spacing:-.04em; margin:0;}
h1 span{color:var(--secondary);}
h2{font-size:1.125rem; line-height:1.3; font-weight:500; letter-spacing:-.02em; text-transform:none;
  color:var(--text); margin:0 0 16px;}
section{background:var(--surface); border:none; border-radius:24px; padding:24px; margin-bottom:16px;}
.card{background:var(--surface); border:none; border-radius:24px; padding:24px; box-shadow:none;}
.card .label,.card .k{font-size:11px; line-height:16px; font-weight:600; text-transform:uppercase;
  letter-spacing:.09em; color:var(--secondary);}
.card .value,.kpi b{display:block; font-size:2rem; line-height:1.1; font-weight:500; letter-spacing:-.03em;
  margin-top:12px; font-variant-numeric:tabular-nums;}
.card .sub,.card .n{font-size:13px; line-height:20px; color:var(--secondary); margin-top:4px;}
button,.theme-btn{border:1px solid var(--border); background:var(--surface); color:var(--text);
  border-radius:var(--radius-pill); padding:8px 16px; font-family:var(--font-sans); font-size:14px;
  line-height:20px; font-weight:500; letter-spacing:-.14px; cursor:pointer;}
button:hover,.theme-btn:hover{background:var(--fill); border-color:var(--border); color:var(--text);}
th,td{padding:12px 16px;}
th{font-size:11px; text-transform:uppercase; letter-spacing:.09em; color:var(--secondary); font-weight:600;
  background:transparent; border-bottom:1px solid var(--border);}
td{border-bottom:1px solid var(--border);}
.bar-track,.track{background:var(--fill); border-radius:var(--radius-pill); height:8px; overflow:hidden;}
.bar-fill{background:var(--text); border-radius:var(--radius-pill); height:100%;}
.bar-fill.err{background:var(--bad);}
.bar-row{font-size:13px; letter-spacing:-.13px;}
.col i{background:var(--text); border-radius:6px 6px 0 0;}
.col .o i{background:var(--warn);}
.col .r i{background:var(--bad);}
.col small{color:var(--secondary);}
.tag,.badge{border-radius:var(--radius-pill); padding:2px 10px; font-size:11px; font-weight:500; text-transform:none;}
.muted,.date{color:var(--secondary);}
.expr{background:var(--fill); border-radius:16px;}
footer{max-width:1200px; margin:0 auto; padding:24px 20px 64px; border-top:1px solid var(--border);
  color:var(--secondary); font-size:13px; line-height:20px; text-align:left;}
@media (max-width:640px){
  header{padding:20px 16px 16px; margin-bottom:32px;}
  main{padding:0 16px 64px;}
  section,.card{border-radius:20px; padding:20px;}
  footer{padding:20px 16px 48px;}
}

/* page head: the reference puts a big display line under the top bar */
.spacer{flex:1;}
.pagehead{grid-column:1/-1; margin:0 0 16px;}
.pagehead h1{margin:0 0 8px;}
.pagehead .sub{margin:0;}
header .brand .logo{width:36px;height:36px;}

/* logo chip and grid alignment */
.logo{flex:0 0 auto; display:flex; align-items:center; justify-content:center; width:36px; height:36px;}
main{align-items:start;}
.brand{align-items:center;}

/* top bar, logo chip, grid and bar rows */
.brand{display:flex; align-items:center; gap:12px;}
.logo{display:flex; align-items:center; justify-content:center; flex:0 0 auto; width:36px; height:36px; line-height:1;}
main{align-items:start;}
.bar-row{grid-template-columns:minmax(160px,240px) 1fr 100px;}
.bar-row .name{white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}

/* charts: let the column labels sit above the bars without colliding */
.col{height:auto; min-height:180px; padding-top:8px;}
.col div{height:auto;}
.col small{display:block; font-size:12px; line-height:16px; color:var(--secondary); margin:2px 0;}

.bar{background:transparent; border-radius:0; overflow:visible;}
.bar span{width:190px; font-size:13px; color:var(--secondary);}
.bar div{flex:1; height:8px; background:var(--fill); border-radius:var(--radius-pill); overflow:hidden;}
.bar div i{display:block; height:100%; background:var(--text); border-radius:var(--radius-pill);}
.bar b{font-weight:500; font-size:13px; color:var(--secondary); min-width:44px; text-align:right;}

/* phones: one column, no horizontal overflow */
@media (max-width:640px){ main{grid-template-columns:1fr;} }
.col{gap:24px;}
.col i{border-radius:8px 8px 0 0;}

/* grid items shrink so wide tables scroll inside their card instead of widening the page */
main>*{min-width:0;}
section{min-width:0;}
.scroll{max-width:100%;}
@media (max-width:640px){
  th,td{white-space:normal; padding:10px 12px;}
  .card,.panel,section{border-radius:18px;}
}
"""


EXTRA = """
.pill{padding:2px 8px;border-radius:10px;font-size:12px;border:1px solid var(--bd)}
.sev-high{color:var(--bad)}.sev-medium{color:var(--warn)}.sev-low{color:var(--mut)}
.bar{display:flex;align-items:center;gap:10px;margin:6px 0}.bar span{width:170px;color:var(--mut)}
.bar div{flex:1;background:var(--bd);border-radius:4px;height:14px;overflow:hidden}.bar i{display:block;height:100%;background:var(--acc)}
.bar b{width:34px;text-align:right}
"""

JS = """
(function(){var KEY='codifyre-charge-capture-theme';var btn=document.getElementById('theme-toggle');
if(!btn)return;
try{if(window.localStorage.getItem(KEY)==='dark'){document.body.classList.add('dark');}}catch(e){}
function label(){btn.textContent=document.body.classList.contains('dark')?'Light mode':'Dark mode';}
label();
btn.addEventListener('click',function(){var dark=document.body.classList.toggle('dark');
try{window.localStorage.setItem(KEY,dark?'dark':'light');}catch(e){}label();});})();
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
<header><div class="brand"><div class="logo">C</div><div><div class="brand-name">Codifyre AI</div><div class="brand-sub">Charge Capture Audit</div></div></div><div class="spacer"></div><button class="toggle" id="theme-toggle" type="button">Dark mode</button></header>
<main><div class="pagehead"><h1>Charge capture audit</h1></div><section class="kpis">{kpi_html}</section>
<section class="card"><h2>Findings by type</h2>{bars}</section>
<section class="card"><h2>By provider</h2><table><tr><th>Provider</th><th class="n">Enc.</th><th class="n">Findings</th><th class="n">Per 100</th><th class="n">At risk</th></tr>{prow}</table></section>
<section class="card wide"><h2>Top findings ({min(limit, len(res['findings']))} of {len(res['findings'])})</h2><div class="scroll"><table><tr><th>Severity</th><th>Type</th><th>Encounter</th><th>DOS</th><th>Provider</th><th>CPT</th><th class="n">Amount</th><th>Detail</th></tr>{frow}</table></div></section>
</main><footer>Generated by Codifyre AI Charge Capture Audit. Synthetic sample data.</footer>
<script>{JS}</script></body></html>"""
