"""Lab 06 engineering validation for EE01-EE09, sensitivity and model limits.

Run from the repository root:

    python -m src.validate_lab06

Exit code 0 = every check passed. This is the reproducible evidence used in
docs/lab06_validation.md.
"""

from __future__ import annotations

import math
import sys

from .cases import CASE_BY_ID, CASES
from .fet_solver import device_current, solve_case

# Expected saturation Q-points checked against hand calculations
EXPECTED = {
    "EE01": {"idq_ma": 2.0, "vgsq_v": -2.0, "vdsq_v": 11.0},
    "EE02": {"idq_ma": 2.0, "vgsq_v": -2.0, "vdsq_v": 9.0},
    "EE03": {
        "idq_ma": 8.0 - math.sqrt(15.0),
        "vgsq_v": (8.0 - math.sqrt(15.0)) * -1.0 + 3.0,
        "vdsq_v": 15.0 - 2.0 * (8.0 - math.sqrt(15.0)),
    },
    "EE04": {"idq_ma": 12.5, "vgsq_v": 1.0, "vdsq_v": 8.75},
    "EE05": {"idq_ma": 2.0, "vgsq_v": -2.0, "vdsq_v": 11.0},
    "EE06": {
        "idq_ma": 60.0 - math.sqrt(2375.0),
        "vgsq_v": 3.0 - 0.2 * (60.0 - math.sqrt(2375.0)),
        "vdsq_v": 15.0 - 0.7 * (60.0 - math.sqrt(2375.0)),
    },
    "EE07": {"idq_ma": 4.0, "vgsq_v": 4.0, "vdsq_v": 7.0},
    "EE08": {"idq_ma": 2.0, "vgsq_v": 4.0, "vdsq_v": 10.0},
    "EE09": {"idq_ma": 4.0, "vgsq_v": 4.0, "vdsq_v": 4.0},
}


def _close(a: float, b: float, tol: float = 1e-3) -> bool:
    return abs(a - b) <= tol


def _with(case_id: str, **overrides) -> dict:
    case = CASE_BY_ID[case_id]
    params = dict(case["defaults"])
    params.update(overrides)
    return solve_case(case["device"], case["bias"], params, case_id)


def _consistency_errors(result: dict) -> list[str]:
    """Check node equations, bias relation, device equation and graph Q markers."""
    problems: list[str] = []
    v = result.get("values") or {}
    p = result.get("params") or {}
    device = result["device"]
    bias = result["bias"]
    if not v or not p:
        return ["missing values/params"]

    idq = v["idq_ma"]
    vgsq = v["vgsq_v"]
    vdsq = v["vdsq_v"]
    vg, vs, vd = v["vg_v"], v["vs_v"], v["vd_v"]
    rs_eff = p["rs"] if bias in ("self", "divider") else 0.0
    tol = 1e-5

    def check(label: str, lhs: float, rhs: float) -> None:
        if abs(lhs - rhs) > tol:
            problems.append(f"{label}: {lhs:.6f} != {rhs:.6f}")

    check("VS = IDQ*RS", vs, idq * rs_eff)
    check("VD = VDD - IDQ*RD", vd, p["vdd"] - idq * p["rd"])
    check("VGS = VG - VS", vgsq, vg - vs)
    check("VDS = VD - VS", vdsq, vd - vs)
    check("VDS = VDD - IDQ(RD+RS)", vdsq, p["vdd"] - idq * (p["rd"] + rs_eff))
    check("device equation", device_current(device, vgsq, p), idq)

    if bias == "fixed":
        check("VG = VG input", vg, p["vg"])
        check("VGS = VG (fixed)", vgsq, p["vg"])
    elif bias == "self":
        check("VG = 0 (self)", vg, 0.0)
        check("VGS = -IDQ*RS (self)", vgsq, -idq * rs_eff)
    elif bias == "divider":
        vg_div = p["vdd"] * p["r2"] / (p["r1"] + p["r2"])
        check("VG = divider", vg, vg_div)
        check("VGS = VG - IDQ*RS (divider)", vgsq, vg_div - idq * rs_eff)
    else:
        check("VG = VD (feedback)", vg, vd)
        check("VGS = VDD - IDQ*RD (feedback)", vgsq, p["vdd"] - idq * p["rd"])

    graphs = result.get("graphs") or {}
    transfer_q = (graphs.get("transfer") or {}).get("q") or {}
    load_q = (graphs.get("load") or {}).get("q") or {}
    check("transfer graph Q.x", transfer_q.get("x", float("nan")), vgsq)
    check("transfer graph Q.y", transfer_q.get("y", float("nan")), idq)
    check("load graph Q.x", load_q.get("x", float("nan")), vdsq)
    check("load graph Q.y", load_q.get("y", float("nan")), idq)
    return problems


