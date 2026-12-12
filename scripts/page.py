"""Write a static, self-contained results page from results.json.

The page uses the same palette as the GenesisSlicer site and follows the
visitor's light or dark mode. No scripts, no external files except the PNGs
next to it.
"""
import html

REPO = "https://github.com/vasmehan/genesisslicer"
SITE = "https://vasmehan.github.io/genesisslicer/site/"

CSS = r"""
:root{--bg:#f7f7f5;--bg-alt:#efeee9;--surface:#fff;--ink:#16181d;--ink-2:#4a4f5a;--ink-3:#737885;--line:#dcdbd4;
--accent:#e0561b;--accent-ink:#b8400c;--accent-soft:#fbe6dc;--grid:#3d4350;--warn:#9a6a00;--warn-soft:#f7ecc9;--info:#2457c5;
--radius:14px;--shadow:0 1px 2px rgba(0,0,0,.04),0 8px 28px rgba(0,0,0,.06);
--font:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#111317;--bg-alt:#171a1f;--surface:#1c2026;--ink:#eceef2;--ink-2:#b4b9c4;--ink-3:#8a909c;
--line:#2c313a;--accent:#ff7a3d;--accent-ink:#ff9a68;--accent-soft:#3a2218;--grid:#9aa1ae;--warn:#e6b74a;--warn-soft:#3a3018;--info:#7ea6ff;--shadow:none}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 var(--font);-webkit-font-smoothing:antialiased}
a{color:var(--accent-ink);text-underline-offset:3px}a:hover{color:var(--accent)}
.wrap{max-width:1080px;margin:0 auto;padding:0 22px}
.top{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 85%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:58px;gap:16px}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;color:var(--ink);text-decoration:none;letter-spacing:-.01em}
.top nav{display:flex;gap:18px;font-size:14px}.top nav a{color:var(--ink-2);text-decoration:none}.top nav a:hover{color:var(--accent)}
.hero{position:relative;overflow:hidden;padding:72px 0 44px}
.hero:before{content:"";position:absolute;inset:-40% -10% auto auto;width:720px;height:720px;
background:repeating-linear-gradient(115deg,transparent 0 13px,color-mix(in srgb,var(--accent) 16%,transparent) 13px 15px);
-webkit-mask:radial-gradient(closest-side,#000,transparent);mask:radial-gradient(closest-side,#000,transparent);pointer-events:none}
.eyebrow{display:inline-flex;gap:8px;align-items:center;color:var(--accent-ink);font-weight:650;letter-spacing:.08em;text-transform:uppercase;font-size:12.5px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 4px var(--accent-soft)}
h1{font-size:clamp(36px,6vw,60px);line-height:1.04;letter-spacing:-.03em;margin:14px 0 16px;max-width:15ch}
h1 em{font-style:normal;color:var(--accent)}
.lead{font-size:19px;color:var(--ink-2);max-width:60ch;margin:0}
.notice{margin:28px 0 0;display:flex;gap:14px;align-items:flex-start;background:var(--warn-soft);border:1px solid color-mix(in srgb,var(--warn) 35%,transparent);
border-radius:var(--radius);padding:14px 18px;max-width:780px;font-size:15px}
.notice b{color:var(--warn)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:36px 0 0}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:18px 18px 16px;box-shadow:var(--shadow)}
.kpi .n{font-size:38px;font-weight:750;letter-spacing:-.03em;line-height:1}.kpi .n small{font-size:18px;font-weight:650;color:var(--ink-3)}
.kpi .l{color:var(--ink-3);font-size:13.5px;margin-top:8px}.kpi.hot .n{color:var(--accent)}
section{padding:40px 0}h2{font-size:28px;letter-spacing:-.02em;margin:0 0 8px}.sub{color:var(--ink-2);margin:0 0 22px;max-width:70ch}
.chart{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:22px 22px 14px;box-shadow:var(--shadow)}
.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:13.5px;color:var(--ink-2);margin-bottom:10px}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:6px}
.row{display:grid;grid-template-columns:130px 1fr 70px;gap:14px;align-items:center;padding:9px 0;border-top:1px solid var(--line)}
.row:first-of-type{border-top:0}.row .name{font-weight:600;font-size:14.5px}
.bars{display:grid;gap:5px}.bar{height:12px;border-radius:6px;background:var(--bg-alt);position:relative;overflow:hidden}
.bar i{position:absolute;inset:0 auto 0 0;border-radius:6px}.bar.g i{background:var(--grid)}.bar.s i{background:var(--accent)}
.bar span{position:absolute;right:6px;top:-2px;font-size:11px;color:var(--ink-3)}
.gain{font-weight:750;color:var(--accent-ink);text-align:right;font-variant-numeric:tabular-nums}
.parts{display:grid;gap:26px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:18px;overflow:hidden;box-shadow:var(--shadow)}
.card header{display:flex;justify-content:space-between;gap:20px;align-items:flex-start;padding:22px 24px 6px;flex-wrap:wrap}
.card h3{margin:0;font-size:22px;letter-spacing:-.01em}.card .desc{color:var(--ink-2);margin:4px 0 0;font-size:15px;max-width:60ch}
.chips{display:flex;gap:8px;flex-wrap:wrap}.chip{font-size:12.5px;border:1px solid var(--line);border-radius:999px;padding:4px 10px;color:var(--ink-2);white-space:nowrap}
.chip b{color:var(--ink)}.chip.hot{border-color:color-mix(in srgb,var(--accent) 45%,transparent);background:var(--accent-soft);color:var(--accent-ink)}
.chip.hot b{color:var(--accent-ink)}
.viewer{padding:8px 24px 22px}.viewer input{position:absolute;opacity:0;pointer-events:none}
.tabs{display:inline-flex;background:var(--bg-alt);border-radius:999px;padding:4px;gap:2px;margin:10px 0 14px}
.tabs label{cursor:pointer;font-size:13.5px;font-weight:600;padding:6px 14px;border-radius:999px;color:var(--ink-2);user-select:none}
.plate{background:#fff;border-radius:12px;border:1px solid var(--line);padding:10px;display:grid}
.plate img{grid-area:1/1;width:100%;height:auto;opacity:0;transition:opacity .25s ease;display:block}
.v1:checked~.tabs .l1,.v2:checked~.tabs .l2,.v3:checked~.tabs .l3{background:var(--surface);color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.12)}
.v1:checked~.plate .i1,.v2:checked~.plate .i2,.v3:checked~.plate .i3{opacity:1}
.v1:focus-visible~.tabs .l1,.v2:focus-visible~.tabs .l2,.v3:focus-visible~.tabs .l3{outline:2px solid var(--accent)}
.cap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink-3);margin-top:10px}
.scale{display:inline-flex;align-items:center;gap:8px}.scale i{width:120px;height:9px;border-radius:5px;background:linear-gradient(90deg,#f4f1ea,#f6c9a8,#e0561b,#7a2406)}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;counter-reset:s}
.step{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:18px}
.step:before{counter-increment:s;content:counter(s);display:inline-grid;place-items:center;width:28px;height:28px;border-radius:50%;
background:var(--accent-soft);color:var(--accent-ink);font-weight:750;font-size:14px;margin-bottom:10px}
.step h4{margin:0 0 6px;font-size:16px}.step p{margin:0;color:var(--ink-2);font-size:14.5px}
table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:9px 8px;border-bottom:1px solid var(--line);text-align:right}th:first-child,td:first-child{text-align:left}th{color:var(--ink-3);font-weight:600}
.next{background:linear-gradient(135deg,var(--accent-soft),transparent 70%);border:1px solid var(--line);border-radius:18px;padding:26px}
.btn{display:inline-block;background:var(--accent);color:#fff;text-decoration:none;font-weight:650;padding:10px 18px;border-radius:999px;margin:6px 8px 0 0}
.btn:hover{color:#fff;filter:brightness(1.08)}.btn.ghost{background:transparent;color:var(--ink);border:1px solid var(--line)}
footer{padding:36px 0 60px;color:var(--ink-3);font-size:13.5px;border-top:1px solid var(--line);margin-top:30px}
code{font-family:var(--mono);font-size:.9em;background:var(--bg-alt);padding:1px 5px;border-radius:5px}
@media (max-width:820px){.kpis{grid-template-columns:repeat(2,1fr)}.steps{grid-template-columns:1fr 1fr}.top nav a.opt{display:none}}
@media (max-width:520px){.steps{grid-template-columns:1fr}.row{grid-template-columns:96px 1fr 58px}.hero{padding-top:48px}}
"""

