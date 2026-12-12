/* GenesisSlicer live strip: shows who is computing right now.
   Reads public comments on issue #1 (posted by the pool runner with --announce),
   falls back to results/pool.json. No keys, no tracking. */
(function () {
  var REPO = "vasmehan/genesisslicer", ISSUE = 1;
  var me = document.currentScript;
  var poolUrl = (me && me.dataset.pool) || "../results/pool.json";
  var poolPage = (me && me.dataset.page) || (poolUrl.indexOf("../") === 0 ? "../results/#pool" : "#pool");
  var COLORS = ["#e0561b", "#2457c5", "#1f8a4c", "#c48a00", "#8a3ffc", "#d6336c"];
  var PARTS = { cantilever: "#ffb38a", beam: "#9fbcff", l_bracket: "#8fe0b0", hook: "#ffd56b", tensile: "#d2b3ff" };

  var css = document.createElement("style");
  css.textContent =
    "#gs-live{position:fixed;left:0;right:0;bottom:0;z-index:50;display:flex;align-items:center;gap:12px;height:40px;padding:0 12px;" +
    "background:linear-gradient(90deg,#1a1033,#11203f 40%,#0f2a22);color:#fff;font:13.5px/1 system-ui,-apple-system,Segoe UI,sans-serif;" +
    "box-shadow:0 -6px 24px rgba(0,0,0,.18)}" +
    "#gs-live .tag{flex:none;display:flex;align-items:center;gap:7px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;font-size:11.5px;" +
    "padding:6px 10px;border-radius:999px;background:linear-gradient(90deg,#e0561b,#8a3ffc)}" +
    "#gs-live .dot{width:8px;height:8px;border-radius:50%;background:#7dffb0;box-shadow:0 0 0 0 rgba(125,255,176,.7);animation:gsp 1.6s infinite}" +
    "#gs-live .dot.idle{background:#c9cbd3;animation:none}" +
    "@keyframes gsp{70%{box-shadow:0 0 0 9px rgba(125,255,176,0)}100%{box-shadow:0 0 0 0 rgba(125,255,176,0)}}" +
    "#gs-live .vp{flex:1;overflow:hidden;white-space:nowrap;mask-image:linear-gradient(90deg,transparent,#000 3%,#000 97%,transparent)}" +
    "#gs-live .tr{display:inline-block;padding-left:100%;animation:gsm var(--d,40s) linear infinite}" +
    "#gs-live:hover .tr{animation-play-state:paused}" +
    "@keyframes gsm{to{transform:translateX(-100%)}}" +
    "#gs-live .it{display:inline-flex;align-items:center;gap:6px;margin-right:34px}" +
    "#gs-live .nm{font-weight:800}#gs-live .pt{font-weight:700}#gs-live .gn{color:#7dffb0;font-weight:800}#gs-live .tm{color:#aab0c0;font-size:12px}" +
    "#gs-live a.go{flex:none;color:#fff;font-weight:700;text-decoration:none;padding:6px 12px;border-radius:999px;border:1px solid rgba(255,255,255,.35)}" +
    "#gs-live a.go:hover{background:rgba(255,255,255,.12)}" +
    "#gs-live button{flex:none;background:none;border:0;color:#aab0c0;font-size:18px;cursor:pointer;padding:0 4px}" +
    "body.gs-live-on{padding-bottom:40px}" +
    "@media (prefers-reduced-motion: reduce){#gs-live .tr{animation:none;padding-left:0}#gs-live .dot{animation:none}}" +
    "@media (max-width:640px){#gs-live a.go{display:none}}";
  document.head.appendChild(css);

  function el(tag, cls, text, color) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    if (color) n.style.color = color;
    return n;
  }
  function hue(s) { var h = 0; for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return COLORS[h % COLORS.length]; }
  function nice(name) { return name === "genesisslicer-test" ? "GenesisSlicer test run" : name; }
  function ago(t) {
    var s = Math.max(0, (Date.now() - t) / 1000);
    if (s < 90) return "just now";
    if (s < 3600) return Math.round(s / 60) + " min ago";
    if (s < 86400) return Math.round(s / 3600) + " h ago";
    return Math.round(s / 86400) + " days ago";
  }
  function job(id) {
    var m = /^[a-z0-9]+-([a-z_]+)-(\d+)(?:-t(p|m)?(\d+))?(?:-[a-z0-9]+)*$/.exec(id || "");
    return m ? { part: m[1], pct: m[2], tilt: m[4] && m[4] !== "0" ? (m[3] === "m" ? "-" : "+") + m[4] : "" } : null;
  }

  var bar = el("div"); bar.id = "gs-live"; bar.setAttribute("role", "status"); bar.setAttribute("aria-live", "polite");
  var tag = el("span", "tag"); var dot = el("span", "dot idle"); var lab = el("span", null, "Pool");
  tag.appendChild(dot); tag.appendChild(lab);
  var vp = el("div", "vp"); var tr = el("div", "tr"); vp.appendChild(tr);
  var go = el("a", "go", "Compute with us"); go.href = poolPage;
  var x = el("button", null, "×"); x.title = "Hide"; x.setAttribute("aria-label", "Hide the live strip");
  x.onclick = function () { bar.remove(); document.body.classList.remove("gs-live-on"); try { sessionStorage.setItem("gs-live-off", "1"); } catch (e) {} };
  bar.appendChild(tag); bar.appendChild(vp); bar.appendChild(go); bar.appendChild(x);

  function item(who, verb, j, gain, t) {
    var it = el("span", "it");
    it.appendChild(el("span", "nm", nice(who), hue(who)));
    it.appendChild(el("span", null, verb));
    if (j) {
      it.appendChild(el("span", "pt", j.part.replace("_", "-"), PARTS[j.part]));
      it.appendChild(el("span", null, "at " + j.pct + "% infill" + (j.tilt ? ", load " + j.tilt + "°" : "")));
    }
    if (gain != null) it.appendChild(el("span", "gn", "+" + gain.toFixed(1) + " points 🎉"));
    if (t) it.appendChild(el("span", "tm", ago(t)));
    return it;
  }

  function render(running, done, total, finished, sent) {
    while (tr.firstChild) tr.removeChild(tr.firstChild);
    var n = 0;
    (sent || []).forEach(function (p) {
      var it = el("span", "it");
      it.appendChild(el("span", "nm", nice(p.who), hue(p.who)));
      it.appendChild(el("span", null, "sent"));
      it.appendChild(el("span", "gn", p.what));
      it.appendChild(el("span", null, "· being checked"));
      if (p.t) it.appendChild(el("span", "tm", ago(p.t)));
      tr.appendChild(it); n++;
    });
    running.forEach(function (r) { tr.appendChild(item(r.who, "is computing", job(r.job), null, null)); n++; });
    done.slice(0, 12).forEach(function (d) { tr.appendChild(item(d.who, "finished", job(d.job), d.gain, d.t)); n++; });
    if (total) {
      var s = el("span", "it");
      s.appendChild(el("span", "gn", finished + " of " + total + " jobs done"));
      s.appendChild(el("span", null, "· thank you to everyone who computes for free ❤"));
      tr.appendChild(s); n++;
    }
    if (!n) tr.appendChild(el("span", "it", "Nobody is computing right now. Be the first: it takes one command."));
    dot.className = running.length ? "dot" : "dot idle";
    lab.textContent = running.length ? running.length + " computing now" : "Pool";
    tr.style.setProperty("--d", Math.max(25, n * 7) + "s");
  }

  function fromPool(P) {
    var done = (P.feed || []).filter(function (f) { return f.kind !== "check" && f.mass_matched; }).map(function (f) {
      return { who: f.contributor || "anonymous", job: f.job, gain: f.gain_pts, t: Date.parse(f.finished_utc) || null };
    });
    return { done: done, total: P.total, finished: P.done };
  }

  function fromIssue(list) {
    var starts = {}, done = [];
    list.forEach(function (c) {
      if (!c.issue_url || !/\/issues\/1$/.test(c.issue_url)) return;
      var m = /<!-- pool:(start|done) ([a-z0-9_-]+) -->/.exec(c.body || "");
      if (!m) return;
      var who = (c.user && c.user.login) || "someone", t = Date.parse(c.created_at), key = who + " " + m[2];
      if (m[1] === "start") { if (!starts[key] || starts[key].t < t) starts[key] = { who: who, job: m[2], t: t }; }
      else {
        var g = /([+-]\d+(?:\.\d+)?) points/.exec(c.body || "");
        done.push({ who: who, job: m[2], gain: g ? parseFloat(g[1]) : null, t: t });
        if (starts[key] && starts[key].t <= t) delete starts[key];
      }
    });
    var now = Date.now(), running = [];
    Object.keys(starts).forEach(function (k) { if (now - starts[k].t < 15 * 60e3) running.push(starts[k]); });
    done.sort(function (a, b) { return b.t - a.t; });
    return { running: running, done: done };
  }

  var pool = null, sent = [];
  function refreshPRs() {
    return fetch("https://api.github.com/repos/" + REPO + "/pulls?state=open&per_page=30", { headers: { Accept: "application/vnd.github+json" } })
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (list) {
        sent = (list || []).map(function (p) {
          var m = /^Pool results from ([A-Za-z0-9-]+): (\d+) result\(s\), (\d+) check\(s\)$/.exec(p.title || "");
          if (!m || !p.user || p.user.login.toLowerCase() !== m[1].toLowerCase()) return null;
          var what = m[2] + " result" + (m[2] === "1" ? "" : "s") + (m[3] !== "0" ? " and " + m[3] + " check" + (m[3] === "1" ? "" : "s") : "");
          return { who: p.user.login, what: what, t: Date.parse(p.updated_at) };
        }).filter(Boolean);
      })
      .catch(function () {});
  }
  function refresh() {
    var since = new Date(Date.now() - 3 * 86400e3).toISOString();
    var api = "https://api.github.com/repos/" + REPO + "/issues/" + ISSUE + "/comments?per_page=100&since=" + since;
    fetch(api, { headers: { Accept: "application/vnd.github+json" } })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (list) {
        var a = fromIssue(list || []);
        var b = pool ? fromPool(pool) : { done: [], total: 0, finished: 0 };
        var seen = {}, done = [];
        a.done.concat(b.done).forEach(function (d) { var k = d.who + d.job; if (!seen[k]) { seen[k] = 1; done.push(d); } });
        done.sort(function (p, q) { return (q.t || 0) - (p.t || 0); });
        render(a.running, done, b.total, b.finished, sent);
      })
      .catch(function () { var b = pool ? fromPool(pool) : { done: [], total: 0, finished: 0 }; render([], b.done, b.total, b.finished, sent); });
  }

  function start() {
    try { if (sessionStorage.getItem("gs-live-off")) return; } catch (e) {}
    document.body.appendChild(bar);
    document.body.classList.add("gs-live-on");
    render([], [], 0, 0);
    fetch(poolUrl).then(function (r) { return r.ok ? r.json() : null; }).then(function (P) { pool = P; return refreshPRs(); }).then(refresh, refresh);
    /* unauthenticated GitHub API: 60 requests an hour per visitor; two calls every 3 minutes stays well under it */
    setInterval(function () { refreshPRs().then(refresh); }, 180e3);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