def main() -> int:
    failures = 0
    print("=" * 78)
    print("Lab 06 coverage: EE01-EE09 (default reference values)")
    print("=" * 78)
    header = (
        f"{'Case':<5} {'Device':<10} {'Bias':<10} {'IDQ[mA]':>9} "
        f"{'VGSQ[V]':>9} {'VDSQ[V]':>9} {'VG/VS/VD [V]':<24} "
        f"{'Status':<11} Result"
    )
    print(header)
    print("-" * len(header))
    for case in CASES:
        result = solve_case(case["device"], case["bias"], case["defaults"], case["id"])
        values = result.get("values") or {}
        exp = EXPECTED[case["id"]]
        problems = _consistency_errors(result)
        ok = (
            result["status"] == "SATURATION"
            and _close(values["idq_ma"], exp["idq_ma"])
            and _close(values["vgsq_v"], exp["vgsq_v"])
            and _close(values["vdsq_v"], exp["vdsq_v"])
            and not problems
        )
        if not ok:
            failures += 1
        nodes = (
            f"{values.get('vg_v', float('nan')):.3f}/"
            f"{values.get('vs_v', float('nan')):.3f}/"
            f"{values.get('vd_v', float('nan')):.3f}"
        )
        print(
            f"{case['id']:<5} {case['device']:<10} {case['bias']:<10} "
            f"{values.get('idq_ma', float('nan')):9.4f} "
            f"{values.get('vgsq_v', float('nan')):9.4f} "
            f"{values.get('vdsq_v', float('nan')):9.4f} "
            f"{nodes:<24} {result['status']:<11} {'PASS' if ok else 'FAIL'}"
        )
        if problems:
            print("      consistency errors: " + "; ".join(problems))
    print(
        "All 9 rows also verify node equations, bias relation, device equation "
        "and graph Q markers."
    )
    print()
    print("=" * 78)
    print("Sensitivity checks (parameter changes must move Q correctly)")
    print("=" * 78)
    base_ee02 = _with("EE02")
    sens_rs = _with("EE02", rs=1.5)
    ok_rs = (
        sens_rs["status"] == "SATURATION"
        and sens_rs["values"]["idq_ma"] < base_ee02["values"]["idq_ma"]
        and sens_rs["values"]["vgsq_v"] < base_ee02["values"]["vgsq_v"]
    )
    print(
        f"EE02 RS 1->1.5 kOhm : IDQ 2.000 -> {sens_rs['values']['idq_ma']:.3f} mA, "
        f"VGSQ -2.000 -> {sens_rs['values']['vgsq_v']:.3f} V "
        f"(ID down, VGS more negative) [{'PASS' if ok_rs else 'FAIL'}]"
    )
    failures += 0 if ok_rs else 1

    sens_vdd = _with("EE02", vdd=12.0)
    ok_vdd = (
        _close(sens_vdd["values"]["idq_ma"], base_ee02["values"]["idq_ma"])
        and _close(sens_vdd["values"]["vdsq_v"], 6.0)
    )
    print(
        f"EE02 VDD 15->12 V   : IDQ unchanged {sens_vdd['values']['idq_ma']:.3f} mA, "
        f"VDSQ 9.000 -> {sens_vdd['values']['vdsq_v']:.3f} V "
        f"(self-bias current independent of VDD) [{'PASS' if ok_vdd else 'FAIL'}]"
    )
    failures += 0 if ok_vdd else 1

    sens_vg = _with("EE07", vg=3.0)
    ok_vg = _close(sens_vg["values"]["idq_ma"], 1.0)
    print(
        f"EE07 VG 4->3 V      : IDQ 4.000 -> {sens_vg['values']['idq_ma']:.3f} mA "
        f"(K*(3-2)^2=1) [{'PASS' if ok_vg else 'FAIL'}]"
    )
    failures += 0 if ok_vg else 1

    base_ee08 = _with("EE08")
    sens_vt = _with("EE08", vt=3.0)
    ok_vt = (
        sens_vt["status"] == "SATURATION"
        and sens_vt["values"]["idq_ma"] < base_ee08["values"]["idq_ma"]
    )
    print(
        f"EE08 VT 2->3 V      : IDQ 2.000 -> {sens_vt['values']['idq_ma']:.3f} mA "
        f"(higher threshold, lower current) [{'PASS' if ok_vt else 'FAIL'}]"
    )
    failures += 0 if ok_vt else 1

    sens_r2 = _with("EE03", r2=200.0)
    ok_r2 = (
        sens_r2["status"] == "SATURATION"
        and sens_r2["values"]["idq_ma"] > _with("EE03")["values"]["idq_ma"]
    )
    print(
        f"EE03 R2 100->200k   : VG 3.000 -> 5.000 V, IDQ 4.127 -> "
        f"{sens_r2['values']['idq_ma']:.3f} mA (VG up, ID up) [{'PASS' if ok_r2 else 'FAIL'}]"
    )
    failures += 0 if ok_r2 else 1

    print()
    print("=" * 78)
    print("Model-limit / cutoff checks (ER-02)")
    print("=" * 78)

    warn_low_vdd = _with("EE02", vdd=6.0)
    ok = warn_low_vdd["status"] == "WARNING" and warn_low_vdd["values"]["vdsq_v"] <= 0
    print(
        f"EE02 VDD=6 V        : status={warn_low_vdd['status']} "
        f"({warn_low_vdd['region']}) [{'PASS' if ok else 'FAIL'}]"
    )
    failures += 0 if ok else 1

    cutoff = _with("EE07", vg=1.0)
    ok = (
        cutoff["status"] == "CUTOFF"
        and _close(cutoff["values"]["idq_ma"], 0.0)
        and _close(cutoff["values"]["vdsq_v"], 15.0)
    )
    print(
        f"EE07 VG=1 V (<VT)   : status={cutoff['status']}, IDQ={cutoff['values']['idq_ma']:.3f} mA, "
        f"VDSQ={cutoff['values']['vdsq_v']:.3f} V [{'PASS' if ok else 'FAIL'}]"
    )
    failures += 0 if ok else 1

    jfet_limit = _with("EE01", vg=1.0)
    ok = (
        jfet_limit["status"] == "WARNING"
        and jfet_limit["region"] == "model_limit (VGS > 0)"
    )
    print(
        f"EE01 VG=+1 V        : status={jfet_limit['status']} "
        f"({jfet_limit['region']}) [{'PASS' if ok else 'FAIL'}]"
    )
    failures += 0 if ok else 1

    dmos_neg = _with("EE04", vdd=3.0)
    ok = dmos_neg["status"] == "WARNING" and dmos_neg["values"]["vdsq_v"] <= 0
    print(
        f"EE04 VDD=3 V        : status={dmos_neg['status']} "
        f"({dmos_neg['region']}), VDSQ={dmos_neg['values']['vdsq_v']:.3f} V "
        f"[{'PASS' if ok else 'FAIL'}]"
    )
    failures += 0 if ok else 1

    invalid = solve_case("JFET", "fixed", {
        "vdd": 15, "rd": 2, "vg": -2, "idss": 8, "vp": 2,
    }, "EE01-invalid")
    ok = invalid["status"] == "INPUT_INVALID" and bool(invalid["errors"])
    print(
        f"Invalid VP=+2 V     : status={invalid['status']} "
        f"({invalid['errors'][0] if invalid['errors'] else ''}) "
        f"[{'PASS' if ok else 'FAIL'}]"
    )
    failures += 0 if ok else 1

    print()
    print(f"Summary: {'ALL CHECKS PASSED' if failures == 0 else f'{failures} CHECK(S) FAILED'}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
