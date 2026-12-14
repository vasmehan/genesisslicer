/* GenesisSlicer: a live gallery of accepted pool results.
   <div data-gallery data-pool="pool.json" data-thumbs="thumbs/" data-cards="12"></div>
   Shows a progress ring, the newest results as picture cards (new ones slide in, a big gain
   gets confetti) and a mosaic of every result. Reads pool.json again every two minutes. */
(function () {
  var css =
    ".gx{margin:22px 0}.gx-top{display:flex;gap:22px;align-items:center;flex-wrap:wrap;margin-bottom:16px}" +
    ".gx-ring{position:relative;width:132px;height:132px;flex:none}.gx-ring svg{transform:rotate(-90deg)}" +
    ".gx-ring b{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:26px;line-height:1.05}" +
    ".gx-ring small{font-size:12px;font-weight:500;opacity:.75}" +
    ".gx-when{margin:-6px 0 16px;font-size:13px;opacity:.7}" +
    ".gx-stats{display:flex;gap:10px;flex-wrap:wrap}.gx-stat{background:#111827;color:#e5e7eb;border-radius:12px;padding:10px 14px;min-width:110px}" +
    ".gx-stat b{display:block;font-size:22px;color:#fbc12e}.gx-stat span{font-size:12px;opacity:.75}" +
    ".gx-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}" +
    ".gx-card{background:#111827;color:#e5e7eb;border-radius:14px;padding:12px;box-shadow:0 6px 20px rgba(0,0,0,.18);position:relative;overflow:hidden}" +
    ".gx-card.new{animation:gxin .7s cubic-bezier(.2,.8,.2,1) both}.gx-card.new:after{content:'new';position:absolute;top:10px;right:10px;background:#f8913f;color:#111827;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px}" +
    "@keyframes gxin{from{opacity:0;transform:translateY(24px) scale(.96)}to{opacity:1;transform:none}}" +
    ".gx-pic{height:140px;display:flex;align-items:center;justify-content:center;margin-bottom:10px}.gx-pic img{max-width:100%;max-height:140px}" +
    ".gx-pic .none{font-size:12px;opacity:.6}.gx-labels{display:flex;justify-content:space-between;font-size:11px;opacity:.6;margin:-4px 4px 6px}" +
    ".gx-gain{font-size:34px;font-weight:800;letter-spacing:-.02em;background:linear-gradient(90deg,#f8913f,#fbc12e);-webkit-background-clip:text;background-clip:text;color:transparent;line-height:1}" +
    ".gx-gain small{font-size:13px;font-weight:600;color:#cbd5e1;-webkit-text-fill-color:#cbd5e1;margin-left:4px}" +
    ".gx-what{font-size:13px;margin-top:6px}.gx-who{font-size:12px;opacity:.7;margin-top:2px}" +
    ".gx-mosaic{display:grid;grid-template-columns:repeat(auto-fill,minmax(74px,1fr));gap:6px;margin-top:18px}" +
    ".gx-tile{background:#111827;border-radius:8px;height:58px;display:flex;align-items:center;justify-content:center;position:relative;overflow:hidden;border-bottom:3px solid var(--g,#6a1fa8)}" +
    ".gx-tile img{max-width:92%;max-height:46px}.gx-tile i{position:absolute;right:4px;bottom:2px;font-style:normal;font-size:10px;font-weight:700;color:#fbc12e}" +
    ".gx-tile span{color:#fbc12e;font-weight:700;font-size:15px}.gx-more{margin-top:12px}" +
    ".gx-legend{display:flex;align-items:center;gap:8px;font-size:12px;opacity:.8;margin:8px 0 0}.gx-legend i{display:inline-block;width:120px;height:8px;border-radius:4px;background:linear-gradient(90deg,#3b2a98,#9c2a9a,#e8655e,#fbc12e,#f4f12f)}" +
    "@media (prefers-reduced-motion: reduce){.gx-card.new{animation:none}}";
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  var NAMES = { cantilever: "Cantilever", beam: "Beam", l_bracket: "L-bracket", hook: "Hook", tensile: "Tensile bar" };
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function what(id) {
    var p = id.split("-"), out = [(NAMES[p[1]] || p[1]) + ", " + p[2] + "% infill"],
        ex = /^(explore|redo)/.test(p[0]);   // explore ids give the layout in thousandths (s250) and the mesh in hundredths (m30)
    p.slice(3).forEach(function (t) {
      var m;
      if ((m = /^t(p|m)(\d+)$/.exec(t))) out.push("load " + (m[1] === "p" ? "+" : "−") + m[2] + "°");
      else if ((m = /^w(\d)$/.exec(t))) out.push(m[1] + " wall" + (m[1] === "1" ? "" : "s"));
      else if (ex && (m = /^m(\d+)$/.exec(t))) out.push("mesh " + (+m[1] / 100) + " mm²");
      else if ((m = /^m0(\d+)$/.exec(t))) out.push("mesh 0." + m[1]);
      else if ((m = /^r(\d)$/.exec(t))) out.push("big mesh ×" + Math.pow(4, +m[1]));
      else if ((m = /^s(\d+)$/.exec(t))) out.push("layout " + (ex ? Math.round(+m[1] / 10) : m[1]) + "%");
    });
    return out.join(" · ");
  }
  function ago(t) {
    var s = (Date.now() - Date.parse(t)) / 1000;
    if (!(s >= 0)) return "";
    if (s < 90) return "just now";
    if (s < 5400) return Math.round(s / 60) + " min ago";
    if (s < 129600) return Math.round(s / 3600) + " h ago";
    return Math.round(s / 86400) + " days ago";
  }
  function last24(hours) {
    var from = new Date(Date.now() - 24 * 3600 * 1000).toISOString().slice(0, 13), n = 0;
    Object.keys(hours || {}).forEach(function (h) { if (h > from) n += hours[h]; });
    return n;
  }
  function hue(g) { return g >= 35 ? "#f4f12f" : g >= 25 ? "#fbc12e" : g >= 15 ? "#e8655e" : g >= 5 ? "#9c2a9a" : "#3b2a98"; }

  function init(box) {
    var src = box.dataset.pool || "pool.json", thumbs = box.dataset.thumbs || "thumbs/",
        nCards = +(box.dataset.cards || 12), shown = 120, seenKey = "gs-gallery-seen", first = true, last = null;
    box.className += " gx";
    box.innerHTML = '<div class="gx-top"><div class="gx-ring"></div><div class="gx-stats"></div></div><p class="gx-when"></p>' +
      '<div class="gx-cards"></div><p class="gx-legend">Each card: the usual grid and the stress lines, same amount of plastic. Line color: how hard that spot is loaded, low <i></i> high. Simulation only.</p>' +
      '<div class="gx-mosaic"></div><button class="btn ghost gx-more" type="button" hidden>Show more</button>';
    var more = box.querySelector(".gx-more");
    if (box.dataset.mosaic === "0") box.querySelector(".gx-mosaic").hidden = true;
    more.onclick = function () { shown += 240; draw(last, false); };

    function draw(P, fresh) {
      if (!P || !P.gallery) return;
      var G = P.gallery, names = P.gallery_names || [],
          total = P.plan_total || P.phase_total || G.length, done = P.plan_done != null ? P.plan_done : (P.phase_done != null ? P.phase_done : G.length);
      var seen = localStorage.getItem(seenKey) || "", newest = (G[0] || [])[3] || "";
      var frac = Math.min(1, done / Math.max(total, 1)), R = 56, C = 2 * Math.PI * R;
      box.querySelector(".gx-ring").innerHTML =
        '<svg width="132" height="132"><circle cx="66" cy="66" r="' + R + '" fill="none" stroke="rgba(127,127,127,.2)" stroke-width="12"/>' +
        '<circle cx="66" cy="66" r="' + R + '" fill="none" stroke="url(#gxg)" stroke-width="12" stroke-linecap="round" stroke-dasharray="' + (C * frac).toFixed(1) + " " + C.toFixed(1) + '"/>' +
        '<defs><linearGradient id="gxg"><stop offset="0" stop-color="#9c2a9a"/><stop offset="1" stop-color="#fbc12e"/></linearGradient></defs></svg>' +
        "<b>" + done.toLocaleString() + "<small>of " + total.toLocaleString() + "</small></b>";
      var gains = G.map(function (g) { return g[1]; }).filter(function (g) { return g != null; });
      var avg = gains.length ? gains.reduce(function (a, b) { return a + b; }, 0) / gains.length : 0;
      var best = gains.length ? Math.max.apply(null, gains) : 0;
      if (P.avg_gain_same_plastic != null) { avg = P.avg_gain_same_plastic; best = P.best_gain_same_plastic; }   // same plastic only
      box.querySelector(".gx-stats").innerHTML =
        '<div class="gx-stat"><b>' + (avg >= 0 ? "+" : "") + avg.toFixed(1) + "</b><span>points on average</span></div>" +
        '<div class="gx-stat"><b>+' + best.toFixed(1) + "</b><span>best single result</span></div>" +
        '<div class="gx-stat"><b>' + (P.recent_hours ? last24(P.recent_hours).toLocaleString() : "–") + "</b><span>done in the last 24 hours</span></div>";
      when(P);
      var bigNew = false;
      box.querySelector(".gx-cards").innerHTML = G.slice(0, nCards).map(function (g) {
        var isNew = seen && g[3] > seen;
        if (isNew && g[1] >= 30) bigNew = true;
        return '<article class="gx-card' + (isNew || (fresh && g[3] > (last && last.gallery[0] ? last.gallery[0][3] : "")) ? " new" : "") + '">' +
          '<div class="gx-pic">' + (g[4] ? '<img loading="lazy" alt="Grid infill and stress-line infill of this part" src="' + thumbs + esc(g[0]) + '.svg" onerror="this.outerHTML=\'<span class=none>picture on its way</span>\'">' : '<span class="none">picture on its way</span>') + "</div>" +
          
          '<div class="gx-gain">' + (g[1] >= 0 ? "+" : "") + Number(g[1]).toFixed(1) + "<small>points</small></div>" +
          '<div class="gx-what">' + esc(what(g[0])) + "</div>" +
          '<div class="gx-who">' + ago(g[3]) + (g[5] ? " · ✓ checked twice" : "") + "</div></article>";
      }).join("");
      box.querySelector(".gx-mosaic").innerHTML = G.slice(0, shown).map(function (g) {
        return '<div class="gx-tile" style="--g:' + hue(g[1]) + '" title="' + esc(g[0] + ": " + (g[1] >= 0 ? "+" : "") + g[1] + " points") + '">' +
          (g[4] ? '<img loading="lazy" alt="" src="' + thumbs + esc(g[0]) + '.svg"><i>' + Math.round(g[1]) + "</i>" : "<span>" + Math.round(g[1]) + "</span>") + "</div>";
      }).join("");
      more.hidden = G.length <= shown || box.dataset.mosaic === "0";
      more.textContent = "Show more (" + (G.length - shown) + " left)";
      if (newest) localStorage.setItem(seenKey, newest);
      var calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (bigNew && !calm && typeof window.gsConfetti === "function") setTimeout(window.gsConfetti, 500);
    }

    function when(P) {
      var t = P && (P.last_result_utc || ((P.gallery || [])[0] || [])[3]);
      var total = P.plan_total || P.phase_total, done = P.plan_done != null ? P.plan_done : P.phase_done;
      box.querySelector(".gx-when").textContent =
        (total ? Math.floor(1000 * Math.min(done, total) / total) / 10 + "% of the planned simulations are done. " : "") +
        (t ? "Newest result " + ago(t) + ". " : "") + "This updates by itself every few minutes.";
    }

    function load() {
      fetch(src + (src.indexOf("?") < 0 ? "?" : "&") + "t=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.json(); })
        .then(function (P) {
          var changed = !last || (P.gallery[0] || [])[3] !== (last.gallery[0] || [])[3] || P.gallery.length !== last.gallery.length;
          if (changed) draw(P, !first); else when(P);
          last = P; first = false;
        })
        .catch(function () {});
    }
    load();
    setInterval(load, 120000);
  }
  function start() { document.querySelectorAll("[data-gallery]").forEach(init); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
