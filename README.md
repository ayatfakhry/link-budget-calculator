# Link Budget Calculator

Version 0.2.0 (see `CHANGELOG.md`). Calculator in the browser: `docs/index.html` (no installation, works offline; on GitHub Pages at https://ayatfakhry.github.io/link-budget-calculator/ once Pages serves `docs/`). Interactive Python version: `streamlit run dashboard/app.py`.

A radio link budget for a satellite-to-ground link: free-space path loss, EIRP, G/T, C/N0, Eb/N0 and margin, plus (since v0.2.0) atmospheric losses from the ITU-R models at three ground sites and the margin, data volume and Doppler shift over real passes. The core is Python standard library only, with the same formulas in JavaScript for the page; the atmosphere uses the open `itur` package and the passes use Skyfield. Open, no account, no cost.

## Use
The core needs only the Python standard library. For the atmosphere, the passes, the tests and the dashboards:
`pip install -r requirements-dev.txt -r requirements-dashboard.txt`. Rebuild the results with `python scripts/atmosphere_tables.py`,
`python scripts/passes.py` and `python dashboard/build.py`.

```python
from linkbudget import link_budget, required_ebn0_db, dish_gain_dbi, system_noise_temp_k
b = link_budget(tx_power_w=2, tx_gain_dbi=6, tx_loss_db=1, freq_hz=2.2e9, alt_km=550, elev_deg=10,
                other_losses_db=2, rx_gain_dbi=dish_gain_dbi(3.0, 2.2e9, 0.55),
                system_temp_k=system_noise_temp_k(150, 0.8), data_rate_bps=1e6,
                required_ebn0_db=required_ebn0_db(1e-5), implementation_loss_db=2)
print(b["ebn0_db"], b["margin_db"])
```
Or open `docs/index.html`, pick an example and change the numbers.

## What it computes
- Slant range from altitude and elevation (spherical Earth, equatorial radius 6378.137 km), or a distance you give.
- Free-space path loss `20 log10(4 pi d f / c)`.
- Parabolic dish gain `eta (pi D f / c)^2`.
- System noise temperature: antenna temperature plus the LNA noise temperature from its noise figure (290 K reference).
- EIRP, received power, G/T, C/N0 = P_rx - k - 10 log10(T), Eb/N0 = C/N0 - 10 log10(R_b), margin = Eb/N0 - required - implementation loss.
- Uncoded BPSK/QPSK: bit error rate `0.5 erfc(sqrt(Eb/N0))` and the Eb/N0 needed for a target BER. For coded links enter the required Eb/N0 of your modem.

Pointing, polarisation mismatch and implementation losses are inputs. Atmospheric losses are either an input or, for three sites, taken from the ITU-R models (next section).

## Atmosphere (v0.2.0)
`linkbudget.atmosphere.slant_path_losses()` gives the gas, cloud, rain and scintillation losses on the slant path for a site, frequency, elevation and the percentage of an average year for which the loss is exceeded, through `itur` (ITU-R P.618, P.676, P.840 and the maps they use). The extra antenna noise of an absorbing atmosphere is added as `T_m (1 - 10^(-A/10))` with T_m = 275 K, so a lossy atmosphere costs signal and adds noise. `scripts/atmosphere_tables.py` precomputes the losses for Cairo, Quito and Tromso, the S-band and X-band examples, p = 1, 0.1 and 0.01 %, elevations 5 to 89 degrees (`results/atmosphere.json`); the page interpolates in that table, since the ITU-R models cannot run in a browser.

Losses exceeded 0.1 % of the year at 10 degrees elevation, X band (8.2 GHz): Cairo 1.65 dB, Tromso 1.57 dB, Quito 4.38 dB (3.22 dB of it rain). At this low elevation tropospheric scintillation is the largest part in Cairo (1.26 dB). The UHF example is left out (at 437 MHz the ionosphere, which these models do not cover, matters more), and at S band the tropospheric scintillation term is not included, because the ITU-R P.618 method is specified from 4 GHz upward.

## Passes (v0.2.0)
`scripts/passes.py` runs the S-band and X-band examples over 3 days of real passes of a satellite in the ISS orbit (the frozen TLE in `tests/iss.tle`, about 420 km) over Cairo, every 10 s above 5 degrees elevation (`results/passes.json`):

| Link | Passes | Time with link up | Data volume | Lowest margin, free space | Lowest margin, ITU-R 0.1 % | Largest Doppler |
|---|---:|---:|---:|---:|---:|---:|
| S band, 2.2 GHz, 1 Mbit/s | 14 | 91 min | 5.5 Gbit | 9.37 dB | 8.45 dB | 50.2 kHz |
| X band, 8.2 GHz, 10 Mbit/s | 14 | 91 min | 54.8 Gbit | 11.59 dB | 4.81 dB | 187.2 kHz |

Both links close on every sample of every pass, even with the losses exceeded 0.1 % of the year, so the data volume is set by the visibility, not the margin. In X band the atmosphere lowers the lowest margin by 6.8 dB.

## Validation
Criteria were written in the script headers before the first runs.
- **Formulas** (`scripts/validate_formulas.py`): path loss against the form 32.44 + 20 log10(d_km) + 20 log10(f_MHz) (within 0.01 dB), dish gain against 20 log10(D) + 20 log10(f_GHz) + 20.4 + 10 log10(eta) (within 0.05 dB), the Boltzmann constant in dBW/K/Hz, uncoded BPSK/QPSK Eb/N0 of 9.6 dB and 10.5 dB at BER 1e-5 and 1e-6 (within 0.1 dB), and Eb/N0 against a separate route in watts (within 1e-9 dB, 200 random cases). Met. These checks show the code implements the formulas it claims; they are not independent evidence that the formulas describe a real link.
- **Slant range against Skyfield** (`scripts/validate_range.py`): 457 samples of ISS passes over Cairo and Quito at elevation 5 degrees or more, three days from 2026-11-28. Criterion: within 1 percent. Met, largest difference 0.69 percent, median 0.09 percent. The spherical Earth causes the difference. Tromso contributes no samples (the ISS never reaches 5 degrees elevation there).
- **Browser code against Python** (`tests/test_core.py`): 300 random cases, every line within 1e-9 dB. The table interpolation used by the page is checked against numpy in `tests/test_v020.py`.
- **Range rate, which sets the Doppler shift** (`scripts/passes.py`): Skyfield's range rate against a central difference of its own range. The criterion written before the run (within 1 m/s with 10 s steps) failed, with 25 m/s: a difference over plus or minus 10 s is too coarse near the closest point of a pass, so the check was badly designed rather than the range rate wrong. Repeated afterwards with 0.5 s steps and labelled post-hoc: largest difference 0.062 m/s over 3718 samples.
- **ITU-R models**: not re-validated here. The `itur` authors validate the package against the ITU-R validation examples; that validation is theirs.

## Limits
- Atmospheric losses come from the ITU-R statistical models for three sites only, two bands and three exceedance levels; elsewhere, enter your own values. They are long-term statistics, not a forecast for a given day. No ionospheric effects.
- Not checked against a measured link, a mission link budget or a vendor tool.
- Spherical Earth: slant range is within about 1 percent of the WGS84 value for the ISS passes tested.
- Noise: the sky noise of an absorbing atmosphere is added with a fixed medium temperature of 275 K; no feed-line loss before the LNA, no Sun or Moon noise. Put them in the antenna temperature.
- Modulation: only uncoded BPSK/QPSK has a built-in BER curve. No coding gain or fading margin. Doppler is reported over passes, not corrected.
- The pass analysis uses the ISS orbit as an example LEO orbit (about 420 km), while the fixed examples assume 500 to 550 km.
- The three examples use made-up but typical values and are not the parameters of any real mission.
- Not peer reviewed.

Licence: MIT.
