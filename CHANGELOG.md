# Changelog

## 0.2.0 (2026-12-01)

- Atmospheric losses from the ITU-R models through `itur` (`linkbudget.atmosphere`): gases, clouds, rain,
  scintillation and the extra sky noise they bring; precomputed for three sites, two bands and three exceedance
  levels (`scripts/atmosphere_tables.py`, `results/atmosphere.json`).
- Margin, data volume and Doppler over real passes (`linkbudget.passes`, `scripts/passes.py`, `results/passes.json`),
  with a range-rate check whose planned criterion failed and is reported as such, plus a finer repeat labelled post-hoc.
- Calculator page rebuilt (`docs/index.html`): site and ITU-R loss selection, margin against elevation, signal ladder,
  pass results, checks. Streamlit version in `dashboard/app.py`.
- Fix: the page always showed version 0.1.0 (it was typed into the builder); it now reads the package version.
- README updated: the atmosphere is no longer only an input; new limits for the ITU-R scope.

## 0.1.0 (2026-11-28)

- First release: link budget arithmetic in Python (`src/linkbudget`) and the same formulas in the browser
  (`web/linkbudget.js`), with a calculator page in `docs/index.html`.
- Checks: formulas against independent forms of the same physics, slant range against Skyfield for ISS passes,
  and the browser code against the Python code on 300 random cases. Criteria are in the script headers.
- Three illustrative cases in `results/examples.json`.
