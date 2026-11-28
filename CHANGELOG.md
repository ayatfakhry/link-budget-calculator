# Changelog

## 0.1.0 (2026-11-28)

- First release: link budget arithmetic in Python (`src/linkbudget`) and the same formulas in the browser
  (`web/linkbudget.js`), with a calculator page in `docs/index.html`.
- Checks: formulas against independent forms of the same physics, slant range against Skyfield for ISS passes,
  and the browser code against the Python code on 300 random cases. Criteria are in the script headers.
- Three illustrative cases in `results/examples.json`.
