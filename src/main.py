"""Command line entry point for the JFET analyzer (Lab 05).

Examples:
    python -m src.main transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png
    python -m src.main qpoint --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
    python -m src.main validate
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

try:  # package import: python -m src.main
    from .jfet_model import JfetParams, ModelError, transfer_curve, transfer_current
    from .self_bias import BiasParams, BiasError, solve_qpoint
except ImportError:  # direct script import: python src/main.py
    from jfet_model import JfetParams, ModelError, transfer_curve, transfer_current
    from self_bias import BiasParams, BiasError, solve_qpoint


def _fmt(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}"


def cmd_transfer(args: argparse.Namespace) -> int:
    params = JfetParams(idss_ma=args.idss, vp_v=args.vp)
    samples = transfer_curve(params, points=args.points)

    print(f"N-channel JFET transfer curve | IDSS = {params.idss_ma:g} mA, "
          f"VP = {params.vp_v:g} V")
    print(f"{'VGS [V]':>10} {'ID [mA]':>10}  region")
    step = max(1, len(samples) // 10)
    for sample in samples[::step]:
        print(f"{_fmt(sample['vgs_v'], 3):>10} "
              f"{_fmt(sample['id_ma'], 4):>10}  {sample['region']}")
    if (len(samples) - 1) % step:
        last = samples[-1]
        print(f"{_fmt(last['vgs_v'], 3):>10} "
              f"{_fmt(last['id_ma'], 4):>10}  {last['region']}")

    if args.csv:
        path = Path(args.csv)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["vgs_v", "id_ma", "region"])
            for sample in samples:
                writer.writerow([f"{sample['vgs_v']:.6f}",
                                 f"{sample['id_ma']:.6f}",
                                 sample["region"]])
        print(f"CSV written to {path}")

    if args.plot:
        if not _plot_transfer(params, samples, args.plot):
            _ascii_plot(samples)
    return 0


def _plot_transfer(params: JfetParams, samples: list[dict], path_str: str) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed: python -m pip install matplotlib")
        print("Falling back to an ASCII plot so the run still shows evidence.")
        return False

    vgs = [sample["vgs_v"] for sample in samples]
    id_ma = [sample["id_ma"] for sample in samples]

    figure, axes = plt.subplots(figsize=(7.2, 4.6), dpi=140)
    axes.plot(vgs, id_ma, color="#07766e", linewidth=2.4, label="Shockley model")
    axes.set_title(f"N-channel JFET transfer characteristic "
                   f"(IDSS = {params.idss_ma:g} mA, VP = {params.vp_v:g} V)")
    axes.set_xlabel("V_GS [V]")
    axes.set_ylabel("I_D [mA]")
    axes.grid(True, linestyle=":", linewidth=0.7)
    axes.axhline(0, color="#395f75", linewidth=1)
    axes.axvline(0, color="#395f75", linewidth=1)
    axes.scatter([0], [params.idss_ma], color="#a65a2c", zorder=5)
    axes.annotate(f"IDSS = {params.idss_ma:g} mA", (0, params.idss_ma),
                  textcoords="offset points", xytext=(-10, 8), ha="right")
    axes.scatter([params.vp_v], [0], color="#a65a2c", zorder=5)
    axes.annotate(f"VP = {params.vp_v:g} V", (params.vp_v, 0),
                  textcoords="offset points", xytext=(8, 10))
    axes.set_xlim(params.vp_v - 0.4, 0.5)
    axes.set_ylim(-0.4, params.idss_ma * 1.12)
    axes.legend(loc="upper left")
    figure.tight_layout()

    path = Path(path_str)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path)
    plt.close(figure)
    print(f"Plot saved to {path}")
    return True


def _ascii_plot(samples: list[dict], width: int = 56, height: int = 18) -> None:
    values = [sample["id_ma"] for sample in samples]
    peak = max(values) or 1.0
    grid = [[" "] * width for _ in range(height)]
    for column, value in enumerate(values):
        x = round(column * (width - 1) / max(1, len(values) - 1))
        y = round((height - 1) * (1 - value / peak))
        grid[y][x] = "*"
    print("\nID [mA]")
    for row_index, row in enumerate(grid):
        label = peak * (1 - row_index / (height - 1))
        print(f"{label:8.2f} |" + "".join(row))
    print("         +" + "-" * width)
    print(f"          VP={samples[0]['vgs_v']:g}V" + " " * 20 + "VGS [V]  0V")


def _plot_qpoint(bias: BiasParams, result: dict, path_str: str) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed: python -m pip install matplotlib")
        return False

    jfet = bias.jfet
    samples = transfer_curve(jfet, points=201)
    vgs = [sample["vgs_v"] for sample in samples]
    id_ma = [sample["id_ma"] for sample in samples]

    figure, axes = plt.subplots(figsize=(7.6, 4.9), dpi=140)
    axes.plot(vgs, id_ma, color="#07766e", linewidth=2.4,
              label="Transfer curve  I_D(V_GS)")

    load_vgs = [0.0, jfet.vp_v]
    load_id = [0.0, abs(jfet.vp_v) / bias.rs_kohm]
    axes.plot(load_vgs, load_id, color="#a65a2c", linewidth=2,
              linestyle="--", label=f"Self-bias line  V_GS = -I_D*R_S")

    if result["idq_ma"] is not None:
        valid = result["status"] == "SATURATION"
        color = "#a65a2c" if valid else "#c0392b"
        axes.scatter([result["vgsq_v"]], [result["idq_ma"]],
                     s=70, color=color, edgecolor="white", zorder=6)
        axes.annotate(
            f"Q ({result['vgsq_v']:.2f} V, {result['idq_ma']:.2f} mA)",
            (result["vgsq_v"], result["idq_ma"]),
            xytext=(0.34, 0.44), textcoords="axes fraction",
            fontsize=10, color=color, fontweight="bold",
            arrowprops=dict(arrowstyle="-", color=color, linewidth=1.2),
        )
        box = (f"IDQ  = {result['idq_ma']:.3f} mA\n"
               f"VGSQ = {result['vgsq_v']:.3f} V\n"
               f"VDSQ = {result['vdsq_v']:.3f} V\n"
               f"VGS-VP = {result['vds_min_v']:.3f} V\n"
               f"STATUS: {result['status']}")
        axes.text(
            0.02, 0.97, box, transform=axes.transAxes, va="top", ha="left",
            fontsize=8.8, family="monospace",
            bbox=dict(boxstyle="round,pad=0.45",
                      facecolor="#fff4ea" if valid else "#fdecea",
                      edgecolor=color, linewidth=1),
        )

    axes.set_title(
        f"Self-bias Q-point  (VDD = {bias.vdd_v:g} V, "
        f"RD = {bias.rd_kohm:g} kOhm, RS = {bias.rs_kohm:g} kOhm, "
        f"IDSS = {jfet.idss_ma:g} mA, VP = {jfet.vp_v:g} V)"
    )
    axes.set_xlabel("V_GS [V]")
    axes.set_ylabel("I_D [mA]")
    axes.grid(True, linestyle=":", linewidth=0.7)
    axes.axhline(0, color="#395f75", linewidth=1)
    axes.axvline(0, color="#395f75", linewidth=1)
    axes.set_xlim(jfet.vp_v - 0.3, 0.3)
    axes.set_ylim(-0.3, max(jfet.idss_ma, abs(jfet.vp_v) / bias.rs_kohm) * 1.12)
    axes.legend(loc="upper right", fontsize=9)
    figure.tight_layout()

    path = Path(path_str)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path)
    plt.close(figure)
    print(f"Plot saved to {path}")
    return True


def cmd_qpoint(args: argparse.Namespace) -> int:
    jfet = JfetParams(idss_ma=args.idss, vp_v=args.vp)
    bias = BiasParams(vdd_v=args.vdd, rd_kohm=args.rd, rs_kohm=args.rs, jfet=jfet)
    result = solve_qpoint(bias)

    print("N-channel JFET self-bias Q-point (mV, kOhm, V units)")
    print(f"  VDD = {bias.vdd_v:g} V, RD = {bias.rd_kohm:g} kOhm, "
          f"RS = {bias.rs_kohm:g} kOhm")
    print(f"  IDSS = {jfet.idss_ma:g} mA, VP = {jfet.vp_v:g} V")
    if result["idq_ma"] is None:
        print(f"  STATUS : {result['status']}")
        print(f"  MESSAGE: {result['message']}")
        return 2

    print(f"  IDQ  = {result['idq_ma']:.4f} mA")
    print(f"  VGSQ = {result['vgsq_v']:.4f} V")
    print(f"  VDSQ = {result['vdsq_v']:.4f} V")
    print(f"  VD   = {result['vd_v']:.4f} V, VS = {result['vs_v']:.4f} V")
    print(f"  Check VDS >= VGS - VP : "
          f"{result['vdsq_v']:.4f} >= {result['vds_min_v']:.4f} V "
          f"[{'PASS' if result['status'] == 'SATURATION' else 'FAIL'}]")
    print(f"  STATUS : {result['status']} ({result['region']})")
    print(f"  MESSAGE: {result['message']}")
    if args.plot:
        _plot_qpoint(bias, result, args.plot)
    return 0 if result["status"] == "SATURATION" else 2


def cmd_validate(_: argparse.Namespace) -> int:
    jfet = JfetParams(idss_ma=8.0, vp_v=-4.0)
    rows: list[tuple[str, str, bool, str]] = []
    close = lambda observed, expected: abs(observed - expected) < 1e-6

    def add(case: str, condition: str, passed: bool, observed: str) -> None:
        rows.append((case, condition, passed, observed))

    # J1: VGS = 0 must give ID = IDSS
    current = transfer_current(0.0, jfet)["id_ma"]
    add("J1", "VGS = 0 V", close(current, jfet.idss_ma),
        f"ID = {current:.4f} mA (expected {jfet.idss_ma:.4f} mA)")

    # J2: VGS = VP must be cutoff
    sample = transfer_current(jfet.vp_v, jfet)
    add("J2", "VGS = VP = -4 V", close(sample["id_ma"], 0.0),
        f"ID = {sample['id_ma']:.4f} mA, region = {sample['region']}")

    # J3: hand calculation 8*(1 - (-2)/(-4))^2 = 2 mA
    current = transfer_current(-2.0, jfet)["id_ma"]
    add("J3", "VGS = -2 V", close(current, 2.0),
        f"ID = {current:.4f} mA (expected 2.0000 mA)")

    # J4: normal self-bias
    normal = BiasParams(vdd_v=15.0, rd_kohm=2.0, rs_kohm=1.0, jfet=jfet)
    result = solve_qpoint(normal)
    passed = (
        result["status"] == "SATURATION"
        and close(result["idq_ma"], 2.0)
        and close(result["vgsq_v"], -2.0)
        and close(result["vdsq_v"], 9.0)
    )
    add("J4", "VDD = 15 V, RD = 2k, RS = 1k", passed,
        f"IDQ = {result['idq_ma']:.4f} mA, VGSQ = {result['vgsq_v']:.4f} V, "
        f"VDSQ = {result['vdsq_v']:.4f} V, {result['status']}")

    # J5: low VDD must warn, not report a trusted Q-point
    low = BiasParams(vdd_v=6.0, rd_kohm=2.0, rs_kohm=1.0, jfet=jfet)
    result = solve_qpoint(low)
    passed = result["status"] == "WARNING" and result["region"] == "invalid (VDS <= 0)"
    add("J5", "VDD = 6 V (same RD, RS)", passed,
        f"VDSQ = {result['vdsq_v']:.4f} V, STATUS = {result['status']} "
        f"({result['region']})")

    # J6: invalid inputs must be rejected
    checks = []
    passed = True
    for label, params, vgs in (
        ("VP >= 0", JfetParams(idss_ma=8.0, vp_v=2.0), None),
        ("VGS > 0", jfet, 1.0),
    ):
        try:
            if vgs is None:
                params.validate()
            else:
                transfer_current(vgs, params)
            passed = False
            checks.append(f"{label}: not rejected")
        except ModelError:
            checks.append(f"{label}: rejected")
    add("J6", "VP >= 0 and VGS > 0", passed, "; ".join(checks))

    print(f"{'Case':<6} {'Condition':<28} {'Result':<7} Observed")
    print("-" * 118)
    for case, condition, passed, observed in rows:
        status = "PASS" if passed else "FAIL"
        print(f"{case:<6} {condition:<28} {status:<7} {observed}")
    failures = sum(1 for row in rows if not row[2])
    print(f"\n{len(rows) - failures}/{len(rows)} cases PASS")
    return 0 if failures == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer and self-bias analyzer (Lab 05). "
                    "Units: mA, kOhm, V."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    transfer = subparsers.add_parser(
        "transfer", help="sample and plot the transfer characteristic"
    )
    transfer.add_argument("--idss", type=float, required=True,
                          help="IDSS in mA (> 0)")
    transfer.add_argument("--vp", type=float, required=True,
                          help="VP in V (< 0 for N-channel)")
    transfer.add_argument("--points", type=int, default=101,
                          help="number of samples from VP to 0 V")
    transfer.add_argument("--csv", help="optional CSV output path")
    transfer.add_argument("--plot", help="optional PNG output path")
    transfer.set_defaults(func=cmd_transfer)

    qpoint = subparsers.add_parser(
        "qpoint", help="solve the self-bias DC operating point"
    )
    qpoint.add_argument("--vdd", type=float, required=True, help="VDD in V")
    qpoint.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    qpoint.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    qpoint.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    qpoint.add_argument("--vp", type=float, required=True, help="VP in V (< 0)")
    qpoint.add_argument("--plot", help="optional PNG output path for the Q-point plot")
    qpoint.set_defaults(func=cmd_qpoint)

    validate = subparsers.add_parser(
        "validate", help="run the J1-J6 acceptance cases"
    )
    validate.set_defaults(func=cmd_validate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ModelError, BiasError) as error:
        print(f"INPUT ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
