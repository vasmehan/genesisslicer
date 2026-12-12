/* Draws the dynamic parts of the page from assets/data.js.
   You should not need to edit this file. */
(function () {
  var D = window.GENESIS;
  if (!D) return;

  var STATUS = {
    "planned": "Planned",
    "next": "Up next",
    "in-progress": "In progress",
    "passed": "Gate passed",
    "failed": "Gate not met"
  };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function money(v) {
    var cur = (D.funding && D.funding.currency) || "USD";
    try {
      return new Intl.NumberFormat("en-US", { style: "currency", currency: cur, maximumFractionDigits: v % 1 ? 2 : 0, minimumFractionDigits: v % 1 ? 2 : 0 }).format(v);
    } catch (e) {
      return cur + " " + v;
    }
  }

  function fmtDate(iso) {
    var d = new Date(iso + "T12:00:00");
    if (isNaN(d)) return iso;
    return d.toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });
  }

  function setText(id, text) {
    var n = document.getElementById(id);
    if (n) n.textContent = text;
  }

  /* ---------- current phase + overall progress ---------- */
  var phases = D.phases || [];
  var current = phases.filter(function (p) { return p.status === "in-progress"; })[0] ||
                phases.filter(function (p) { return p.status === "next"; })[0] ||
                phases.filter(function (p) { return p.status !== "passed"; })[0];
  var passed = phases.filter(function (p) { return p.status === "passed"; }).length;

  if (current) {
    setText("current-phase", "Phase " + current.id + " · " + current.name);
    setText("current-status", STATUS[current.status] || current.status);
    var cs = document.getElementById("current-status");
    if (cs) cs.setAttribute("data-status", current.status);
  }
  setText("gates-passed", passed + " of " + Math.max(phases.length - 1, 0));
  setText("last-updated", fmtDate(D.lastUpdated));
  setText("footer-updated", fmtDate(D.lastUpdated));

  /* ---------- phase tracker ---------- */
  var list = document.getElementById("phase-list");
  if (list) {
    phases.forEach(function (p) {
      var li = el("li", "phase" + (p.milestone ? " phase--milestone" : ""));
      li.setAttribute("data-status", p.status);

      var marker = el("div", "phase__marker", String(p.id));
      marker.setAttribute("aria-hidden", "true");
      li.appendChild(marker);

      var body = el("div", "phase__body");
      var head = el("div", "phase__head");
      head.appendChild(el("h3", "phase__name", "Phase " + p.id + " · " + p.name));
      var badge = el("span", "badge", STATUS[p.status] || p.status);
      badge.setAttribute("data-status", p.status);
      head.appendChild(badge);
      body.appendChild(head);

      body.appendChild(el("p", "phase__summary", p.summary));

      var pct = Math.max(0, Math.min(100, Number(p.progress) || 0));
      var bar = el("div", "bar");
      bar.setAttribute("role", "progressbar");
      bar.setAttribute("aria-valuemin", "0");
      bar.setAttribute("aria-valuemax", "100");
      bar.setAttribute("aria-valuenow", String(pct));
      bar.setAttribute("aria-label", "Phase " + p.id + " progress");
      var fill = el("div", "bar__fill");
      fill.style.width = pct + "%";
      bar.appendChild(fill);
      var barRow = el("div", "bar-row");
      barRow.appendChild(bar);
      barRow.appendChild(el("span", "bar__pct", pct + "%"));
      body.appendChild(barRow);

      if (p.gate) {
        var gate = el("p", "phase__gate");
        gate.appendChild(el("strong", null, "Gate " + p.id + ": "));
        gate.appendChild(document.createTextNode(p.gate));
        body.appendChild(gate);
      }
      if (p.note) body.appendChild(el("p", "phase__note", p.note));

      li.appendChild(body);
      list.appendChild(li);
    });
  }

  /* ---------- funding ---------- */
  var f = D.funding || {};
  var goalBox = document.getElementById("funding-goal");
  if (goalBox) {
    if (f.goal) {
      var pctF = Math.max(0, Math.min(100, Math.round((f.raised / f.goal) * 100)));
      setText("funding-raised", money(f.raised || 0));
      setText("funding-of", "raised of " + money(f.goal) + " goal");
      var ff = document.getElementById("funding-fill");
      if (ff) ff.style.width = pctF + "%";
      var fb = document.getElementById("funding-bar");
      if (fb) fb.setAttribute("aria-valuenow", String(pctF));
      setText("funding-backers", (f.backers || 0) + (f.backers === 1 ? " backer" : " backers"));
    } else {
      setText("funding-raised", "Goal to be announced");
      setText("funding-of", "The campaign has not launched yet.");
      var fbar = document.getElementById("funding-bar");
      if (fbar) fbar.hidden = true;
      setText("funding-backers", "");
    }
  }

  var E = D.estimate || {};
  setText("est-phase0", E.phase0 || "");
  setText("est-gate2", E.toGate2 || "");
  setText("est-project", E.projectNoLead || "");
  setText("est-lead", E.lead || "");
  setText("est-total", E.projectTotal || "");
  setText("est-tokens", E.tokens || "");
  setText("est-goal", E.firstGoal || "");
  setText("est-note", E.note || "");

  var tbody = document.getElementById("budget-rows");
  var COLS = ["phase", "compute", "filament", "shipping", "equipment", "lead", "total"];
  function budgetRow(b, cls) {
    var tr = el("tr", cls || null);
    COLS.forEach(function (k, i) {
      var v = b[k] === undefined ? "" : b[k];
      var td = el("td", i ? "num" : null, v);
      td.setAttribute("data-l", ["Phase", "AI agents (code)", "Filament", "Shipping", "Equipment", "Project lead", "Total"][i]);
      tr.appendChild(td);
    });
    return tr;
  }
  if (tbody) {
    (D.budget || []).forEach(function (b) { tbody.appendChild(budgetRow(b)); });
    if (D.budgetTotal) tbody.appendChild(budgetRow(D.budgetTotal, "row-sum"));
  }

  /* ---------- team ---------- */
  var team = document.getElementById("team");
  if (team) {
    (D.team || []).forEach(function (m) {
      var card = el("div", "card");
      card.appendChild(el("p", "card__role", m.role));
      card.appendChild(el("h3", null, m.name));
      card.appendChild(el("p", null, m.text));
      if (m.note) card.appendChild(el("p", "card__note", m.note));
      team.appendChild(card);
    });
  }

  /* ---------- updates log ---------- */
  var log = document.getElementById("updates");
  if (log) {
    (D.updates || []).forEach(function (u) {
      var art = el("article", "update");
      var t = el("time", "update__date", fmtDate(u.date));
      t.setAttribute("datetime", u.date);
      art.appendChild(t);
      art.appendChild(el("h3", "update__title", u.title));
      art.appendChild(el("p", null, u.text));
      log.appendChild(art);
    });
  }

  /* ---------- day counter ---------- */
  if (D.startDate) {
    var start = new Date(D.startDate + "T00:00:00");
    var today = new Date(); today.setHours(0, 0, 0, 0);
    var day = Math.floor((today - start) / 86400000) + 1;
    setText("day-count", String(day > 0 ? day : 1));
  }

  /* ---------- first 30 days ---------- */
  var STEP = { done: "Done", now: "In progress", next: "Up next" };
  var ns = document.getElementById("next-steps");
  if (ns) {
    (D.nextSteps || []).forEach(function (st) {
      var li = el("li", "check");
      li.setAttribute("data-status", st.status || "next");
      li.appendChild(el("span", "check__when", st.when || ""));
      var body = el("div", "check__body");
      body.appendChild(el("span", "check__title", st.title || ""));
      if (st.cost) body.appendChild(el("span", "check__cost", st.cost));
      li.appendChild(body);
      li.appendChild(el("span", "badge badge--step", STEP[st.status] || "Up next")).setAttribute("data-status", st.status || "next");
      ns.appendChild(li);
    });
  }

  /* ---------- open project ---------- */
  var of = document.getElementById("open-features");
  if (of) {
    (D.openProject || []).forEach(function (f) {
      var c = el("div", "open-card");
      var top = el("div", "open-card__top");
      top.appendChild(el("h3", "open-card__name", f.name || ""));
      var b = el("span", "pill", f.status === "live" ? "Live" : "Planned");
      b.setAttribute("data-status", f.status === "live" ? "live" : "planned");
      top.appendChild(b);
      c.appendChild(top);
      c.appendChild(el("p", "", f.text || ""));
      of.appendChild(c);
    });
  }

  /* ---------- spending ledger ---------- */
  var ledger = D.ledger || [];
  var spent = ledger.reduce(function (sum, r) { return sum + (Number(r.amount) || 0); }, 0);
  setText("ledger-total", money(spent));
  setText("spent-total", money(spent));
  var lr = document.getElementById("ledger-rows");
  if (lr) {
    if (!ledger.length) {
      var tr0 = el("tr", "row-empty");
      var td0 = el("td", "", "No spending yet. The first expense will appear here with its date, amount and purpose.");
      td0.colSpan = 4;
      tr0.appendChild(td0);
      lr.appendChild(tr0);
    } else {
      ledger.forEach(function (r) {
        var tr = el("tr");
        [["Date", fmtDate(r.date)], ["Item", r.item || ""], ["Category", r.category || ""], ["Amount", money(Number(r.amount) || 0)]]
          .forEach(function (c, i) {
            var td = el("td", i === 3 ? "num" : "", c[1]);
            td.setAttribute("data-l", c[0]);
            tr.appendChild(td);
          });
        lr.appendChild(tr);
      });
    }
  }

  /* ---------- community testers ---------- */
  var CM = D.community || {};
  if (CM.open) {
    var msg = "Applications are open. " + (CM.testers || 0) + (CM.testers === 1 ? " tester has" : " testers have") + " joined";
    msg += CM.targetTesters ? " of " + CM.targetTesters + " we are looking for." : ".";
    setText("testers-status", msg);
  }

  /* ---------- links ---------- */
  var L = {};
  var src = D.links || {};
  for (var k in src) L[k] = src[k];
  L.signup = CM.open ? CM.signup : "";
  document.querySelectorAll("[data-link]").forEach(function (a) {
    var key = a.getAttribute("data-link");
    var url = L[key];
    if (url) {
      a.href = key === "contact" && url.indexOf("@") > 0 && url.indexOf("mailto:") !== 0 ? "mailto:" + url : url;
      if (/^https?:/.test(url)) { a.target = "_blank"; a.rel = "noopener"; }
    } else if (a.getAttribute("href") === "#") {
      a.hidden = true;   // no link yet and nowhere useful to point
    }
  });
  if (!L.campaign) {
    document.querySelectorAll("[data-when-no-campaign]").forEach(function (n) { n.hidden = false; });
  }
})();
