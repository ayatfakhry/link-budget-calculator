# Link Budget Calculator

Version 0.1.0 (see `CHANGELOG.md`). Calculator in the browser: `docs/index.html` (no installation, works offline).

A radio link budget for a satellite-to-ground link: free-space path loss, EIRP, G/T, C/N0, Eb/N0 and margin. Python (standard library only) and the same formulas in JavaScript for the page. Open, no account, no cost.

## Use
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

Atmospheric gas, rain, scintillation, pointing, polarisation mismatch and implementation losses are inputs. The calculator does not estimate them.

## Validation
Criteria were written in the script headers before the first runs.
- **Formulas** (`scripts/validate_formulas.py`): path loss against the form 32.44 + 20 log10(d_km) + 20 log10(f_MHz) (within 0.01 dB), dish gain against 20 log10(D) + 20 log10(f_GHz) + 20.4 + 10 log10(eta) (within 0.05 dB), the Boltzmann constant in dBW/K/Hz, uncoded BPSK/QPSK Eb/N0 of 9.6 dB and 10.5 dB at BER 1e-5 and 1e-6 (within 0.1 dB), and Eb/N0 against a separate route in watts (within 1e-9 dB, 200 random cases). Met. These checks show the code implements the formulas it claims; they are not independent evidence that the formulas describe a real link.
- **Slant range against Skyfield** (`scripts/validate_range.py`): 457 samples of ISS passes over Cairo and Quito at elevation 5 degrees or more, three days from 2026-11-28. Criterion: within 1 percent. Met, largest difference 0.69 percent, median 0.09 percent. The spherical Earth causes the difference. Tromso contributes no samples (the ISS never reaches 5 degrees elevation there).
- **Browser code against Python** (`tests/test_core.py`): 300 random cases, every line within 1e-9 dB.

## Limits
- Free-space budget only. Real links also lose power to the atmosphere and rain, which grow with frequency and with lower elevation; enter your own values.
- Not checked against a measured link, a mission link budget or a vendor tool.
- Spherical Earth: slant range is within about 1 percent of the WGS84 value for the ISS passes tested.
- Noise: no feed-line loss before the LNA, no sky or Sun noise model. Put them in the antenna temperature.
- Modulation: only uncoded BPSK/QPSK has a built-in BER curve. No coding gain, fading margin or Doppler.
- The three examples use made-up but typical values and are not the parameters of any real mission.
- Not peer reviewed.

Licence: MIT.
