"""Unified DC Q-point solver for Lab 06 (JFET, d-MOSFET, e-MOSFET).

Supported bias topologies (9 required EE cases):
  JFET      : fixed, self, divider
  d-MOSFET  : fixed, self, divider
  e-MOSFET  : fixed, divider, feedback (drain-to-gate)

All currents are in mA, resistances in kOhm, voltages in V, K in mA/V^2.
Every topology can be written as one bias relation in the VGS-ID plane:

    VGS = V0 - ID * R_eff

    fixed    : V0 = VG,             R_eff = 0
    self     : V0 = 0,              R_eff = RS
    divider  : V0 = VDD*R2/(R1+R2), R_eff = RS
    feedback : V0 = VDD,            R_eff = RD   (VG = VD, VS = 0)

The device transfer curve is monotonically increasing above threshold and the
bias relation is monotonically decreasing in VGS, so the intersection in the
valid range is unique and can be bracketed and solved by bisection without
choosing between quadratic roots.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from .cases import FIELD_META, SUPPORTED_COMBOS

DEVICES = ("JFET", "d-MOSFET", "e-MOSFET")
BIASES = ("fixed", "self", "divider", "feedback")


def _finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _required_fields(device: str, bias: str) -> list[str]:
    fields = ["vdd", "rd"]
    if bias in ("self", "divider"):
        fields.append("rs")
    if bias == "divider":
        fields.extend(["r1", "r2"])
    if bias == "fixed":
        fields.append("vg")
    if device in ("JFET", "d-MOSFET"):
        fields.extend(["idss", "vp"])
    else:
        fields.extend(["vt", "k"])
    return fields


def validate_inputs(device: str, bias: str, params: dict) -> tuple[list[str], dict]:
    errors: list[str] = []
    if device not in DEVICES:
        errors.append(f"Unsupported device '{device}'.")
    if bias not in BIASES:
        errors.append(f"Unsupported bias method '{bias}'.")
    if errors:
        return errors, {}

    if (device, bias) not in SUPPORTED_COMBOS:
        errors.append(
            f"Combination {device} + {bias} is not part of the Lab 06 scope (EE01-EE09)."
        )

    clean: dict[str, float] = {}
    for name in _required_fields(device, bias):
        value = _finite(params.get(name))
        if value is None:
            meta = FIELD_META.get(name, {})
            errors.append(f"{meta.get('label', name)} must be a finite number.")
            continue
        clean[name] = value

    if errors:
        return errors, clean

    if clean["vdd"] <= 0:
        errors.append("VDD must be > 0 V.")
    if clean["rd"] < 0:
        errors.append("RD must be >= 0 kOhm.")
    if bias == "feedback" and clean["rd"] <= 0:
        errors.append("RD must be > 0 kOhm for drain-to-gate feedback bias.")
    if bias in ("self", "divider") and clean["rs"] <= 0:
        errors.append("RS must be > 0 kOhm for self-bias / voltage-divider bias.")
    if bias == "divider":
        if clean["r1"] <= 0 or clean["r2"] <= 0:
            errors.append("R1 and R2 must be > 0 kOhm.")
    if device in ("JFET", "d-MOSFET"):
        if clean["idss"] <= 0:
            errors.append("IDSS must be > 0 mA.")
        if clean["vp"] >= 0:
            errors.append("VP = VGS(off) must be < 0 V for N-channel JFET / d-MOSFET.")
    else:
        if clean["vt"] <= 0:
            errors.append("VT must be > 0 V for an N-channel enhancement MOSFET.")
        if clean["k"] <= 0:
            errors.append("K must be > 0 mA/V^2.")
    return errors, clean


def device_current(device: str, vgs: float, params: dict) -> float:
    """Drain current from the device transfer equation (saturation model)."""
    if device in ("JFET", "d-MOSFET"):
        vp = params["vp"]
        if vgs <= vp:
            return 0.0
        ratio = 1.0 - vgs / vp
        return params["idss"] * ratio * ratio
    vt = params["vt"]
    if vgs <= vt:
        return 0.0
    delta = vgs - vt
    return params["k"] * delta * delta


def _bisection(
    func: Callable[[float], float],
    lo: float,
    hi: float,
    x_tol: float = 1e-11,
    f_tol: float = 1e-11,
    max_iter: int = 200,
) -> float:
    f_lo = func(lo)
    f_hi = func(hi)
    if abs(f_lo) <= f_tol:
        return lo
    if abs(f_hi) <= f_tol:
        return hi
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        f_mid = func(mid)
        if abs(f_mid) <= f_tol or (hi - lo) <= x_tol:
            return mid
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def _threshold(device: str, params: dict) -> tuple[str, float]:
    if device in ("JFET", "d-MOSFET"):
        return "VP", params["vp"]
    return "VT", params["vt"]


def _fmt(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def _build_graphs(
    device: str,
    bias: str,
    params: dict,
    values: dict,
    cutoff: bool,
) -> dict:
    vgsq = values["vgsq_v"]
    idq = values["idq_ma"]
    vdsq = values["vdsq_v"]
    vg_node = values["vg_v"]
    threshold_name, threshold = _threshold(device, params)

    # ---- Transfer characteristic + bias line (VGS - ID plane) ----
    if device in ("JFET", "d-MOSFET"):
        vp = params["vp"]
        span = abs(vp)
        low_candidates = [vp, vgsq]
        high_candidates = [0.0, vgsq]
        if bias in ("fixed", "divider"):
            low_candidates.append(vg_node)
            high_candidates.append(vg_node)
        xmin = min(low_candidates) - 0.08 * span
        xmax = max(high_candidates)
        xmax += 0.08 * span if xmax <= 0 else 0.12 * span
    else:
        vt = params["vt"]
        low_candidates = [0.0, vgsq]
        if bias in ("fixed", "divider"):
            low_candidates.append(vg_node)
        xmin = min(low_candidates)
        if xmin < 0:
            xmin -= 0.12 * max(vt, abs(xmin))
        xmax = max(
            1.6 * vt,
            vgsq * 1.2 if vgsq > 0 else 0.0,
            vg_node * 1.15 if vg_node > 0 else 0.0,
            1.0,
        )

    samples_x: list[float] = []
    samples_y: list[float] = []
    if device == "JFET":
        draw_max = min(xmax, 0.0)
        draw_min = max(xmin, params["vp"])
        n = 121
        for i in range(n):
            x = draw_min + (draw_max - draw_min) * i / (n - 1)
            samples_x.append(round(x, 5))
            samples_y.append(round(device_current(device, x, params), 6))
    else:
        n = 161
        for i in range(n):
            x = xmin + (xmax - xmin) * i / (n - 1)
            samples_x.append(round(x, 5))
            samples_y.append(round(device_current(device, x, params), 6))

    ymax = max(samples_y + [idq, 0.0])
    if ymax <= 0:
        ymax = 1.0
    ymax *= 1.12

    # Bias relation in VGS - ID plane
    if bias == "fixed":
        bias_line = [[vg_node, 0.0], [vg_node, ymax]]
    else:
        if bias == "self":
            v0, r_eff = 0.0, params["rs"]
        elif bias == "divider":
            v0, r_eff = vg_node, params["rs"]
        else:  # feedback
            v0, r_eff = params["vdd"], params["rd"]
        bias_line = [
            [xmin, (v0 - xmin) / r_eff],
            [xmax, (v0 - xmax) / r_eff],
        ]

    bias_labels = {
        "fixed": "V_GS = V_G",
        "self": "V_GS = -I_D*R_S",
        "divider": "V_GS = V_G - I_D*R_S",
        "feedback": "V_GS = V_DD - I_D*R_D",
    }
    transfer = {
        "xs": samples_x,
        "ys": samples_y,
        "bias_line": [[round(a, 5), round(b, 6)] for a, b in bias_line],
        "q": {"x": vgsq, "y": idq},
        "xlim": [xmin, xmax],
        "ylim": [0.0, ymax],
        "xlabel": "V_GS (V)",
        "ylabel": "I_D (mA)",
        "curve_label": (
            "Shockley curve: I_D = I_DSS(1 - V_GS/V_P)^2"
            if device in ("JFET", "d-MOSFET")
            else "Square-law curve: I_D = K(V_GS - V_T)^2"
        ),
        "bias_label": bias_labels[bias],
    }
    if device == "JFET" and xmax > 0:
        transfer["shade_from_x"] = 0.0
        transfer["shade_label"] = "V_GS > 0: outside JFET model"

    # ---- DC Drain Load Line (VDS - ID plane) ----
    rs_eff = params.get("rs", 0.0) if bias in ("self", "divider") else 0.0
    rd_total = params["rd"] + rs_eff
    vdd = params["vdd"]
    if rd_total > 0:
        y_intercept = vdd / rd_total
        load_line = [[0.0, y_intercept], [vdd, 0.0]]
    else:
        y_intercept = max(idq, 1.0)
        load_line = [[vdd, 0.0], [vdd, max(idq * 1.2, 1.0)]]

    load_ymax = max(y_intercept, idq, 0.5) * 1.15
    load_xmin = min(0.0, vdsq) - (0.08 * vdd if vdsq < 0 else 0.0)
    load_xmax = max(vdd, vdsq, 0.1) * 1.05
    load = {
        "line": [[round(a, 5), round(b, 6)] for a, b in load_line],
        "q": {"x": vdsq, "y": idq},
        "xlim": [load_xmin, load_xmax],
        "ylim": [0.0, load_ymax],
        "xlabel": "V_DS (V)",
        "ylabel": "I_D (mA)",
        "line_label": "DC load line: V_DS = V_DD - I_D(R_D + R_S)",
    }
    return {"transfer": transfer, "load": load}


def solve_case(device: str, bias: str, params: dict, case_id: str | None = None) -> dict:
    """Validate inputs and solve one FET bias operating point."""
    errors, p = validate_inputs(device, bias, params)
    if errors:
        return {
            "case_id": case_id,
            "device": device,
            "bias": bias,
            "status": "INPUT_INVALID",
            "region": "invalid_input",
            "message": "Invalid input: " + " ".join(errors),
            "errors": errors,
            "values": None,
            "steps": [],
            "graphs": None,
        }

    threshold_name, threshold = _threshold(device, p)
    vdd = p["vdd"]
    rd = p["rd"]
    rs_eff = p["rs"] if bias in ("self", "divider") else 0.0

    # Bias line parameters: VGS = V0 - ID * R_eff
    if bias == "fixed":
        v0 = p["vg"]
        r_eff = 0.0
        vg_div = None
    elif bias == "self":
        v0 = 0.0
        r_eff = p["rs"]
        vg_div = 0.0
    elif bias == "divider":
        vg_div = vdd * p["r2"] / (p["r1"] + p["r2"])
        v0 = vg_div
        r_eff = p["rs"]
    else:  # feedback
        v0 = vdd
        r_eff = p["rd"]
        vg_div = None

    steps: list[str] = []
    if device in ("JFET", "d-MOSFET"):
        steps.append(
            f"Device model: ID = IDSS(1 - VGS/VP)^2 = {_fmt(p['idss'])}"
            f"(1 - VGS/({_fmt(p['vp'])}))^2 mA"
        )
    else:
        steps.append(
            f"Device model: ID = K(VGS - VT)^2 = {_fmt(p['k'])}"
            f"(VGS - {_fmt(p['vt'])})^2 mA"
        )

    if bias == "fixed":
        steps.append(f"Fixed bias: VGS = VG = {_fmt(p['vg'])} V (source grounded)")
    elif bias == "self":
        steps.append(
            f"Self-bias: VG = 0 V, VGS = -ID*RS = -{_fmt(rs_eff)}*ID"
        )
    elif bias == "divider":
        steps.append(
            f"Voltage divider: VG = VDD*R2/(R1+R2) = {_fmt(vdd)}*{_fmt(p['r2'])}"
            f"/({_fmt(p['r1'])}+{_fmt(p['r2'])}) = {_fmt(vg_div)} V"
        )
        steps.append(
            f"Bias relation: VGS = VG - ID*RS = {_fmt(vg_div)} - {_fmt(rs_eff)}*ID"
        )
    else:
        steps.append(
            f"Drain-to-gate feedback: VG = VD = VDD - ID*RD = {_fmt(vdd)} - {_fmt(rd)}*ID"
        )
        steps.append("Source grounded (RS = 0) so VGS = VD = VDD - ID*RD")

    cutoff = False
    model_limit = False
    if r_eff == 0.0:
        vgs = v0
        if vgs <= threshold + 1e-12:
            cutoff = True
            idq = 0.0
        else:
            idq = device_current(device, vgs, p)
    else:
        if v0 <= threshold + 1e-12:
            cutoff = True
            vgs = v0
            idq = 0.0
        else:
            def residual(v: float) -> float:
                return device_current(device, v, p) - (v0 - v) / r_eff

            vgs = _bisection(residual, threshold, v0)
            idq = device_current(device, vgs, p)

    if cutoff:
        steps.append(
            f"VGS = {_fmt(vgs)} V <= {threshold_name} = {_fmt(threshold)} V "
            f"=> Cutoff: ID = 0.000 mA"
        )
    elif r_eff == 0.0:
        steps.append(
            f"VGS = {_fmt(vgs)} V; ID = {_fmt(idq)} mA "
            f"(device equation evaluated at VGS)"
        )
    else:
        steps.append(
            f"Solve device equation with bias relation by bisection "
            f"(unique root in {threshold_name} < VGS <= {_fmt(v0)} V): "
            f"IDQ = {_fmt(idq)} mA, VGSQ = {_fmt(vgs)} V"
        )

    # Node voltages
    if cutoff:
        vs = 0.0
        vd = vdd
        if bias == "fixed":
            vg_node = p["vg"]
        elif bias == "divider":
            vg_node = vg_div
        elif bias == "feedback":
            vg_node = vd
        else:
            vg_node = 0.0
        vgs = vg_node - vs
        vds = vd - vs
    else:
        vs = idq * rs_eff
        vd = vdd - idq * rd
        if bias == "fixed":
            vg_node = p["vg"]
        elif bias == "divider":
            vg_node = vg_div
        elif bias == "feedback":
            vg_node = vd
        else:
            vg_node = 0.0
        vgs = vg_node - vs
        vds = vd - vs

    limiting = vgs - threshold  # VGS - VP or VGS - VT

    # Physical-root guard (defensive): a root must lie in the model interval and
    # satisfy both the device equation and the bias relation. For the validated
    # monotonically increasing/decreasing pair this is always true when a root
    # is reported, but never certify a point without checking it.
    if cutoff:
        root_physical = True
    elif r_eff == 0.0:
        root_physical = abs(device_current(device, vgs, p) - idq) <= 1e-6 * max(1.0, idq)
    else:
        scale = max(1.0, idq)
        root_physical = (
            threshold - 1e-9 <= vgs <= v0 + 1e-9
            and abs(device_current(device, vgs, p) - idq) <= 1e-6 * scale
            and abs((v0 - vgs) / r_eff - idq) <= 1e-6 * scale
        )

    # Status classification (ER-02: never certify outside the model)
    if cutoff:
        status = "CUTOFF"
        region = "cutoff"
        message = (
            f"Cutoff: VGS = {_fmt(vgs)} V <= {threshold_name} = {_fmt(threshold)} V, "
            "so the channel is off and ID = 0 mA."
        )
        model_valid = True
    elif not root_physical:
        status = "NO_PHYSICAL_ROOT"
        region = "no_physical_root"
        message = (
            "No physical root: the solved VGS is outside the valid device interval "
            "or does not satisfy the device and bias equations simultaneously."
        )
        model_valid = False
    elif device == "JFET" and vgs > 1e-9:
        status = "WARNING"
        region = "model_limit (VGS > 0)"
        message = (
            f"Model limit: VGS = {_fmt(vgs)} V > 0 V. An N-channel JFET gate junction "
            "would be forward-biased; this is outside the Lab 06 Shockley model range "
            "(VP <= VGS <= 0), so the computed point is not a certified Q-point."
        )
        model_valid = False
        model_limit = True
    elif vds <= 1e-9:
        status = "WARNING"
        region = "invalid (VDS <= 0)"
        message = (
            f"VDS = {_fmt(vds)} V <= 0 V: the transistor is not biased in saturation; "
            "the saturation model is not applicable."
        )
        model_valid = False
    elif vds < limiting - 1e-9:
        status = "WARNING"
        region = "ohmic/triode"
        message = (
            f"VDS = {_fmt(vds)} V < VGS - {threshold_name} = {_fmt(limiting)} V: "
            "device is in the ohmic/triode region, so the saturation model is not applicable."
        )
        model_valid = False
    else:
        status = "SATURATION"
        region = "saturation"
        message = (
            f"Valid saturation Q-point: VDS = {_fmt(vds)} V >= "
            f"VGS - {threshold_name} = {_fmt(limiting)} V, and the device equation "
            "agrees with the bias relation."
        )
        model_valid = True

    # Additional explanatory steps
    steps.append(
        f"Node voltages: VG = {_fmt(vg_node)} V, VS = {_fmt(vs)} V, VD = {_fmt(vd)} V"
    )
    steps.append(f"VGS = VG - VS = {_fmt(vgs)} V")
    steps.append(
        f"VDS = VD - VS = VDD - IDQ*(RD+RS) = {_fmt(vdd)} - {_fmt(idq)}*"
        f"({_fmt(rd)}+{_fmt(rs_eff)}) = {_fmt(vds)} V"
    )
    check_id = device_current(device, vgs, p)
    steps.append(
        f"Check device equation at VGSQ: ID = {_fmt(check_id)} mA "
        f"vs solved IDQ = {_fmt(idq)} mA"
    )
    if cutoff:
        steps.append("Operating status: CUTOFF (ID = 0 mA; no conduction check needed)")
    else:
        passed = vds >= limiting - 1e-9
        steps.append(
            f"Check saturation: VDS >= VGS - {threshold_name} => {_fmt(vds)} >= "
            f"{_fmt(limiting)} V : {'PASS' if passed else 'FAIL'}"
        )
    if model_limit:
        steps.append(
            "[WARNING] JFET model requires VP <= VGS <= 0; VGS > 0 is outside the model."
        )

    values = {
        "idq_ma": idq,
        "vgsq_v": vgs,
        "vdsq_v": vds,
        "vg_v": vg_node,
        "vs_v": vs,
        "vd_v": vd,
        "vgs_limit_v": limiting,
        "device_y": idq,
    }

    graphs = _build_graphs(device, bias, p, values, cutoff)

    return {
        "case_id": case_id,
        "device": device,
        "bias": bias,
        "params": p,
        "status": status,
        "region": region,
        "model_valid": model_valid,
        "message": message,
        "errors": [],
        "values": values,
        "steps": steps,
        "graphs": graphs,
    }