LOGO = ('<svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true"><rect x="2" y="2" width="28" height="28" rx="8" fill="#e0561b"/>'
        '<path d="M8 22c5-1 7-4 9-8s4-6 8-7M8 16c3-.5 5-2 6-4M14 25c4-1 7-3 9-7" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round"/></svg>')


def write_page(meta, path):
    e = html.escape
    parts = meta["parts"]
    gains = [p["stress_alignment_pct"] - p["grid_alignment_pct"] for p in parts]
    avg_gain = sum(gains) / len(gains)
    max_len_diff = max(abs(p["length_diff_pct"]) for p in parts)
    best = max(parts, key=lambda p: p["stress_alignment_pct"] - p["grid_alignment_pct"])

    rows = []
    for p, g in zip(parts, gains):
        rows.append(f"""<div class="row"><div class="name">{e(p['name'])}</div><div class="bars">
<div class="bar g" title="Grid"><i style="width:{p['grid_alignment_pct']}%"></i><span>{p['grid_alignment_pct']:.0f}%</span></div>
<div class="bar s" title="Stress lines"><i style="width:{p['stress_alignment_pct']}%"></i><span>{p['stress_alignment_pct']:.0f}%</span></div>
</div><div class="gain">+{g:.0f}</div></div>""")

    cards = []
    for i, (p, g) in enumerate(zip(parts, gains)):
        k = e(p["key"])
        cards.append(f"""<article class="card" id="{k}"><header><div><h3>{e(p['name'])}</h3>
<p class="desc">{e(p['description'])} Load: {e(p['load'])}.</p></div>
<div class="chips"><span class="chip hot">Along the load <b>{p['grid_alignment_pct']:.0f}% → {p['stress_alignment_pct']:.0f}%</b></span>
<span class="chip">Same plastic <b>{p['length_diff_pct']:+.1f}%</b></span><span class="chip">Peak stress <b>{p['peak_stress_mpa']} MPa</b></span>
<span class="chip">Deflection <b>{p['max_displacement_mm']} mm</b></span></div></header>
<div class="viewer">
<input type="radio" name="v{i}" id="{k}-1" class="v1"><input type="radio" name="v{i}" id="{k}-2" class="v2"><input type="radio" name="v{i}" id="{k}-3" class="v3" checked>
<div class="tabs" role="tablist"><label for="{k}-1" class="l1">Stress field</label><label for="{k}-2" class="l2">Grid infill</label><label for="{k}-3" class="l3">Stress-line infill</label></div>
<div class="plate"><img class="i1" src="{e(p['stress_png'])}" alt="Stress in the {e(p['name'])}, with short marks along the main stress direction" loading="lazy">
<img class="i2" src="{e(p['grid_png'])}" alt="Grid infill in the {e(p['name'])}" loading="lazy">
<img class="i3" src="{e(p['lines_png'])}" alt="Stress-line infill in the {e(p['name'])}" loading="lazy"></div>
<div class="cap"><span class="scale">low <i></i> high stress (up to {p['peak_stress_mpa']} MPa)</span>
<span>Blue: held or loaded areas · {p['grid_lines']} grid lines vs {p['stress_lines']} stress lines · <a href="{REPO}/blob/main/parts/{k}.stl">3D model (STL)</a></span></div>
</div></article>""")

    table = "".join(
        f"<tr><td>{e(p['name'])}</td><td>{p['volume_cm3']}</td><td>{p['grid_length_mm']}</td><td>{p['stress_length_mm']}</td>"
        f"<td>{p['stress_line_spacing_mm']}</td><td>{p['peak_stress_mpa']}</td><td>{p['max_displacement_mm']}</td></tr>" for p in parts)
    m = meta["material"]
    inf = meta["infill"]

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GenesisSlicer · Simulation results, round {meta['round']}</title>
<meta name="description" content="First simulation round of GenesisSlicer: five test parts, stress fields, and infill that follows the stress lines, compared with a normal grid at the same amount of plastic.">
<meta name="author" content="Vasilije Mehandzic">
<meta property="og:title" content="GenesisSlicer · Simulation results, round {meta['round']}">
<meta property="og:description" content="Infill that follows the load: +{avg_gain:.0f} points more infill along the load than a grid, with the same plastic. Simulation only.">
<style>{CSS}</style></head><body>
<header class="top"><div class="wrap"><a class="brand" href="{SITE}">{LOGO}<span>GenesisSlicer</span></a>
<nav><a href="#chart">Results</a><a href="#parts" class="opt">Parts</a><a href="#method" class="opt">Method</a><a href="{REPO}">Code</a><a href="{SITE}">Project</a></nav></div></header>
<main>
<div class="hero"><div class="wrap">
<span class="eyebrow"><span class="dot"></span>Round {meta['round']} · simulation · {meta['date']}</span>
<h1>Infill that follows <em>the load</em></h1>
<p class="lead">We simulated five test parts and laid infill along the paths the force actually takes through each one.
With exactly the same amount of plastic as a normal grid, far more of the infill now runs the way the part is loaded.</p>
<div class="notice"><span>⚠</span><div><b>Simulation only. Nothing printed or measured yet.</b>
“Along the load” is a geometric indicator from a 2D model, not strength. A strength claim comes only after printed parts are broken on a test rig, failures included.</div></div>
<div class="kpis">
<div class="kpi hot"><div class="n">+{avg_gain:.0f}<small> pts</small></div><div class="l">more infill along the load, average of five parts</div></div>
<div class="kpi"><div class="n">±{max_len_diff:.0f}<small>%</small></div><div class="l">same plastic: total line length matched to the grid</div></div>
<div class="kpi"><div class="n">{len(parts)}</div><div class="l">test parts, each with its own load case</div></div>
<div class="kpi"><div class="n">0</div><div class="l">parts printed so far. That is the next step.</div></div>
</div></div></div>

