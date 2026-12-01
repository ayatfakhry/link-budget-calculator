/* Link budget calculator page. Formulas: web/linkbudget.js (window.LB), checked against Python; ITU-R table
 * interpolation: web/atmosphere.js (window.ATM), checked against numpy. Data: window.DATA from results/. */
(function () {
  "use strict";
  var D = window.DATA, EX = D.examples.value, AT = D.atmosphere.value, NS = "http://www.w3.org/2000/svg";
  function $(id) { return document.getElementById(id); }
  function el(tag, attrs, text) { var n = document.createElement(tag); Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); }); if (text != null) n.textContent = text; return n; }
  function sv(tag, attrs, text) { var n = document.createElementNS(NS, tag); Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); }); if (text != null) n.textContent = text; return n; }
  function svg(box, W, H, label) { box.textContent = ""; var s = sv("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": label }); box.appendChild(s); return s; }
  function src() { var d = el("div", { class: "src" }); d.append("Source: "); Array.prototype.forEach.call(arguments, function (s, i) { if (i) d.append("; "); d.appendChild(el("code", null, s)); }); return d; }
  function f2(v) { return Number(v).toFixed(2); }
  var n = function (id) { return parseFloat($(id).value); };

  EX.cases.forEach(function (c, i) { $("ex").appendChild(el("option", { value: i }, c.name)); });
  AT.sites.forEach(function (s) { $("site").appendChild(el("option", { value: s }, s)); });
  Object.keys(AT.bands).forEach(function (b) { $("band").appendChild(el("option", { value: b }, b)); });
  AT.p_keys.forEach(function (k) { $("pp").appendChild(el("option", { value: k }, k + " % of the year")); });
  $("pp").value = AT.p_keys[1];

  function load(i) {
    var c = EX.cases[i], p = c.inputs;
    $("f").value = p.freq_hz / 1e6; $("p").value = p.tx_power_w; $("gt").value = p.tx_gain_dbi; $("lt").value = p.tx_loss_db;
    $("alt").value = p.alt_km; $("el").value = p.elev_deg; $("dist").value = ""; $("ol").value = p.other_losses_db;
    $("rxm").value = "gain"; $("rg").value = +p.rx_gain_dbi.toFixed(2); $("ta").value = c.antenna_temp_k; $("nf").value = c.lna_noise_figure_db;
    $("rb").value = p.data_rate_bps; $("rq").value = "ber"; $("ber").value = EX.target_ber; $("req").value = +p.required_ebn0_db.toFixed(2);
    $("il").value = p.implementation_loss_db;
    var best = Object.keys(AT.bands).reduce(function (a, b) { return Math.abs(AT.bands[b].freq_ghz * 1e3 - p.freq_hz / 1e6) < Math.abs(AT.bands[a].freq_ghz * 1e3 - p.freq_hz / 1e6) ? b : a; });
    $("band").value = best;
    calc();
  }
  function table() { return $("site").value ? AT.tables[$("site").value + "|" + $("band").value + "|" + $("pp").value] : null; }
  function atmAt(elev) {
    var t = table();
    if (!t) return { loss: 0, noise: 0 };
    return { loss: ATM.interp(elev, AT.elevation, t.total), noise: ATM.interp(elev, AT.elevation, t.noise) };
  }
  function params(elevOverride) {
    var fz = n("f") * 1e6, rg = $("rxm").value === "dish" ? LB.dishGainDbi(n("dd"), fz, n("de")) : n("rg");
    var req = $("rq").value === "ber" ? LB.requiredEbn0Db(n("ber")) : n("req");
    var elev = elevOverride != null ? elevOverride : n("el"), a = atmAt(elev);
    var p = { tx_power_w: n("p"), tx_gain_dbi: n("gt"), tx_loss_db: n("lt") || 0, freq_hz: fz, other_losses_db: (n("ol") || 0) + a.loss,
      rx_gain_dbi: rg, system_temp_k: LB.systemNoiseTempK(n("ta") + a.noise, n("nf")), data_rate_bps: n("rb"), required_ebn0_db: req,
      implementation_loss_db: n("il") || 0 };
    if ($("dist").value !== "" && elevOverride == null) p.distance_km = n("dist"); else { p.alt_km = n("alt"); p.elev_deg = elev; }
    return { p: p, rg: rg, req: req, atm: a };
  }
  function calc() {
    $("err").textContent = "";
    var t = table(), freqGhz = n("f") / 1e3;
    $("band").disabled = $("pp").disabled = !$("site").value;
    if (t && Math.abs(AT.bands[$("band").value].freq_ghz - freqGhz) / freqGhz > 0.1)
      $("err").textContent = "The band table (" + $("band").value + ") is not near your frequency: the atmospheric numbers do not apply.";
    try {
      var q = params(), b = LB.linkBudget(q.p);
      if (Object.keys(b).some(function (k) { return typeof b[k] === "number" && !isFinite(b[k]); })) throw new Error("Check the inputs: one of them gives a number that is not finite.");
      $("atm").value = $("site").value ? f2(q.atm.loss) + " dB, +" + q.atm.noise.toFixed(0) + " K" : "nothing";
      $("mval").textContent = (b.margin_db >= 0 ? "+" : "") + f2(b.margin_db) + " dB";
      $("mval").className = b.margin_db >= 0 ? "ok" : "no";
      $("mtext").textContent = b.margin_db >= 0 ? "margin: the link closes" : "short: the link does not close";
      var rows = [["Transmit power", f2(b.tx_power_dbw) + " dBW"], ["EIRP", f2(b.eirp_dbw) + " dBW"], ["Distance", b.distance_km.toFixed(0) + " km"],
        ["Free-space path loss", "−" + f2(b.fspl_db) + " dB"], ["Other losses (incl. atmosphere)", "−" + f2(b.other_losses_db) + " dB"],
        ["Receive gain", "+" + f2(q.rg) + " dBi"], ["Received power", f2(b.rx_power_dbw) + " dBW"], ["System noise temperature", q.p.system_temp_k.toFixed(0) + " K"],
        ["G/T", f2(b.g_over_t_dbk) + " dB/K"], ["C/N0", f2(b.c_over_n0_dbhz) + " dB-Hz"], ["Eb/N0", f2(b.ebn0_db) + " dB"],
        ["Required Eb/N0", f2(q.req) + " dB"], ["Implementation loss", f2(b.implementation_loss_db) + " dB"]];
      var tb = $("out"); tb.textContent = "";
      rows.forEach(function (r) { var tr = el("tr"); tr.appendChild(el("td", null, r[0])); tr.appendChild(el("td", null, r[1])); tb.appendChild(tr); });
      ladder(b, q); elevChart();
    } catch (e) { $("out").textContent = ""; $("mval").textContent = ""; $("mtext").textContent = ""; $("err").textContent = e.message; }
  }
  function ladder(b, q) {
    var box = $("ladder"), W = 560, H = 200, m = { l: 150, r: 60, t: 10, b: 24 };
    var steps = [["EIRP", b.eirp_dbw], ["− path loss", -b.fspl_db], ["− other losses", -b.other_losses_db], ["+ receive gain", q.rg]];
    var s = svg(box, W, H, "Signal level from EIRP to received power, in dBW");
    var levels = [], lvl = 0; steps.forEach(function (st) { var a = lvl; lvl += st[1]; levels.push([st[0], a, lvl]); });
    var vals = []; levels.forEach(function (l) { vals.push(l[1], l[2]); });
    var lo = Math.min.apply(null, vals) - 5, hi = Math.max.apply(null, vals) + 5, x = function (v) { return m.l + (v - lo) / (hi - lo) * (W - m.l - m.r); };
    var row = (H - m.t - m.b) / levels.length;
    levels.forEach(function (l, i) {
      var y = m.t + i * row + 6, a = Math.min(l[1], l[2]), z = Math.max(l[1], l[2]);
      s.appendChild(sv("text", { x: m.l - 8, y: y + row / 2, "text-anchor": "end", fill: "var(--ink)" }, l[0]));
      s.appendChild(sv("rect", { x: x(a), y: y, width: Math.max(1, x(z) - x(a)), height: row - 12, rx: 2, fill: l[2] >= l[1] ? "var(--blue)" : "var(--red)", "fill-opacity": 0.85 }));
      s.appendChild(sv("text", { x: x(z) + 4, y: y + row / 2 }, (l[2] - l[1] >= 0 ? "+" : "") + (l[2] - l[1]).toFixed(1)));
    });
    s.appendChild(sv("text", { x: m.l, y: H - 6 }, "signal level, dBW (ends at the received power " + f2(b.rx_power_dbw) + " dBW)"));
  }
  function elevChart() {
    var box = $("elchart"), W = 1080, H = 300, m = { l: 56, r: 16, t: 14, b: 36 }, els = [], fs = [], at = [];
    for (var e = 5; e <= 90; e += 1) {
      els.push(e);
      var q = params(e), saved = $("site").value;
      fs.push(LB.linkBudget(Object.assign({}, q.p, { other_losses_db: q.p.other_losses_db - q.atm.loss, system_temp_k: LB.systemNoiseTempK(n("ta"), n("nf")) })).margin_db);
      at.push(saved ? LB.linkBudget(q.p).margin_db : null);
    }
    var all = fs.concat(at.filter(function (v) { return v != null; })).concat([0]);
    var lo = Math.floor(Math.min.apply(null, all) / 5) * 5, hi = Math.ceil(Math.max.apply(null, all) / 5) * 5;
    var x = function (v) { return m.l + (v - 5) / 85 * (W - m.l - m.r); }, y = function (v) { return m.t + (hi - v) / (hi - lo) * (H - m.t - m.b); };
    var s = svg(box, W, H, "Link margin against elevation");
    for (var v = lo; v <= hi; v += 5) { s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: "grid" })); s.appendChild(sv("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, v + " dB")); }
    [5, 10, 20, 30, 45, 60, 75, 90].forEach(function (e) { s.appendChild(sv("text", { x: x(e), y: H - 12, "text-anchor": "middle" }, e + "°")); });
    s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(0), y2: y(0), stroke: "var(--red)", "stroke-width": 1.5 }));
    s.appendChild(sv("polyline", { points: els.map(function (e, i) { return x(e) + "," + y(fs[i]); }).join(" "), fill: "none", stroke: "var(--blue)", "stroke-width": 2.2 }));
    if (at[0] != null) s.appendChild(sv("polyline", { points: els.map(function (e, i) { return x(e) + "," + y(at[i]); }).join(" "), fill: "none", stroke: "var(--amber)", "stroke-width": 2.2 }));
    s.appendChild(sv("text", { x: (m.l + W - m.r) / 2, y: H - 0, "text-anchor": "middle" }, ""));
  }
  ["f", "p", "gt", "lt", "alt", "el", "dist", "ol", "site", "band", "pp", "rxm", "rg", "dd", "de", "ta", "nf", "rb", "rq", "ber", "req", "il"].forEach(function (id) { $(id).addEventListener("input", calc); });
  $("ex").addEventListener("change", function (e) { load(e.target.value); });
  $("ex").value = "1";
  load(1);

  // passes
  (function passes() {
    var P = D.passes.value, names = Object.keys(P.links), cur = names[0];
    $("pass-text").textContent = "The S-band and X-band examples run over " + P.hours / 24 + " days of real passes of a satellite in the ISS orbit over " + P.site +
      ", every 10 s above 5° elevation: margin at every sample, data volume while the margin is positive, and the largest Doppler shift. Blue is free space; amber adds the ITU-R losses exceeded " + P.p_atm + " % of the year.";
    names.forEach(function (nm) {
      var b = el("button", { type: "button", "aria-pressed": nm === cur ? "true" : "false" }, nm);
      b.addEventListener("click", function () { cur = nm; document.querySelectorAll("#pass-link button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); draw(); });
      $("pass-link").appendChild(b);
    });
    function draw() {
      var L = P.links[cur], fsP = L.free_space.passes, atP = L["itu_p0.1"].passes;
      var box = $("pass-chart"), W = 540, H = 320, m = { l: 50, r: 12, t: 12, b: 40 };
      var s = svg(box, W, H, "Lowest and highest margin of each pass, " + cur);
      var all = fsP.map(function (p) { return p.max_margin_db; }).concat(atP.map(function (p) { return p.min_margin_db; })).concat([0]);
      var lo = Math.floor(Math.min.apply(null, all) / 5) * 5, hi = Math.ceil(Math.max.apply(null, all) / 5) * 5;
      var x = function (h) { return m.l + h / P.hours * (W - m.l - m.r); }, y = function (v) { return m.t + (hi - v) / (hi - lo) * (H - m.t - m.b); };
      for (var v = lo; v <= hi; v += 5) { s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: "grid" })); s.appendChild(sv("text", { x: m.l - 6, y: y(v) + 4, "text-anchor": "end" }, v)); }
      for (var h = 0; h <= P.hours; h += 24) s.appendChild(sv("text", { x: x(h), y: H - 22, "text-anchor": "middle" }, "+" + h + " h"));
      s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(0), y2: y(0), stroke: "var(--red)" }));
      [[fsP, "var(--blue)", -3], [atP, "var(--amber)", 3]].forEach(function (g) {
        g[0].forEach(function (p) {
          var cx = x((p.start_s + p.duration_s / 2) / 3600) + g[2];
          var r = sv("line", { x1: cx, x2: cx, y1: y(p.min_margin_db), y2: y(p.max_margin_db), stroke: g[1], "stroke-width": 4, "stroke-linecap": "round" });
          r.appendChild(sv("title", null, "Pass at +" + (p.start_s / 3600).toFixed(1) + " h, max elevation " + p.max_elev_deg.toFixed(0) + "°: margin " + f2(p.min_margin_db) + " to " + f2(p.max_margin_db) + " dB"));
          s.appendChild(r);
        });
      });
      s.appendChild(sv("text", { x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle" }, "each bar: one pass, from its lowest to its highest margin (dB)"));
      var t = $("pass-table"); t.textContent = "";
      var hd = el("tr"); ["", "Free space", "ITU-R, " + P.p_atm + " %"].forEach(function (h) { hd.appendChild(el("th", null, h)); });
      var th = el("thead"); th.appendChild(hd); t.appendChild(th);
      var tb = el("tbody");
      var mn = function (ps) { return Math.min.apply(null, ps.map(function (p) { return p.min_margin_db; })); };
      [["Passes above 5°", fsP.length, atP.length], ["Time with the link up", (L.free_space.up_s / 60).toFixed(0) + " min", (L["itu_p0.1"].up_s / 60).toFixed(0) + " min"],
       ["Data at " + (L.rate / 1e6) + " Mbit/s", L.free_space.volume_gbit.toFixed(1) + " Gbit", L["itu_p0.1"].volume_gbit.toFixed(1) + " Gbit"],
       ["Lowest margin", f2(mn(fsP)) + " dB", f2(mn(atP)) + " dB"],
       ["Largest Doppler shift", (Math.max.apply(null, fsP.map(function (p) { return p.max_doppler_hz; })) / 1e3).toFixed(1) + " kHz", ""]].forEach(function (r) {
        var tr = el("tr"); r.forEach(function (c) { tr.appendChild(el("td", null, String(c))); }); tb.appendChild(tr);
      });
      t.appendChild(tb);
    }
    draw();
    $("pass-src").appendChild(src(D.passes.source, D.atmosphere.source));
  })();

  (function checks() {
    var fm = D.checks.formulas.value, rg = D.checks.range.value, rr = D.passes.value.rr, rp = D.passes.value.rr_posthoc;
    var c = [
      ["Formulas against independent forms", fm.criteria_met, "Path loss within " + fm.fspl_max_diff_db.toFixed(4) + " dB, dish gain within " + fm.dish_gain_max_diff_db.toFixed(3) +
        " dB, uncoded BPSK/QPSK " + f2(fm["ebn0_ber_1e-5_db"]) + " dB at BER 1e-5. This shows the code does what the formulas say, not that a real link behaves that way.", false],
      ["Slant range against Skyfield", rg.criteria_met, rg.n_samples + " ISS samples above 5°: largest difference " + (rg.max_rel_diff * 100).toFixed(2) + " %, median " + (rg.median_rel_diff * 100).toFixed(2) + " %, from the spherical Earth.", false],
      ["Range rate (Doppler)", rp.criteria_met, "The planned check failed (" + rr.max_abs_diff_m_s.toFixed(0) + " m/s against 1 m/s), because a ±" + rr.step_s + " s finite difference is too coarse, not because of the range rate. Repeated afterwards with " +
        rp.step_s + " s steps: " + rp.max_abs_diff_m_s.toFixed(3) + " m/s over " + rp.samples + " samples.", true]];
    c.forEach(function (x) { var d = el("div", { class: "card" + (x[3] ? " warn" : "") }); d.appendChild(el("b", { class: "v" }, x[0] + ": " + (x[3] ? (rr.criteria_met ? "met" : "planned check not met, repeat met") : (x[1] ? "met" : "not met")))); d.appendChild(el("span", null, x[2])); $("cards").appendChild(d); });
    $("check-src").appendChild(src(D.checks.formulas.source, D.checks.range.source, D.passes.source));
  })();
  D.limits.forEach(function (l) { $("limits-list").appendChild(el("li", null, l)); });
})();
