"""N-channel JFET DC self-bias solver.

Circuit: gate grounded through R_G (I_G ~ 0), source resistor R_S, drain resistor R_D.

    V_G   = 0
    V_S   = I_D * R_S
    V_GS  = -I_D * R_S
    V_D   = V_DD - I_D * R_D
    V_DS  = V_DD - I_D * (R_D + R_S)

The operating point is the intersection of the self-bias line V_GS = -I_D*R_S
with the Shockley transfer curve. The solver uses bisection on

    f(I_D) = IDSS * (1 + I_D*R_S/VP)^2 - I_D

so the physical root is found without solving a quadratic and then guessing
which root is real. The bracket [0, min(IDSS, |VP|/R_S)] always contains the
saturation root when one exists, because f(0) = IDSS > 0 and
f(|VP|/R_S) = -|VP|/R_S < 0.

Units: mA, kOhm, V.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .jfet_model import JfetParams


class BiasError(ValueError):
    """Raised when the bias network inputs are not physically meaningful."""


@dataclass(frozen=True)
class BiasParams:
    """Self-bias circuit values (all in V / kOhm) plus the JFET parameters."""

    vdd_v: float
    rd_kohm: float
    rs_kohm: float
    jfet: JfetParams

    def validate(self) -> None:
        self.jfet.validate()
        for name, value in (
            ("VDD", self.vdd_v),
            ("RD", self.rd_kohm),
            ("RS", self.rs_kohm),
        ):
            if not math.isfinite(value):
                raise BiasError(f"{name} must be a finite number.")
        if self.vdd_v <= 0:
            raise BiasError(f"VDD must be > 0 V, got {self.vdd_v}.")
        if self.rd_kohm < 0:
            raise BiasError(f"RD must be >= 0 kOhm, got {self.rd_kohm}.")
        if self.rs_kohm <= 0:
            raise BiasError(f"RS must be > 0 kOhm, got {self.rs_kohm}.")


def _residual(id_ma: float, params: BiasParams) -> float:
    """Shockley current minus bias-line current, in mA."""
    ratio = 1.0 - (-id_ma * params.rs_kohm) / params.jfet.vp_v
    return params.jfet.idss_ma * ratio * ratio - id_ma


def solve_qpoint(
    params: BiasParams,
    tolerance_ma: float = 1e-10,
    max_iterations: int = 200,
) -> dict:
    """Find the DC operating point and classify the operating region.

    Returns a dict with either status "SATURATION" (valid Q-point), "WARNING"
    (the root exists but the saturation assumption fails) or "NO_VALID_ROOT".
    Callers must never treat a WARNING as a trusted Q-point.
    """
    params.validate()

    lower = 0.0
    upper = min(params.jfet.idss_ma, abs(params.jfet.vp_v) / params.rs_kohm)
    f_lower = _residual(lower, params)
    f_upper = _residual(upper, params)

    result = {
        "inputs": {
            "vdd_v": params.vdd_v,
            "rd_kohm": params.rd_kohm,
            "rs_kohm": params.rs_kohm,
            "idss_ma": params.jfet.idss_ma,
            "vp_v": params.jfet.vp_v,
        },
        "iterations": 0,
    }

    if upper <= 0 or f_lower * f_upper > 0:
        result.update(
            {
                "status": "NO_VALID_ROOT",
                "idq_ma": None,
                "vgsq_v": None,
                "vdsq_v": None,
                "region": "unknown",
                "message": (
                    "No self-bias intersection exists inside VP <= VGS <= 0. "
                    "Check RS and VP: the bias line misses the transfer curve."
                ),
            }
        )
        return result

    for iteration in range(1, max_iterations + 1):
        middle = 0.5 * (lower + upper)
        f_middle = _residual(middle, params)
        if abs(f_middle) < tolerance_ma or (upper - lower) < 1e-12:
            result["iterations"] = iteration
            break
        if f_lower * f_middle <= 0:
            upper, f_upper = middle, f_middle
        else:
            lower, f_lower = middle, f_middle
    else:
        result["iterations"] = max_iterations
        middle = 0.5 * (lower + upper)

    idq = middle
    vgsq = -idq * params.rs_kohm
    vdsq = params.vdd_v - idq * (params.rd_kohm + params.rs_kohm)
    saturation_limit = vgsq - params.jfet.vp_v

    result.update(
        {
            "idq_ma": idq,
            "vgsq_v": vgsq,
            "vdsq_v": vdsq,
            "vd_v": params.vdd_v - idq * params.rd_kohm,
            "vs_v": idq * params.rs_kohm,
            "vds_min_v": saturation_limit,
        }
    )

    if vdsq <= 0:
        result.update(
            {
                "status": "WARNING",
                "region": "invalid (VDS <= 0)",
                "message": (
                    "VDS <= 0 V: the transistor is not biased in saturation. "
                    "Shockley saturation model not applicable."
                ),
            }
        )
    elif vdsq < saturation_limit:
        result.update(
            {
                "status": "WARNING",
                "region": "ohmic/triode",
                "message": (
                    f"VDS = {vdsq:.3f} V < VGS - VP = {saturation_limit:.3f} V: "
                    "device is in the ohmic region, so the saturation model "
                    "is not applicable."
                ),
            }
        )
    else:
        result.update(
            {
                "status": "SATURATION",
                "region": "saturation",
                "message": "Valid Q-point: VDS >= VGS - VP and VP <= VGS <= 0.",
            }
        )
    return result
