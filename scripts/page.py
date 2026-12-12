"""Write a static, self-contained results page from results.json.

The page uses the same palette as the GenesisSlicer site and follows the
visitor's light or dark mode. No scripts, no external files except the PNGs
next to it.
"""
import html

REPO = "https://github.com/vasmehan/genesisslicer"
SITE = "https://genesisslicer.com/"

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
.log td,.log th{text-align:left;vertical-align:top}.log td.num{text-align:right;white-space:nowrap}
.pill{display:inline-block;font-size:12px;font-weight:650;border-radius:999px;padding:2px 9px}.pill.ok{background:#dcf1e4;color:#1f7a3f}.pill.no{background:#f8dcda;color:#b3261e}
.help{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}.help .step:last-child:nth-child(odd){grid-column:1/-1}.help .step:before{content:none}.help .tag{font-size:12px;font-weight:650;color:var(--accent-ink);text-transform:uppercase;letter-spacing:.06em}
.help h4{font-size:17px;margin:4px 0 6px}.keynote{margin-top:14px;border-left:3px solid var(--accent);padding:6px 0 6px 14px;color:var(--ink-2);font-size:14.5px}
.pool-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.live{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#1f8a4c;vertical-align:middle;margin-left:8px}
.live span{width:9px;height:9px;border-radius:50%;background:#2fbf6b;box-shadow:0 0 0 0 rgba(47,191,107,.6);animation:pulse 1.8s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 10px rgba(47,191,107,0)}100%{box-shadow:0 0 0 0 rgba(47,191,107,0)}}
.thanks{background:linear-gradient(120deg,#e0561b,#f08a24 35%,#8a3ffc 75%,#2457c5);color:#fff;border-radius:18px;padding:22px 24px;margin:6px 0 18px;box-shadow:var(--shadow)}
.thanks .big{font-size:24px;font-weight:800;letter-spacing:-.01em;margin-bottom:4px}
.pool-grid{display:grid;grid-template-columns:1.15fr 1fr;gap:16px;margin-bottom:16px}
h3.mini{font-size:16px;margin:0 0 10px}
.jobboard{display:grid;gap:6px;align-items:center}.jb-h{font-size:12px;color:var(--ink-3);text-align:center}.jb-p{font-size:13px;font-weight:700}
.tile{position:relative;border-radius:9px;height:42px;display:grid;place-items:center;font-size:13px;font-weight:750;transition:transform .15s}
.tile:hover{transform:scale(1.07)}.tile.open{background:var(--bg-alt);color:var(--ink-3);font-weight:500;border:1px dashed var(--line)}
.tile.odd{background:repeating-linear-gradient(45deg,var(--bg-alt) 0 6px,transparent 6px 12px);color:var(--ink-3);font-size:11.5px;border:1px solid var(--line)}
.tile small{position:absolute;left:4px;top:2px;font-size:9.5px;font-weight:600;opacity:.8}
.tile i{position:absolute;right:4px;bottom:4px;width:7px;height:7px;border-radius:50%;border:1.5px solid #fff}
.av{position:relative;display:inline-grid;place-items:center;border-radius:50%;color:#fff;flex:none;overflow:hidden;font-size:13px}
.av img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.leader{display:flex;align-items:center;gap:12px;padding:10px 0;border-top:1px solid var(--line)}.leader:first-of-type{border-top:0}
.leader .rank{font-size:24px;width:30px;text-align:center}.leader .who{flex:1;min-width:0}
.leader .score{text-align:center;min-width:56px}.leader .score b{display:block;font-size:20px}.leader .score span{font-size:11.5px;color:var(--ink-3)}
.badges{display:flex;gap:5px;flex-wrap:wrap;margin-top:4px}.badge{font-size:11px;font-weight:700;border-radius:999px;padding:2px 8px}
.b1{background:#fde7d9;color:#b8400c}.b2{background:#dfe7fa;color:#2457c5}.b3{background:#dcf1e4;color:#1f7a3f}.b4{background:#efe3ff;color:#6b2fd1}
.feed{list-style:none;margin:0;padding:0;max-height:430px;overflow:auto}.feed li{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-top:1px solid var(--line);font-size:14px}
.feed li:first-child{border-top:0}.feed .gain{display:inline-block;margin-left:4px;font-weight:750;color:#1f8a4c}.feed time{display:block;font-size:12px;color:var(--ink-3)}
.term{border-radius:14px;overflow:hidden;background:#0f1218;box-shadow:var(--shadow);border:1px solid #232833}
.term-bar{display:flex;align-items:center;gap:7px;padding:9px 12px;background:#1a1f29}.term-bar i{width:11px;height:11px;border-radius:50%;background:#ff5f57}
.term-bar i:nth-child(2){background:#febc2e}.term-bar i:nth-child(3){background:#28c840}.term-bar span{margin-left:8px;color:#8a909c;font-size:12.5px}
.term pre{margin:0;padding:16px 18px;color:#d7dde8;font:13px/1.6 var(--mono);overflow-x:auto;white-space:pre}
@media (max-width:820px){.pool-grid{grid-template-columns:1fr}.help{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,1fr)}.steps{grid-template-columns:1fr 1fr}.top nav a.opt{display:none}}
@media (max-width:520px){.steps{grid-template-columns:1fr}.row{grid-template-columns:96px 1fr 58px}.hero{padding-top:48px}}
"""

LOGO = ('<svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true"><rect x="2" y="2" width="28" height="28" rx="8" fill="#e0561b"/>'
        '<path d="M8 22c5-1 7-4 9-8s4-6 8-7M8 16c3-.5 5-2 6-4M14 25c4-1 7-3 9-7" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round"/></svg>')


def _compute(folder):
    import json
    e = html.escape
    runs = json.loads((folder / "runs.json").read_text()) if (folder / "runs.json").exists() else []
    mc = json.loads((folder / "mesh_check.json").read_text()) if (folder / "mesh_check.json").exists() else None
    rows = []
    for r in runs:
        cost = "$0" if r.get("cost_usd") == 0 else ("not counted" if r.get("cost_usd") is None else f"${r['cost_usd']:.2f}")
        where = e(r.get("where") or "")
        if r.get("run_url"):
            where = f'<a href="{e(r["run_url"])}">{where}</a>'
        commit = f' · <a href="{REPO}/commit/{e(r["commit"])}"><code>{e(r["commit"])}</code></a>' if r.get("commit") else ""
        rows.append(f"<tr><td class='num'>{e(r['when'])}</td><td><b>{e(r['what'])}</b><br><span class='muted'>{e(r['result'])}</span></td>"
                    f"<td>{where}{commit}</td><td class='num'>{r['seconds']:.0f} s</td><td class='num'>{r.get('ai_tokens') or 0:,}</td><td class='num'>{cost}</td></tr>")
    mc_html = ""
    if mc:
        pill = "<span class='pill ok'>Passed</span>" if mc["passed"] else "<span class='pill no'>Did not pass</span>"
        mrows = "".join(
            f"<tr><td>{e(p['name'])}</td><td class='num'>{p['coarse']['elements']:,} → {p['fine']['elements']:,}</td>"
            f"<td class='num'>+{p['coarse']['gain_pts']:.1f}</td><td class='num'>+{p['fine']['gain_pts']:.1f}</td><td class='num'>{p['gain_change_pts']:+.1f}</td></tr>"
            for p in mc["parts"])
        mc_html = f"""<h3 style="margin:26px 0 6px">Latest test: does the result depend on the mesh? {pill}</h3>
<p class="sub">We ran every part again on a mesh with about 2.7 times more triangles. If the gain came from a coarse mesh, it would move a lot.
Rule: the gain may change by at most 3 points on every part. Largest change: {mc['worst_change_pts']:.1f} points.</p>
<div class="chart" style="overflow-x:auto"><table><thead><tr><th>Part</th><th>Triangles</th><th>Gain, coarse</th><th>Gain, fine</th><th>Change</th></tr></thead><tbody>{mrows}</tbody></table></div>"""
    return f"""<section id="compute"><div class="wrap">
<h2>Compute log</h2>
<p class="sub">Every run is recorded here: what ran, where, how long it took, how many AI tokens it used and what it cost.
Simulations run for free on GitHub's servers. AI tokens are spent only when an AI agent writes or changes code, and each such run is logged with its token count.</p>
<div class="chart" style="overflow-x:auto"><table class="log"><thead><tr><th>When</th><th>What ran and what came out</th><th>Where</th><th class="num">Time</th><th class="num">AI tokens</th><th class="num">Cost</th></tr></thead>
<tbody>{''.join(rows) or '<tr><td colspan=6>No runs yet.</td></tr>'}</tbody></table></div>
{mc_html}
</div></section>"""


PART_COLORS = {"cantilever": "#e0561b", "beam": "#2457c5", "l_bracket": "#1f8a4c", "hook": "#c48a00", "tensile": "#8a3ffc"}
TEST_NAME = "genesisslicer-test"


def _hue(name):
    import hashlib
    return int(hashlib.md5(name.encode()).hexdigest()[:4], 16) % 360


def _avatar(name, size=40):
    import re
    e = html.escape
    h = _hue(name)
    initials = "GS" if name == TEST_NAME else (name[:2].upper() or "?")
    style = f"width:{size}px;height:{size}px;background:linear-gradient(135deg,hsl({h} 85% 58%),hsl({(h + 40) % 360} 85% 48%))"
    img = ""
    if name != TEST_NAME and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37})", name):
        img = f'<img src="https://github.com/{e(name)}.png?size={size * 2}" alt="" loading="lazy" onerror="this.remove()">'
    return f'<span class="av" style="{style}"><b>{e(initials)}</b>{img}</span>'


def _display(name):
    return "GenesisSlicer test run" if name == TEST_NAME else name


TERMINAL = """$ python pool/run.py --name genesisslicer-test --count 3
GenesisSlicer compute pool
Batch sweep1: 22 of 25 jobs done so far
Contributor: genesisslicer-test · running 3 job(s) on this computer

[1/3] cantilever  40% infill ...   1.9 s   grid 51.8% -> stress lines 67.0%   (+15.2 points, same plastic +1.9%)
[2/3] l_bracket   30% infill ...   1.3 s   grid 56.0% -> stress lines 71.9%   (+15.9 points, same plastic +0.6%)
[3/3] hook        20% infill ...   9.8 s   grid 49.0% -> stress lines 84.3%   (+35.3 points, same plastic -0.8%)

Done: 3 job(s) in 13 s. Results are in pool/results/.
Send them as a pull request. They are checked again automatically, then you appear on the results page.
Thank you for computing for GenesisSlicer!"""


def _tilt(jid):
    t = jid.split("-")
    if len(t) < 4 or t[3] == "t0":
        return ""
    return f", load {'+' if t[3].startswith('tp') else '-'}{t[3][2:]}°"


def _pool(folder):
    import json
    e = html.escape
    f = folder / "pool.json"
    if not f.exists():
        return ""
    P = json.loads(f.read_text())
    pct = 100 * P["done"] / max(P["total"], 1)
    parts = []
    for j in P["jobs"]:
        if j["part"] not in parts:
            parts.append(j["part"])
    dens = sorted({j["infill_pct"] for j in P["jobs"]})

    # job board for the current batch: one tile per part and density, all load directions together
    tiles = ['<div class="jb-h"></div>'] + [f'<div class="jb-h">{d}%</div>' for d in dens]
    for part in parts:
        tiles.append(f'<div class="jb-p" style="color:{PART_COLORS.get(part, "inherit")}">{e(part.replace("_", "-"))}</div>')
        for d in dens:
            js = [x for x in P["jobs"] if x["part"] == part and x["infill_pct"] == d]
            res = [x["result"] for x in js if x["result"]]
            ok = [r for r in res if r["mass_matched"]]
            if not res:
                tiles.append(f'<div class="tile open" title="{len(js)} open job(s): {e(part)} at {d}% infill">0/{len(js)}</div>')
            elif not ok:
                tiles.append(f'<div class="tile odd" title="{len(res)} of {len(js)} done, plastic not matched yet">{len(res)}/{len(js)}</div>')
            else:
                g = sum(r["gain_pts"] for r in ok) / len(ok)
                light = max(30, 88 - g * 1.2)
                who = ok[-1].get("contributor") or "anonymous"
                tiles.append(f'<div class="tile done" style="background:hsl(18 90% {light:.0f}%);color:{"#fff" if light < 60 else "#5a2306"}" '
                             f'title="{e(part)} at {d}% infill: {len(res)} of {len(js)} done, average +{g:.1f} points">+{g:.0f}'
                             f'<small>{len(res)}/{len(js)}</small><i style="background:hsl({_hue(who)} 80% 50%)"></i></div>')
    board = f'<div class="jobboard" style="grid-template-columns:96px repeat({len(dens)},minmax(34px,1fr))">{"".join(tiles)}</div>'

    # leaderboard
    medals = ["🥇", "🥈", "🥉"]
    leaders = []
    for i, b in enumerate(P.get("leaderboard", [])[:10]):
        badges = ["<span class='badge b1'>First results</span>"] if i == 0 else []
        if b["jobs"] >= 10:
            badges.append("<span class='badge b2'>10+ jobs</span>")
        if len(b["parts"]) >= 5:
            badges.append("<span class='badge b3'>All five parts</span>")
        if b.get("checks"):
            badges.append("<span class='badge b4'>Checker</span>")
        leaders.append(f"""<div class="leader"><div class="rank">{medals[i] if i < 3 else i + 1}</div>{_avatar(b['name'], 46)}
<div class="who"><b>{e(_display(b['name']))}</b><div class="badges">{''.join(badges)}</div></div>
<div class="score"><b>{b['jobs']}</b><span>jobs</span></div><div class="score"><b>{b.get('checks', 0)}</b><span>checks</span></div>
<div class="score"><b>{b['seconds'] / 60:.1f}</b><span>CPU min</span></div></div>""")

    # activity feed
    feed = []
    for it in P.get("feed", [])[:12]:
        who = it.get("contributor") or "anonymous"
        t = it["job"].split("-")
        part, d = t[1], t[2]
        if it.get("kind") == "check":
            verb, tail = "checked", ('<span class="gain">same numbers ✓</span>' if it["matches"] else '<span class="muted">different numbers, looking into it</span>')
        else:
            verb = "computed"
            tail = (f'<span class="gain">+{it["gain_pts"]:.1f} points</span>' if it["mass_matched"]
                    else '<span class="muted">plastic not matched, rerun needed</span>')
        feed.append(f"""<li>{_avatar(who, 34)}<div><b>{e(_display(who))}</b> {verb} <b style="color:{PART_COLORS.get(part, 'inherit')}">{e(part.replace('_', '-'))}</b> at {int(d)}% infill{e(_tilt(it['job']))}
{tail}<time datetime="{e(it.get('finished_utc') or '')}">{e((it.get('finished_utc') or '').replace('T', ' ').replace('Z', ' UTC'))}</time></div></li>""")

    # chart: gain against infill density; current batch if it has results, else the latest batch that does
    src = next((b for b in P.get("batches", []) if any(j["result"] and j["result"]["mass_matched"] for j in b["jobs"])), None)
    chart, chart_note = "", ""
    if src:
        sd = sorted({j["infill_pct"] for j in src["jobs"]})
        acc = {}
        for j in src["jobs"]:
            r = j["result"]
            if r and r["mass_matched"]:
                acc.setdefault(j["part"], {}).setdefault(j["infill_pct"], []).append(r["gain_pts"])
        pts = {p: [(x, round(sum(v) / len(v), 1)) for x, v in sorted(dv.items())] for p, dv in acc.items()}
        W, H, L, R, T, B = 640, 300, 46, 110, 16, 40
        ymax = max([g for v in pts.values() for _, g in v] + [10])
        ymax = 10 * (int(ymax / 10) + 1)
        X = lambda x: L + (x - sd[0]) / max(sd[-1] - sd[0], 1) * (W - L - R)
        Y = lambda y: T + (1 - y / ymax) * (H - T - B)
        g = []
        for y in range(0, ymax + 1, 10):
            g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(y):.1f}" y2="{Y(y):.1f}" stroke="var(--line)"/>'
                     f'<text x="{L-8}" y="{Y(y)+4:.1f}" text-anchor="end" font-size="11" fill="var(--ink-3)">+{y}</text>')
        for x in sd:
            g.append(f'<text x="{X(x):.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="var(--ink-3)">{x}%</text>')
        g.append(f'<text x="{(L+W-R)/2:.0f}" y="{H-4}" text-anchor="middle" font-size="11.5" fill="var(--ink-2)">infill density</text>')
        for part, v in pts.items():
            c = PART_COLORS.get(part, "#737885")
            dpath = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(v))
            g.append(f'<path d="{dpath}" fill="none" stroke="{c}" stroke-width="2.4" stroke-linejoin="round"/>')
            g += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3.6" fill="{c}"><title>{e(part)}, {x}% infill: +{y} points</title></circle>' for x, y in v]
            lx, ly = v[-1]
            g.append(f'<text x="{X(lx)+8:.1f}" y="{Y(ly)+4:.1f}" font-size="12" font-weight="650" fill="{c}">{e(part.replace("_", "-"))}</text>')
        chart = f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Gain in points along the load against infill density, per part">{"".join(g)}</svg>'
        chart_note = f"From batch {e(src['batch'])}" + (" (average over load directions)" if src["batch"] != "sweep1" else "") + ". "

    names = [_display(b["name"]) for b in P.get("leaderboard", [])]
    thanks = ", ".join(e(n) for n in names[:12]) + (f" and {len(names) - 12} more" if len(names) > 12 else "") or "the first volunteer"
    older = [b for b in P.get("batches", []) if b["batch"] != P["batch"] and not b.get("heavy")]
    older_txt = " · ".join(f"batch {e(b['batch'])}: {b['done']} of {b['total']} done" for b in older)
    odd = sum(1 for j in P["jobs"] if j["result"] and not j["result"]["mass_matched"])
    newest = (P.get("feed") or [{}])[0].get("finished_utc") or ""
    return f"""<section id="pool" data-newest="{e(newest)}"><div class="wrap">
<div class="pool-head"><h2>Compute pool <span class="live"><span></span>live</span></h2>
<button class="btn ghost" type="button" onclick="gsConfetti()">🎉 Celebrate</button></div>
<p class="sub">Volunteers take jobs from the pool, run them on their own computers for free, and send the results back.
Every result is run again automatically before it counts. When all jobs are taken, the runner re-checks other people's results, so there is always work.</p>
<div class="thanks"><div class="big">🎉 Thank you, {thanks}!</div>
<div><b>Batch {e(P['batch'])}:</b> {e(P['title'])}</div>
<div>{P['done']} of {P['total']} jobs done · {P.get('checks', 0)} checks · {P['cpu_seconds']/60:.1f} CPU minutes in all · 0 AI tokens · $0{(' · ' + older_txt) if older_txt else ''}</div>
<div class="bar" style="height:12px;margin-top:12px;background:rgba(255,255,255,.35)"><i style="width:{max(pct, 1):.1f}%;background:#fff"></i></div>
{f'<div style="margin-top:10px">🧭 <b>Simulation phase:</b> {P["phase_done"]} of {P["phase_total"]} jobs done. New batches open by themselves from a fixed plan when jobs run low. After that come real prints and breaking tests.</div>' if P.get("phase_total") else ''}
{f'<div style="margin-top:10px">🔁 <b>Starting over, honestly:</b> {P["unverified"]} earlier results are set aside because about 1 in 5 came out different on another computer. The jobs are open again with code that gives every computer the same numbers, and only results that a rerun confirms are shown.</div>' if P.get("unverified") else ''}
{''.join(f'<div style="margin-top:10px">🧠 <b>Big-memory batch {e(h["batch"])}:</b> {h["done"]} of {h["total"]} done, for computers with lots of memory (jobs need up to {h["ram_gb_max"]} GB). Add <code>--heavy</code> to the run command.' + (f' {h["waiting_for_second_computer"]} wait for a second big computer to confirm them.' if h["waiting_for_second_computer"] else '') + '</div>' for h in P.get("heavy", []))}</div>

<h3 class="mini" style="margin-top:22px">Every result, as it comes in</h3>
<p style="margin:0 0 6px"><a href="../gallery/"><b>Open the full gallery →</b></a> every picture, with filters by part, infill, load angle and walls.</p>
<div data-gallery data-pool="pool.json" data-thumbs="thumbs/" data-cards="12"><p class="muted">The live gallery needs JavaScript; the lists below show the same results.</p></div>

<div data-runbox style="margin-bottom:18px"><p>Run jobs yourself: see <a href="{REPO}/tree/main/pool">pool/README</a>.</p></div>

<div class="pool-grid">
<div class="chart"><h3 class="mini">Job board</h3><p class="muted" style="margin:0 0 10px">Each tile is one part at one infill density, with {len(P['jobs']) // max(len(parts) * len(dens), 1)} jobs inside (load directions, walls or mesh sizes). The darker the orange, the more of the infill runs along the load. The small number is jobs done.</p>{board}
{f'<p class="muted" style="margin:10px 0 0">{odd} job(s) ended up with different amounts of plastic in the two infills (more than {P["mass_tolerance_pct"]}%). They don\'t count until they are fixed and run again.</p>' if odd else ''}</div>
<div class="chart"><h3 class="mini">Leaderboard</h3>{''.join(leaders) or '<p class="muted">Be the first!</p>'}</div>
</div>

<div class="pool-grid">
<div class="chart"><h3 class="mini">Latest results</h3><ul class="feed">{''.join(feed) or '<li>No results yet.</li>'}</ul></div>
<div class="chart"><h3 class="mini">More infill along the load than a grid, by infill density</h3>{chart or '<p class="muted">The chart appears with the first results.</p>'}
<p class="muted" style="margin:6px 0 0">{chart_note}Points, same plastic in both infills. Simulation only, nothing printed yet.</p></div>
</div>

<div class="pool-grid">
<div class="chart"><h3 class="mini">What one result means</h3><p style="margin:0 0 8px">One job takes one part, one infill density and one load direction. It computes where the stress runs, fills the part two ways with the same plastic (a grid, and lines along the stress) and measures how much of each runs along the load. The hook at 20% infill:</p>
<div class="term"><pre>grid infill along the load      49.0 %
stress lines along the load     84.3 %
difference                     +35.3 points
plastic, lines vs grid          -0.8 %   (same within 2.5 %)
time on a laptop                10.7 s</pre></div>
<p class="muted" style="margin:8px 0 0">Geometry from a 2D model, not breaking force. Simulation only. Nothing printed or measured yet.</p></div>
<div class="chart"><h3 class="mini">How we stop fake results</h3><ul style="margin:0;padding-left:18px;display:grid;gap:7px">
<li><b>Run again before it counts:</b> each pull request with results starts an automatic check that runs every job again on GitHub's computers.</li>
<li><b>Numbers must match:</b> every metric within a small tolerance, or the pull request fails.</li>
<li><b>Results only:</b> a pool pull request may only add result files.</li>
<li><b>Settings can't change:</b> the job in the file must be exactly the job in the list.</li>
<li><b>Hash check:</b> each file carries a fingerprint of its numbers.</li>
<li><b>Second computers:</b> checks by other volunteers confirm results twice.</li>
<li><b>Flagged, not hidden:</b> jobs with unequal plastic are shown but not counted.</li></ul></div>
</div>

<h3 class="mini" style="margin-top:26px">This is what it looks like on your computer</h3>
<div class="term"><div class="term-bar"><i></i><i></i><i></i><span>Terminal</span></div><pre>{e(TERMINAL)}</pre></div>
<p style="margin-top:14px"><a class="btn" href="{REPO}/tree/main/pool">Join the pool</a> <a class="btn ghost" href="{REPO}/issues/1">Live activity</a></p>
</div></section>"""


def _help():
    return f"""<section id="help"><div class="wrap">
<h2>How you can help</h2>
<p class="sub">The fastest help is compute, printers and careful eyes. Every contribution shows up on this page.</p>
<div class="help">
<div class="step"><span class="tag">Run compute</span><h4>Join the compute pool</h4><p>Download the repository, run <code>python pool/run.py --name YOUR_NAME</code>, and send the result files as a pull request. GitHub runs your jobs again automatically and only counts results that match. Free, no account or key needed.</p></div>
<div class="step"><span class="tag">Bring your own AI</span><h4>Use your own Claude or other AI account</h4><p>Let your own AI agent, on your own computer, try a new infill idea in this code. Send the code and results as a pull request with the tokens you used. We rerun it here; only results that reproduce are counted, and your tokens are credited in the log.</p></div>
<div class="step"><span class="tag">Review</span><h4>Check our work</h4><p>Read the code and the numbers, and open an issue when something looks wrong. Finding a mistake helps as much as new code.</p></div>
<div class="step"><span class="tag">Print and test</span><h4>Print test parts on your printer</h4><p>Testers print both versions of a part with the same filament and send weight, time, photos and, if they can, breaking force. Filament is reimbursed.</p></div>
</div>
<p class="muted" style="margin-top:14px">If you would rather support the project with money, a small, fully public budget is described in the <a href="https://genesisslicer.com/plan/plan.html">plan</a>.</p>
<p class="keynote"><b>Never share an API key.</b> This site cannot keep a key secret, and AI providers do not allow sharing keys. Your key stays on your computer; only code and results come to us.
Details in <a href="{REPO}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>.</p>
</div></section>"""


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
    compute_html = _pool(path.parent) + _compute(path.parent)
    help_html = _help()

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GenesisSlicer · Simulation results, round {meta['round']}</title>
<meta name="description" content="First simulation round of GenesisSlicer: five test parts, stress fields, and infill that follows the stress lines, compared with a normal grid at the same amount of plastic.">
<meta name="author" content="Vasilije Mehandzic">
<meta property="og:title" content="GenesisSlicer · Simulation results, round {meta['round']}">
<meta property="og:description" content="Infill that follows the load: +{avg_gain:.0f} points more infill along the load than a grid, with the same plastic. Simulation only.">
<style>{CSS}</style></head><body>
<header class="top"><div class="wrap"><a class="brand" href="{SITE}">{LOGO}<span>GenesisSlicer</span></a>
<nav><a href="#chart">Results</a><a href="#parts" class="opt">Parts</a><a href="#pool" class="opt">Pool</a><a href="#compute" class="opt">Compute log</a><a href="#help">Help</a><a href="../gallery/">Gallery</a><a href="{REPO}">Code</a><a href="{SITE}">Project</a></nav></div></header>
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
<div class="step"><h4>Same plastic</h4><p>We tune the stress-line spacing until its total length matches the grid, so neither side gets more material. In round 1 all five parts match within 2%. In the pool, a job that misses by more than 2.5% is flagged and not counted.</p></div>
</div>
<div class="chart" style="margin-top:18px;overflow-x:auto"><table><thead><tr><th>Part</th><th>Volume, cm³</th><th>Grid length, mm</th><th>Stress-line length, mm</th>
<th>Line spacing, mm</th><th>Peak stress, MPa</th><th>Deflection, mm</th></tr></thead><tbody>{table}</tbody></table>
<p class="sub" style="font-size:13px;margin:12px 0 0">Peak stress is the 99th percentile of von Mises stress at a 100 N load (500 N for the tensile bar), which ignores single spikes at corners and supports.
Raw numbers: <a href="results.json">results.json</a>.</p></div>
</div></section>

{compute_html}
{help_html}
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
<script>
function gsConfetti(){{var c=document.createElement("canvas");c.style.cssText="position:fixed;inset:0;pointer-events:none;z-index:99";document.body.appendChild(c);
var x=c.getContext("2d"),W=c.width=innerWidth,H=c.height=innerHeight,cols=["#e0561b","#f08a24","#8a3ffc","#2457c5","#2fbf6b","#ffd23f"],P=[];
for(var i=0;i<160;i++)P.push({{x:W/2+(Math.random()-.5)*W*.4,y:H*.35,vx:(Math.random()-.5)*12,vy:-Math.random()*12-4,s:4+Math.random()*6,c:cols[i%6],r:Math.random()*6,vr:(Math.random()-.5)*.3}});
var t=0;(function f(){{x.clearRect(0,0,W,H);P.forEach(function(p){{p.vy+=.35;p.x+=p.vx;p.y+=p.vy;p.r+=p.vr;x.save();x.translate(p.x,p.y);x.rotate(p.r);x.fillStyle=p.c;x.fillRect(-p.s/2,-p.s/4,p.s,p.s/2);x.restore()}});
if(++t<160)requestAnimationFrame(f);else c.remove()}})()}}
(function(){{var s=document.getElementById("pool");if(!s)return;var n=Date.parse(s.dataset.newest||"");
if(n&&Date.now()-n<48*3600e3&&!matchMedia("(prefers-reduced-motion: reduce)").matches)setTimeout(gsConfetti,600)}})();
</script>
<script src="../site/assets/pool-live.js" data-pool="pool.json" defer></script>
<script src="../site/assets/runbox.js" defer></script>
<script src="../site/assets/pool-gallery.js" defer></script>
</body></html>"""
    path.write_text(page)
