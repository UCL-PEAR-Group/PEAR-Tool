"""PEAR Study 13. Reproduce the analytical bore comparison and its numeric table.

Run python3 valves/drive_report.py OUTPUT_DIRECTORY. Mode II has two wet
faces and two deliveries per cycle. Use unit volumetric efficiencies and the
no-cruise quintic motion. Both conducting ports have the same constant
effective area. It and the liquid density cancel in the valve force ratio.
See the PEAR working derivation, F2.682–686 and F2.692–694.
"""
import argparse
import csv
from math import isclose, pi
from pathlib import Path

TEAL, AMBER, SLATE = "#006F6C", "#AB4D19", "#445D84"
INK, GRID = "#112F42", "#DAE6EC"
MEAN_L_MIN, BEATS_MIN, MOVE_SHARE = 7.0, 70.0, 0.40
ROD_MM, LEAD_MM, REF_MM = 8.0, 12.0, 60.0


def asymmetry(bore_mm):
    if not ROD_MM < bore_mm < float("inf"):
        raise ValueError("The cylinder ID must be finite and exceed the rod OD.")
    return ROD_MM**2 / (2 * bore_mm**2 - ROD_MM**2)


def force_factor(bore_mm):
    e = asymmetry(bore_mm)
    return 1/e + 3*e


def geometry(bore_mm):
    """Independent calculation from the two-beat volume and common speed."""
    cap_mm2 = pi * bore_mm**2 / 4
    rear_mm2 = cap_mm2 - pi * ROD_MM**2 / 4
    per_cycle_mm3 = 2 * MEAN_L_MIN * 1e6 / BEATS_MIN
    stroke_mm = per_cycle_mm3 / (cap_mm2 + rear_mm2)
    speed_mm_min = (15/8) * stroke_mm * BEATS_MIN / MOVE_SHARE
    qc, qr = (area * speed_mm_min / 1e6 for area in (cap_mm2, rear_mm2))
    # Sum simultaneous area × pressure terms up to their common multiplier.
    scaled_force = cap_mm2 * qc**2 + rear_mm2 * qr**2
    return qc, qr, scaled_force, stroke_mm, speed_mm_min / LEAD_MM


def comparison(bore_mm):
    """Return one CSV row and check the reduced expressions against geometry."""
    e = asymmetry(bore_mm)
    q0 = (15/8) * MEAN_L_MIN / MOVE_SHARE
    cap, rear = q0 * (1 + e), q0 * (1 - e)
    ratio = force_factor(bore_mm) / force_factor(REF_MM)
    qc, qr, force, stroke, rpm = geometry(bore_mm)
    direct = (qc, qr, force / geometry(REF_MM)[2])
    for value, check in zip((cap, rear, ratio), direct):
        if not isclose(value, check, rel_tol=1e-12):
            raise ArithmeticError(f"Direct sum or flow check failed at {bore_mm} mm")
    return bore_mm, cap, rear, ratio, stroke, rpm


def render(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    bore, cap, rear, force, _, _ = zip(*rows)
    marks = [bore.index(d) for d in (60, 80)]
    with plt.rc_context({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 8.5,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "pdf.fonttype": 42, "path.simplify": False, "savefig.bbox": None,
    }):
        fig, (flow, load) = plt.subplots(2, 1, sharex=True, figsize=(520/72, 202/72))
        fig.subplots_adjust(left=54/520, right=505/520, bottom=31/202, top=179/202, hspace=.21)
        for ax in (flow, load):
            ax.set_axisbelow(True)
            ax.grid(color=GRID, linewidth=.55)
            ax.tick_params(length=0, pad=4)
            ax.spines[["top", "right"]].set_visible(False)
            for side in ("left", "bottom"):
                ax.spines[side].set_color("#B3C8D3")
                ax.spines[side].set_linewidth(.55)
            for i in marks:
                ax.axvline(bore[i], color="#92ACB8", lw=.8, zorder=1.5)
        flow.set_ylabel("Peak flow\n(L/min)", labelpad=7, linespacing=1.12)
        flow.set_ylim(32.30, 33.34)
        flow.set_yticks([32.4, 32.8, 33.2])
        load.set_ylabel("Valve force\nratio to 60 mm", labelpad=7, linespacing=1.12)
        load.set_ylim(.5, 2.36)
        load.set_yticks([.5, 1, 1.5, 2])
        load.set_xlim(50, 90)
        load.set_xticks(range(50, 91, 5))
        load.set_xlabel("Cylinder ID (mm)", labelpad=4)
        for ax, values, label, colour, style, marker, sign in (
            (flow, cap, "Cap", TEAL, "-", "o", -1),
            (flow, rear, "Rear", AMBER, (0, (4, 2)), "s", 1),
            (load, force, "Valve force ratio", SLATE, "-", "o", 1),
        ):
            ax.plot(bore, values, lw=1.8, color=colour, ls=style, marker=marker,
                    ms=4, markevery=marks, label=label)
            for i in marks:
                x, y = bore[i], values[i]
                side = -sign if ax is flow and x == 80 else sign
                ax.annotate(f"{y:.2f}" + ("×" if ax is load else ""),
                            (x, y), xytext=(4 if ax is flow else -4, side*4.5),
                            ha="left" if ax is flow else "right",
                            va="bottom" if side > 0 else "top", color=colour,
                            textcoords="offset points", weight="bold")
        flow.legend(ncols=2, loc="lower right", frameon=False, bbox_to_anchor=(1, 1.065),
                    borderaxespad=0, handlelength=2.45, columnspacing=1.6, handletextpad=.6)
        fig.text(54/520, 190/202, "Mode II   ·   7 L/min   ·   70 beats/min   ·   40% ejection   ·   8 mm rod",
                 fontsize=8, color=SLATE)
        fig.savefig(path, facecolor="white")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)
    rows = [comparison(i/10) for i in range(500, 901)]
    with (directory / "drive.csv").open("w", newline="", encoding="utf-8") as stream:
        data = csv.writer(stream)
        data.writerow(["ID_mm", "cap_peak_L_min", "rear_peak_L_min",
                       "peak_valve_force_ratio_to_60mm", "travel_mm", "peak_screw_rpm"])
        data.writerows(rows)
    render(rows, directory / "drive.pdf")
    print(f"Verified {len(rows)} bores by area × speed and simultaneous loss summation.")
    for bore in (60, 80):
        _, cap, rear, ratio, stroke, rpm = comparison(bore)
        print(f"{bore} mm ID, cap/rear {cap:.4f}/{rear:.4f} L/min, valve force {ratio:.6f}×, "
              f"travel {stroke:.4f} mm, peak {rpm:.2f} rev/min")


if __name__ == "__main__":
    main()