<section id="chart"><div class="wrap">
<h2>How much of the infill runs along the load</h2>
<p class="sub">For every short piece of infill we compare its direction with the stress at that spot, weighted by how hard that spot is loaded.
100% would mean every line lies exactly along the main stress. A ±45° grid lands near 50% almost everywhere, because it ignores the load.
The biggest change is in the {e(best['name'].lower())}, where the force bends around a curve.</p>
<div class="chart"><div class="legend"><span><i class="sw" style="background:var(--grid)"></i>Grid infill (what slicers do now)</span>
<span><i class="sw" style="background:var(--accent)"></i>Stress-line infill (our prototype)</span><span style="margin-left:auto">change, points</span></div>
{''.join(rows)}</div></div></section>

<section id="parts"><div class="wrap">
<h2>The five parts</h2>
<p class="sub">Switch between the stress field, the grid and the stress lines. Orange means more stress. The short dark marks show which way the force runs.</p>
<div class="parts">{''.join(cards)}</div></div></section>

<section id="method"><div class="wrap">
<h2>How we got these numbers</h2>
<p class="sub">Everything here is made by one script, <code>scripts/run_all.py</code>, in about a minute on a laptop. Anyone can run it and get the same pictures.</p>
<div class="steps">
<div class="step"><h4>Part and load</h4><p>Each part is drawn in code with where it is held and where the force pushes, then saved as an STL.</p></div>
<div class="step"><h4>Stress field</h4><p>A finite-element model (2D, linear elastic, {e(m['name'])}, E = {m['E']:.0f} MPa) gives the stress and its direction everywhere.</p></div>
<div class="step"><h4>Two infills</h4><p>A ±45° grid at {inf['grid_spacing_mm']} mm, and evenly spaced lines that follow both main stress directions.</p></div>
<div class="step"><h4>Same plastic</h4><p>We tune the stress-line spacing until its total length matches the grid within 2%, so neither side gets more material.</p></div>
</div>
<div class="chart" style="margin-top:18px;overflow-x:auto"><table><thead><tr><th>Part</th><th>Volume, cm³</th><th>Grid length, mm</th><th>Stress-line length, mm</th>
<th>Line spacing, mm</th><th>Peak stress, MPa</th><th>Deflection, mm</th></tr></thead><tbody>{table}</tbody></table>
<p class="sub" style="font-size:13px;margin:12px 0 0">Peak stress is the 99th percentile of von Mises stress at a 100 N load (500 N for the tensile bar), which ignores single spikes at corners and supports.
Raw numbers: <a href="results.json">results.json</a>.</p></div>
</div></section>

<section><div class="wrap"><div class="next">
<h2>What comes next</h2>
<p class="sub" style="margin-bottom:10px">Print each part both ways on the same printer, with the same filament and the same weight, then break them on a test rig and publish every force curve and fracture photo.
The goal is at least 20% more breaking force than OrcaSlicer at equal mass, with no more than 15% extra print time.
Until that happens, these pictures are a promising direction, not a result.</p>
<a class="btn" href="{SITE}">Follow the project</a><a class="btn ghost" href="{REPO}">See the code</a>
</div></div></section>
</main>
<footer><div class="wrap">GenesisSlicer · open research by Vasilije Mehandzic · simulation round {meta['round']}, {meta['date']} ·
made by <code>scripts/run_all.py</code> in <a href="{REPO}">github.com/vasmehan/genesisslicer</a></div></footer>
</body></html>"""
    path.write_text(page)
