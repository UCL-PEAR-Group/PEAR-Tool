"""Output shaft samples from a verified Study 30 cycle, in recorded row order."""
import numpy as np


LEAD_M = 0.012  # m/rev, direct TR12×12, motion.cpp::screw_move and Study 28.


def shaft_samples(case, data, phases):
    """Return angle from initial BDC [rad], signed speed [rpm] and alpha [rad/s²]."""
    travel = data["z_m"] - data["z_m"][0]
    omega = data["omega_rad_s"]
    if case["drive"] == "screw":
        angle = 2 * np.pi * travel / LEAD_M
    elif case["drive"] == "disc":
        # Study 29, motion.cpp::disc_move. The pin coordinates are r cos(theta)
        # and r sin(theta). v/omega retains the latter even when the recorded
        # piston position rounds to a dead centre. At rest the pin is on axis.
        radius = case["stroke_mm"] / 2000
        axial = radius - travel
        arm = np.divide(data["v_m_s"], omega, out=np.zeros_like(travel), where=omega != 0)
        if np.any(omega < 0) or not np.allclose(np.hypot(axial, arm), radius,
                                               rtol=1e-10, atol=1e-12):
            raise ValueError("Disc motion disagrees with the recorded stroke")
        angle = np.arctan2(np.abs(arm), axial)
        # The integer return boundary selects the second half-turn, including
        # the final 2π hold. Piston velocity alone cannot distinguish the holds.
        start_back = next(start for start, _, name in phases if name == "Return")
        angle[start_back:] = 2 * np.pi - angle[start_back:]
    else:
        raise ValueError("Unknown drive")
    return angle, omega * 30 / np.pi, data["alpha_rad_s2"]
