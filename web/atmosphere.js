// Linear interpolation of the ITU-R loss tables in elevation, as numpy.interp does in src/linkbudget/passes.py.
(function (root) {
  function interp(x, xs, ys) {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[xs.length - 1]) return ys[ys.length - 1];
    let i = 1;
    while (xs[i] < x) i++;
    const t = (x - xs[i - 1]) / (xs[i] - xs[i - 1]);
    return ys[i - 1] + t * (ys[i] - ys[i - 1]);
  }
  const api = { interp };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.ATM = api;
})(typeof window !== "undefined" ? window : this);
