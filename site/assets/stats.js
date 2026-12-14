/* "All results so far" on genesisslicer.com: every accepted result of the simulation plan summed up.
   Reads results/stats.json (a few kilobytes, written by pool/collect.py) and again every five minutes.
   Averages count only results where both infills use the same plastic. */
(function () {
  "use strict";
  var NAMES = { cantilever: "Cantilever", beam: "Beam", l_bracket: "L-bracket", hook: "Hook", tensile: "Tensile bar" };
  var fmt = function (n) { return Number(n).toLocaleString("en-US"); };
  var sign = function (x) { return x == null ? "–" : (x >= 0 ? "+" : "") + Number(x).toFixed(1); };
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }

  var GROUPS = [
    ["by_part", "By part", function (k) { return NAMES[k] || k; }],
    ["by_density", "By infill density", function (k) { return k + "%"; }],
    ["by_angle", "By load direction (tilt from straight)", function (k) { return k === 90 ? "90°" : k + "–" + (k + 14) + "°"; }],
    ["by_walls", "By wall count", function (k) { return k + (k === 1 ? " wall" : " walls"); }],
    ["by_mesh", "By mesh size (smaller is finer)", function (k) { return k + " mm²"; }],
    ["by_layout", "By where the first stress line starts", function (k) { return Math.round(k * 100) + "% of the spacing"; }]
  ];

  function table(rows, label, top) {
    return '<div class="st-rows">' + rows.map(function (r) {
      var w = r.avg == null ? 0 : Math.max(0, Math.min(100, 100 * r.avg / top));
      return '<div class="st-row"><span class="st-k">' + esc(label(r.key)) + "</span>" +
        '<span class="st-bar"><i style="width:' + w.toFixed(1) + '%"></i></span>' +
        '<span class="st-v">' + sign(r.avg) + "</span>" +
        '<span class="st-n">' + fmt(r.same) + (r.same < r.n ? " of " + fmt(r.n) : "") + "</span></div>";
    }).join("") + "</div>";
  }

  function draw(box, S) {
    var A = S.all, top = 0;
    GROUPS.forEach(function (g) { (S[g[0]] || []).forEach(function (r) { if (r.avg > top) top = r.avg; }); });
    top = Math.ceil(top / 5) * 5 || 40;
    var hmax = Math.max.apply(null, (S.gain_histogram || []).map(function (h) { return h.n; }).concat(1));
    // low densities: how many runs could not be matched to the same plastic
    var low = (S.same_by_part_density || []).filter(function (r) { return r.pct === 8; });
    var lowN = low.reduce(function (a, r) { return a + r.n; }, 0), lowS = low.reduce(function (a, r) { return a + r.same; }, 0);
    var worst = low.slice().sort(function (a, b) { return a.same / a.n - b.same / b.n; })[0];
    box.innerHTML =
      '<div class="stats st-tiles">' +
        '<div class="stat"><span class="stat__num">' + fmt(A.n) + '</span><span class="stat__label">simulations in the plan finished</span></div>' +
        '<div class="stat"><span class="stat__num">' + sign(A.avg) + '</span><span class="stat__label">points on average, same plastic only</span></div>' +
        '<div class="stat"><span class="stat__num">' + sign(A.low) + " to " + sign(A.high) + '</span><span class="stat__label">where the middle half of results fall</span></div>' +
        '<div class="stat"><span class="stat__num">' + fmt(A.below_zero) + '</span><span class="stat__label">results where the grid did better</span></div>' +
      "</div>" +
      '<p class="footnote st-meta">' + fmt(A.same) + " of " + fmt(A.n) + " results use the same plastic in both infills (within " + S.mass_tolerance_pct +
        "%) and count toward the averages. Lowest " + sign(A.min) + ", highest " + sign(A.max) + ", middle result " + sign(A.mid) +
        ". " + fmt(A.pictures) + " results have a picture so far; the rest are being drawn.</p>" +
      '<div class="card st-hist-card"><h3>How the gains spread</h3><div class="st-hist">' +
        (S.gain_histogram || []).map(function (h) {
          return '<div class="st-col" title="' + h.from + " to " + h.to + " points: " + fmt(h.n) + ' results"><i style="height:' +
            Math.max(1, 100 * h.n / hmax).toFixed(1) + '%"></i><span>' + h.from + "</span></div>";
        }).join("") + '</div><p class="muted st-axis">Gain in points, grid vs stress lines. Each bar counts the results in a 5-point band.</p></div>' +
      '<div class="st-grid">' + GROUPS.map(function (g) {
        return S[g[0]] && S[g[0]].length > 1 ? '<div class="card"><h3>' + esc(g[1]) + "</h3>" + table(S[g[0]], g[2], top) + "</div>" : "";
      }).join("") + "</div>" +
      '<div class="card st-notes"><h3>Read these with care</h3><ul>' +
        (lowN ? "<li>At 8% infill the two infills often cannot be matched to the same plastic: " + fmt(lowS) + " of " + fmt(lowN) +
          " runs could be" + (worst ? ", and for the " + esc((NAMES[worst.part] || worst.part).toLowerCase()) + " only " + fmt(worst.same) + " of " + fmt(worst.n) : "") +
          ". The others are left out of the averages, so the high gains at the lowest densities rest on fewer results. " +
          '<a href="#redo8">These runs, and those at 10% and 12%, are being computed again with a fix ↓</a></li>' : "") +
        "<li>The number is a geometric sign from a 2D model: how much of each infill runs along the load. It is not breaking strength. Nothing has been printed or broken yet.</li>" +
        "<li>The right-hand number on each row is how many results count toward that average (and how many ran in all, where some could not be matched).</li>" +
      "</ul></div>";
    box.hidden = false;
  }

  function start(box) {
    var src = box.dataset.stats || "results/stats.json";
    function load() {
      fetch(src + "?t=" + Date.now(), { cache: "no-store" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (S) { draw(box, S); })
        .catch(function () {});
    }
    load();
    setInterval(load, 300000);
  }
  function init() { Array.prototype.forEach.call(document.querySelectorAll("[data-stats]"), start); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
