"""Build docs/index.html: the calculator page. The JavaScript is web/linkbudget.js; the examples and the check
numbers are read from results/*.json.

python dashboard/build_static.py            # write docs/index.html
python dashboard/build_static.py --stdout   # print it (used by the test that checks the page is current)
"""
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = ROOT / "results"
J = lambda n: json.loads((R / n).read_text())
TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Link budget calculator</title>
<style>
body{margin:0;font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1b2430;background:#f4f7fb}
.wrap{max-width:1040px;margin:0 auto;padding:0 18px}
header{background:#12304f;color:#fff;padding:24px 0}header h1{margin:0 0 6px;font-size:1.6rem}header p{margin:0;color:#d3e0ef}
.banner{background:#fff4e5;border-left:4px solid #d95f02;padding:10px 14px;margin:16px 0;border-radius:6px}
.card{background:#fff;border:1px solid #dbe3ee;border-radius:10px;padding:14px 16px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
label{display:flex;flex-direction:column;font-size:.82rem;color:#5a6677;gap:3px}
input,select{font:inherit;padding:6px 8px;border:1px solid #dbe3ee;border-radius:6px;background:#fff}
table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{border:1px solid #dbe3ee;padding:5px 10px;text-align:right}
th{background:#eef3fa}th:first-child,td:first-child{text-align:left}
.good{color:#1a7f4b;font-weight:600}.bad{color:#b42318;font-weight:600}
code{background:#eef3fa;padding:1px 5px;border-radius:4px}.src{font-size:.8rem;color:#5a6677}
h2{font-size:1.2rem;margin:18px 0 6px}
</style></head><body>
<header><div class="wrap"><h1>Link budget calculator</h1>
<p>Free-space satellite-to-ground link: path loss, EIRP, G/T, C/N0, Eb/N0 and margin. Version @VERSION@.</p></div></header>
<div class="wrap">
<div class="banner">Free-space budget only. Atmosphere, rain, pointing, polarisation and implementation losses are numbers you enter.
Not checked against a measured link.</div>
<h2>Inputs</h2>
<div class="card">
<label>Example <select id="ex"></select></label>
<div class="grid" style="margin-top:10px">
<label>Frequency (MHz)<input id="f" type="number" step="any"></label>
<label>Transmit power (W)<input id="p" type="number" step="any"></label>
<label>Transmit antenna gain (dBi)<input id="gt" type="number" step="any"></label>
<label>Transmit-side loss (dB)<input id="lt" type="number" step="any"></label>
<label>Altitude (km)<input id="alt" type="number" step="any"></label>
<label>Elevation (deg)<input id="el" type="number" step="any"></label>
<label>Distance override (km, empty = from altitude)<input id="dist" type="number" step="any"></label>
<label>Other losses (dB): atmosphere, pointing, polarisation<input id="ol" type="number" step="any"></label>
<label>Receive antenna<select id="rxm"><option value="gain">gain in dBi</option><option value="dish">dish diameter</option></select></label>
<label>Receive gain (dBi)<input id="rg" type="number" step="any"></label>
<label>Dish diameter (m)<input id="dd" type="number" step="any"></label>
<label>Dish efficiency<input id="de" type="number" step="any" value="0.55"></label>
<label>Antenna temperature (K)<input id="ta" type="number" step="any"></label>
<label>LNA noise figure (dB)<input id="nf" type="number" step="any"></label>
<label>Data rate (bit/s)<input id="rb" type="number" step="any"></label>
<label>Required Eb/N0<select id="rq"><option value="ber">uncoded BPSK/QPSK at BER</option><option value="manual">my value (dB)</option></select></label>
<label>Target BER<input id="ber" type="number" step="any" value="1e-5"></label>
<label>Required Eb/N0 (dB)<input id="req" type="number" step="any"></label>
<label>Implementation loss (dB)<input id="il" type="number" step="any"></label>
</div></div>
<h2>Budget</h2>
<div class="card"><table id="out"></table><div id="err" class="bad"></div></div>
<h2>Checks</h2>
<div class="card">@CHECKS@</div>
<h2>Limits</h2>
<div class="card"><ul>@LIMITS@</ul><div class="src">Source: <code>README.md</code>.</div></div>
</div>
<script>@JS@</script>
<script>
const EX = @EXAMPLES@;
const $ = id => document.getElementById(id);
EX.cases.forEach((c, i) => { const o = document.createElement("option"); o.value = i; o.textContent = c.name; $("ex").appendChild(o); });
function load(i) {
  const c = EX.cases[i], p = c.inputs;
  $("f").value = p.freq_hz / 1e6; $("p").value = p.tx_power_w; $("gt").value = p.tx_gain_dbi; $("lt").value = p.tx_loss_db;
  $("alt").value = p.alt_km; $("el").value = p.elev_deg; $("dist").value = ""; $("ol").value = p.other_losses_db;
  $("rxm").value = "gain"; $("rg").value = +p.rx_gain_dbi.toFixed(2); $("ta").value = c.antenna_temp_k; $("nf").value = c.lna_noise_figure_db;
  $("rb").value = p.data_rate_bps; $("rq").value = "ber"; $("ber").value = EX.target_ber; $("req").value = +p.required_ebn0_db.toFixed(2);
  $("il").value = p.implementation_loss_db; calc();
}
const n = id => parseFloat($(id).value);
function calc() {
  $("err").textContent = "";
  try {
    const f = n("f") * 1e6;
    const rg = $("rxm").value === "dish" ? LB.dishGainDbi(n("dd"), f, n("de")) : n("rg");
    const req = $("rq").value === "ber" ? LB.requiredEbn0Db(n("ber")) : n("req");
    const p = { tx_power_w: n("p"), tx_gain_dbi: n("gt"), tx_loss_db: n("lt") || 0, freq_hz: f, other_losses_db: n("ol") || 0,
      rx_gain_dbi: rg, system_temp_k: LB.systemNoiseTempK(n("ta"), n("nf")), data_rate_bps: n("rb"), required_ebn0_db: req,
      implementation_loss_db: n("il") || 0 };
    if ($("dist").value !== "") p.distance_km = n("dist"); else { p.alt_km = n("alt"); p.elev_deg = n("el"); }
    const b = LB.linkBudget(p);
    if (Object.values(b).some(v => typeof v === "number" && !isFinite(v))) throw new Error("check the inputs");
    const rows = [["Distance", b.distance_km.toFixed(1) + " km"], ["Free-space path loss", b.fspl_db.toFixed(2) + " dB"],
      ["EIRP", b.eirp_dbw.toFixed(2) + " dBW"], ["Other losses", b.other_losses_db.toFixed(2) + " dB"],
      ["Receive gain", rg.toFixed(2) + " dBi"], ["System noise temperature", p.system_temp_k.toFixed(1) + " K"],
      ["G/T", b.g_over_t_dbk.toFixed(2) + " dB/K"], ["Received power", b.rx_power_dbw.toFixed(2) + " dBW"],
      ["C/N0", b.c_over_n0_dbhz.toFixed(2) + " dB-Hz"], ["Eb/N0", b.ebn0_db.toFixed(2) + " dB"],
      ["Required Eb/N0", req.toFixed(2) + " dB"], ["Implementation loss", b.implementation_loss_db.toFixed(2) + " dB"],
      ["Margin", '<span class="' + (b.margin_db >= 0 ? "good" : "bad") + '">' + b.margin_db.toFixed(2) + " dB</span>"]];
    $("out").innerHTML = rows.map(r => "<tr><td>" + r[0] + "</td><td>" + r[1] + "</td></tr>").join("");
  } catch (e) { $("out").innerHTML = ""; $("err").textContent = e.message; }
}
document.querySelectorAll("input,select").forEach(e => { if (e.id !== "ex") e.addEventListener("input", calc); });
$("ex").addEventListener("change", e => load(e.target.value)); load(0);
</script></body></html>
"""


def build():
    fm, rg, ex = J("validation_formulas.json"), J("validation_range.json"), J("examples.json")
    ok = lambda b: "met" if b else "NOT met"
    checks = (
        f"<p><b>Formulas</b> against independent forms: path loss within {fm['fspl_max_diff_db']:.4f} dB, dish gain within "
        f"{fm['dish_gain_max_diff_db']:.3f} dB, uncoded BPSK/QPSK Eb/N0 {fm['ebn0_ber_1e-5_db']:.2f} dB at BER 1e-5 and "
        f"{fm['ebn0_ber_1e-6_db']:.2f} dB at 1e-6. Criteria {ok(fm['criteria_met'])}. These show the code implements the formulas, "
        f"not that the formulas describe a real link.<br><span class='src'>Source: <code>results/validation_formulas.json</code>.</span></p>"
        f"<p><b>Slant range against Skyfield</b>: {rg['n_samples']} ISS samples at 5 degrees elevation or more, largest difference "
        f"{rg['max_rel_diff'] * 100:.2f} percent, median {rg['median_rel_diff'] * 100:.2f} percent. Criterion (1 percent) {ok(rg['criteria_met'])}."
        f"<br><span class='src'>Source: <code>results/validation_range.json</code>.</span></p>")
    readme = (ROOT / "README.md").read_text()
    lim = readme.split("## Limits\n")[1].split("\n\nLicence")[0]
    bullets = [ln[2:].replace("`", "") for ln in lim.split("\n") if ln.startswith("- ")]
    limits = "".join("<li>" + html.escape(x) + "</li>" for x in bullets)
    ver = "0.1.0"
    js = (ROOT / "web" / "linkbudget.js").read_text()
    return (TEMPLATE.replace("@VERSION@", ver).replace("@CHECKS@", checks).replace("@LIMITS@", limits)
            .replace("@JS@", js).replace("@EXAMPLES@", json.dumps(ex)))


if __name__ == "__main__":
    out = build()
    if "--stdout" in sys.argv:
        sys.stdout.write(out)
    else:
        (ROOT / "docs").mkdir(exist_ok=True)
        (ROOT / "docs" / "index.html").write_text(out)
        print("wrote docs/index.html")
