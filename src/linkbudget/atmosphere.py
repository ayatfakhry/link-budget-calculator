"""Slant-path atmospheric losses from the ITU-R models, through the open `itur` package (ITU-Rpy).

itur implements ITU-R P.676 (gases), P.840 (clouds), P.618 (rain and scintillation) and the maps they need
(P.453, P.836, P.837, P.839, P.1510, P.1511). Its authors validate it against the ITU-R validation examples;
that validation is theirs and is not repeated here (see README).

Losses are for a given percentage of an average year: p = 1 means the loss exceeded 1% of the time
(about 88 hours a year). Lower p means a rarer, larger loss and a more demanding link.

The extra noise from an absorbing atmosphere is added with the usual radiative-transfer form
T_extra = T_m (1 - 10^(-A/10)), with a mean medium temperature T_m = 275 K, a common choice when no
local value is known. It raises the antenna temperature, so a lossy atmosphere costs twice: less
signal and more noise.
"""
from __future__ import annotations

T_MEDIUM_K = 275.0


def slant_path_losses(lat_deg, lon_deg, freq_hz, elev_deg, p_percent, dish_m, efficiency=0.5):
    """Atmospheric attenuation (dB) on the slant path at a ground site: gases, clouds, rain, scintillation, total.

    Elevation must be at least 5 degrees (the ITU-R models are not meant for lower angles).
    """
    import itur  # optional dependency, imported here so the core package stays standard-library only

    if elev_deg < 5:
        raise ValueError("the ITU-R slant-path models are used here for elevations of 5 degrees or more")
    ag, ac, ar, as_, a = itur.atmospheric_attenuation_slant_path(
        lat_deg, lon_deg, freq_hz / 1e9, elev_deg, p_percent, dish_m, eta=efficiency, return_contributions=True)
    v = lambda q: float(q.value)  # noqa: E731
    return dict(gases_db=v(ag), clouds_db=v(ac), rain_db=v(ar), scintillation_db=v(as_), total_db=v(a))


def sky_noise_increase_k(attenuation_db, t_medium_k=T_MEDIUM_K):
    """Extra antenna noise temperature (K) from an absorbing atmosphere with total attenuation attenuation_db."""
    return t_medium_k * (1 - 10 ** (-attenuation_db / 10))
