// Link budget arithmetic: the same formulas as src/linkbudget/core.py. Units: dBW, dBi, dB, K, Hz, km.
(function (root) {
  const C = 299792458.0, KJ = 1.380649e-23, KDBW = 10 * Math.log10(KJ), RE = 6378.137, T0 = 290.0;
  const log10 = Math.log10;
  function fsplDb(dKm, f) { return 20 * log10(4 * Math.PI * dKm * 1000 * f / C); }
  function slantRangeKm(alt, elev) {
    const e = elev * Math.PI / 180, r = RE + alt;
    return Math.sqrt(r * r - Math.pow(RE * Math.cos(e), 2)) - RE * Math.sin(e);
  }
  function dishGainDbi(D, f, eta) { return 10 * log10(eta * Math.pow(Math.PI * D * f / C, 2)); }
  function systemNoiseTempK(tant, nf) { return tant + T0 * (Math.pow(10, nf / 10) - 1); }
  function erfc(x) {  // complementary error function, W. J. Cody style rational approximation via series/continued fraction
    const z = Math.abs(x);
    let r;
    if (z < 2.5) {  // Taylor series of erf
      let sum = z, term = z;
      for (let n = 1; n < 200; n++) { term *= -z * z / n; const add = term / (2 * n + 1); sum += add; if (Math.abs(add) < 1e-17) break; }
      r = 1 - 2 / Math.sqrt(Math.PI) * sum;
    } else {  // continued fraction for erfc
      let f = 0;
      for (let k = 60; k >= 1; k--) f = k / 2 / (z + f);
      r = Math.exp(-z * z) / Math.sqrt(Math.PI) / (z + f);
    }
    return x >= 0 ? r : 2 - r;
  }
  function berBpskQpsk(ebn0Db) { return 0.5 * erfc(Math.sqrt(Math.pow(10, ebn0Db / 10))); }
  function requiredEbn0Db(ber) {
    let lo = -5, hi = 30;
    for (let i = 0; i < 80; i++) { const mid = (lo + hi) / 2; if (berBpskQpsk(mid) > ber) lo = mid; else hi = mid; }
    return (lo + hi) / 2;
  }
  function linkBudget(p) {
    let d = p.distance_km;
    if (d === undefined || d === null) {
      if (p.alt_km == null || p.elev_deg == null) throw new Error("give distance_km, or alt_km and elev_deg");
      d = slantRangeKm(p.alt_km, p.elev_deg);
    }
    if (!(p.tx_power_w > 0 && p.freq_hz > 0 && p.data_rate_bps > 0 && p.system_temp_k > 0 && d > 0))
      throw new Error("power, frequency, data rate, system temperature and distance must be positive");
    const txl = p.tx_loss_db || 0, other = p.other_losses_db || 0, impl = p.implementation_loss_db || 0;
    const pdbw = 10 * log10(p.tx_power_w), eirp = pdbw + p.tx_gain_dbi - txl, path = fsplDb(d, p.freq_hz);
    const prx = eirp - path - other + p.rx_gain_dbi, gt = p.rx_gain_dbi - 10 * log10(p.system_temp_k);
    const cn0 = prx - KDBW - 10 * log10(p.system_temp_k), ebn0 = cn0 - 10 * log10(p.data_rate_bps);
    const out = { distance_km: d, tx_power_dbw: pdbw, eirp_dbw: eirp, fspl_db: path, other_losses_db: other, rx_power_dbw: prx,
      g_over_t_dbk: gt, c_over_n0_dbhz: cn0, ebn0_db: ebn0, required_ebn0_db: p.required_ebn0_db,
      implementation_loss_db: impl, margin_db: ebn0 - p.required_ebn0_db - impl };
    if (p.bandwidth_hz) out.c_over_n_db = cn0 - 10 * log10(p.bandwidth_hz);
    return out;
  }
  const api = { KDBW, fsplDb, slantRangeKm, dishGainDbi, systemNoiseTempK, berBpskQpsk, requiredEbn0Db, linkBudget };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.LB = api;
})(typeof window !== "undefined" ? window : this);
