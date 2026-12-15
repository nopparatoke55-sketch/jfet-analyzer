"""N-channel JFET DC transfer model (Shockley equation, ideal saturation).

Scope (Lab 05):
    * one N-channel JFET
    * DC transfer characteristic I_D = f(V_GS)
    * V_P = V_GS(off) < 0 V

Units used everywhere in this project: mA, kOhm, V.
With mA and kOhm, V = I[mA] * R[kOhm], so no unit conversion is needed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


class ModelError(ValueError):
    """Raised when an input is outside the validated model domain."""


@dataclass(frozen=True)
class JfetParams:
    """Static parameters of one N-channel JFET.

    Attributes:
        idss_ma: Saturation drain current at V_GS = 0, in mA (> 0).
        vp_v:    Pinch-off voltage V_GS(off), in V (< 0 for N-channel).
    """

    idss_ma: float
    vp_v: float

    def validate(self) -> None:
        if not math.isfinite(self.idss_ma) or not math.isfinite(self.vp_v):
            raise ModelError("IDSS and VP must be finite numbers.")
        if self.idss_ma <= 0:
            raise ModelError(f"IDSS must be > 0 mA, got {self.idss_ma}.")
        if self.vp_v >= 0:
            raise ModelError(
                f"VP must be < 0 V for an N-channel JFET, got {self.vp_v}."
            )


def transfer_current(vgs_v: float, params: JfetParams) -> dict:
    """Return the drain current for one gate-source voltage.

    Regions:
        V_GS <= V_P      -> cutoff, I_D = 0
        V_P < V_GS <= 0  -> saturation (Shockley), I_D = IDSS*(1 - VGS/VP)^2
        V_GS > 0         -> outside the Lab 05 model, rejected

    Returns a dict so callers get the value, the region and a note together.
    """
    params.validate()
    if not math.isfinite(vgs_v):
        raise ModelError("VGS must be a finite number.")

    if vgs_v > 0:
        raise ModelError(
            f"VGS = {vgs_v:g} V is > 0 V, outside the Lab 05 N-channel JFET model."
        )
    if vgs_v <= params.vp_v:
        return {
            "vgs_v": vgs_v,
            "id_ma": 0.0,
            "region": "cutoff",
            "note": "VGS <= VP: channel pinched off, ID ~ 0.",
        }

    ratio = 1.0 - vgs_v / params.vp_v
    return {
        "vgs_v": vgs_v,
        "id_ma": params.idss_ma * ratio * ratio,
        "region": "saturation",
        "note": "Shockley model valid for VP <= VGS <= 0.",
    }


def transfer_curve(params: JfetParams, points: int = 101) -> list[dict]:
    """Sample the transfer characteristic from V_P to 0 V (inclusive)."""
    params.validate()
    if points < 2:
        raise ModelError("points must be >= 2 to draw a curve.")

    step = (0.0 - params.vp_v) / (points - 1)
    samples = []
    for index in range(points):
        vgs = params.vp_v + index * step
        if index == points - 1:
            vgs = 0.0  # avoid a tiny floating point residue at the last point
        samples.append(transfer_current(vgs, params))
    return samples
