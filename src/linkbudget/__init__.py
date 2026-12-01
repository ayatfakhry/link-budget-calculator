"""Radio link budget for a satellite-to-ground link (free space, user-supplied extra losses)."""
from .core import (K_DBW, C, RE_KM, fspl_db, slant_range_km, dish_gain_dbi, system_noise_temp_k, link_budget,
                   ber_bpsk_qpsk, required_ebn0_db)

__version__ = "0.2.0"
__all__ = ["K_DBW", "C", "RE_KM", "fspl_db", "slant_range_km", "dish_gain_dbi", "system_noise_temp_k", "link_budget",
           "ber_bpsk_qpsk", "required_ebn0_db", "__version__"]
