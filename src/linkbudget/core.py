"""Link budget arithmetic. Every function is a textbook formula; nothing here is fitted.

Conventions: powers in dBW, gains in dBi, losses as positive dB, temperatures in kelvin, frequency in Hz,
distance in km. The extra losses (atmosphere, rain, pointing, polarisation, implementation) are inputs: this
code does not estimate them.
"""
from __future__ import annotations

import math

C = 299_792_458.0                      # speed of light, m/s (exact)
K_J_PER_K = 1.380649e-23               # Boltzmann constant, J/K (exact, SI 2019)
K_DBW = 10 * math.log10(K_J_PER_K)     # dBW/K/Hz, about -228.6
RE_KM = 6378.137                       # WGS84 equatorial radius, km; a spherical Earth is assumed
T0 = 290.0                             # reference temperature for noise figure, K


def fspl_db(distance_km: float, freq_hz: float) -> float:
    """Free-space path loss, 20 log10(4 pi d f / c)."""
    return 20 * math.log10(4 * math.pi * distance_km * 1000.0 * freq_hz / C)


def slant_range_km(alt_km: float, elev_deg: float, re_km: float = RE_KM) -> float:
    """Distance from a ground station to a satellite at altitude alt_km seen at elevation elev_deg (spherical Earth)."""
    e = math.radians(elev_deg)
    r = re_km + alt_km
    return math.sqrt(r * r - (re_km * math.cos(e)) ** 2) - re_km * math.sin(e)


def dish_gain_dbi(diameter_m: float, freq_hz: float, efficiency: float = 0.55) -> float:
    """Gain of a circular aperture, eta (pi D f / c)^2 in dBi."""
    return 10 * math.log10(efficiency * (math.pi * diameter_m * freq_hz / C) ** 2)


def system_noise_temp_k(antenna_temp_k: float, lna_noise_figure_db: float) -> float:
    """System noise temperature referred to the LNA input: antenna temperature plus LNA noise temperature.

    Feed-line loss before the LNA is not modelled; put it in the antenna temperature if it matters.
    """
    return antenna_temp_k + T0 * (10 ** (lna_noise_figure_db / 10) - 1)


def ber_bpsk_qpsk(ebn0_db: float) -> float:
    """Bit error rate of uncoded coherent BPSK or QPSK in AWGN: 0.5 erfc(sqrt(Eb/N0))."""
    return 0.5 * math.erfc(math.sqrt(10 ** (ebn0_db / 10)))


def required_ebn0_db(target_ber: float) -> float:
    """Eb/N0 (dB) at which uncoded BPSK/QPSK reaches target_ber, by bisection."""
    lo, hi = -5.0, 30.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if ber_bpsk_qpsk(mid) > target_ber:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def link_budget(*, tx_power_w, tx_gain_dbi, tx_loss_db=0.0, freq_hz, distance_km=None, alt_km=None, elev_deg=None,
                other_losses_db=0.0, rx_gain_dbi, system_temp_k, data_rate_bps, required_ebn0_db,
                implementation_loss_db=0.0, bandwidth_hz=None):
    """Compute the budget. Give either distance_km or (alt_km, elev_deg). Returns a dict of every line."""
    if distance_km is None:
        if alt_km is None or elev_deg is None:
            raise ValueError("give distance_km, or alt_km and elev_deg")
        distance_km = slant_range_km(alt_km, elev_deg)
    if tx_power_w <= 0 or freq_hz <= 0 or data_rate_bps <= 0 or system_temp_k <= 0 or distance_km <= 0:
        raise ValueError("power, frequency, data rate, system temperature and distance must be positive")
    p_dbw = 10 * math.log10(tx_power_w)
    eirp = p_dbw + tx_gain_dbi - tx_loss_db
    path = fspl_db(distance_km, freq_hz)
    prx = eirp - path - other_losses_db + rx_gain_dbi          # received carrier power, dBW
    gt = rx_gain_dbi - 10 * math.log10(system_temp_k)
    cn0 = prx - K_DBW - 10 * math.log10(system_temp_k)         # dB-Hz
    ebn0 = cn0 - 10 * math.log10(data_rate_bps)
    margin = ebn0 - required_ebn0_db - implementation_loss_db
    out = dict(distance_km=distance_km, tx_power_dbw=p_dbw, eirp_dbw=eirp, fspl_db=path, other_losses_db=other_losses_db,
               rx_power_dbw=prx, g_over_t_dbk=gt, c_over_n0_dbhz=cn0, ebn0_db=ebn0, required_ebn0_db=required_ebn0_db,
               implementation_loss_db=implementation_loss_db, margin_db=margin)
    if bandwidth_hz:
        out["c_over_n_db"] = cn0 - 10 * math.log10(bandwidth_hz)
    return out
