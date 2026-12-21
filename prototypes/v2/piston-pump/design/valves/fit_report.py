"""PEAR Study 14. Run python3 valves/fit_report.py OUTPUT_DIRECTORY.

Reproduce the synthetic flow and plate example from PEAR_Bore_Screen.zip
(synthetic.json) and extend it to all four example fit conditions. Use the
precomputed conditional seal bands at 37 °C. Each band permits a new drawing.
The graph is enlarged around the three original bores and one added probe. The CSV covers every ring.
Only the interiors of positive-width intersections are tested. Endpoints
depend on numerical resolution and must be checked on the actual drawing.
"""
import argparse
import csv
import json
from math import isclose, sqrt
from pathlib import Path

ROD, Q, SHARE = 8., 7., .40
CAP, REAR = 33., 32.7  # artificial minimum capacities per face in L/min
TRIALS = (70., 71.2, 76., 77.85)
LABELS = {"warm": "Warm", "cold": "Cold start",
          "aligned": "Cold, lower offset", "swell": "Tighter fit + swell"}
TEAL, INK, PALE, GRID = "#006F6C", "#112F42", "#B5C8DC", "#DDE6EB"
COPPER, SLATE = "#A54517", "#445D84"


def actual_limits():
    """Solve the two Mode II peak flow constraints directly in D² (F2.686)."""
    q0 = 1.875*Q/SHARE
    low = ROD*sqrt(CAP/(2*(CAP-q0)))
    high = ROD*sqrt((2*q0-REAR)/(2*(q0-REAR)))
    # F2.695–698 for the symmetric synthetic depths. Both outer axes fit
    # within 44−3−11 = 30 mm. Rod recess requires 11+11+3 = 25 mm.
    wet_edge = 8+3
    spacing = max(16+4, 22+4)
    cap_min = 2*wet_edge+spacing
    rod_min = 2*(wet_edge+max(11+8+3, 11+11+3))
    return max(low, cap_min, rod_min), high


def nominal_limits(case, assumptions):
    """Correct the actual window once. The seal bands already include tD."""
    low, high = actual_limits()
    factors = [1+assumptions["ab"]*1e-6*(t-assumptions["reference"])
               for t in case["temps"]]
    return (low+case["tD"])/min(factors), (high-case["tD"])/max(factors)


def screening(data):
    rows = []
    for key in LABELS:
        lo, hi = nominal_limits(data["cases"][key], data["assumptions"])
        for ring in data["rings"]:
            a, b = ring[key] or (None, None)
            left = right = None
            if a is not None and max(lo, a) < min(hi, b):
                left, right = max(lo, a), min(hi, b)
            hits = [left is not None and left < d < right for d in TRIALS]
            rows.append((key, ring["id"], lo, hi, a, b, left, right, *hits))
    return rows


def verify(rows):
    # Check the limiting flow on each face by direct area sharing.
    low, high = actual_limits()
    for d, side, target in [(low, 0, CAP), (high, 1, REAR)]:
        areas = (d*d, d*d-ROD*ROD)
        flow = 2*Q*1.875/SHARE*areas[side]/sum(areas)
        if not isclose(flow, target, rel_tol=1e-12):
            raise ArithmeticError("Inconsistent peak flow at bound")
    hits = [(r[0], r[1], t) for r in rows for t, hit in zip(TRIALS, r[8:]) if hit]
    expected = [(k, "ORAR00232", 77.85) for k in LABELS]
    expected += [("warm", "OR3006900", 76.), ("aligned", "OR3006900", 76.)]
    if len(rows) != 120 or sorted(hits) != sorted(expected):
        raise ValueError("Recheck seal dataset and trial conditions")


def render(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D

    with plt.rc_context({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 8.5,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "pdf.fonttype": 42, "savefig.bbox": None,
    }):
        fig, ax = plt.subplots(figsize=(520/72, 202/72))
        fig.subplots_adjust(left=86/520, right=508/520, bottom=32/202, top=158/202)
        ax.set(xlim=(69.38, 78.55), ylim=(-.5, 3.5))
        ax.set_xticks(range(70, 79))
        ax.set_yticks([3, 2, 1, 0], list(LABELS.values()))
        ax.tick_params(length=0, pad=5)
        ax.set_xlabel("Nominal cylinder ID at 37 °C (mm)", labelpad=6)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRID, lw=.5)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#B3C8D3")
        for i, key in enumerate(LABELS):
            y = 3-i
            group = [r for r in rows if r[0] == key]
            lo, hi = group[0][2:4]
            ax.axhspan(y-.5, y+.5, color="#F5F8FB" if i%2==0 else "#FFFFFF", zorder=-4)
            ax.broken_barh([(lo, hi-lo)], (y-.5, 1), facecolor="#E5F4F1", zorder=-3)
            ax.vlines(lo, y-.5, y+.5, color=COPPER, lw=1.2, linestyles="--")
            # Distinct rings may have overlapping bore intervals. The graph
            # shows their union. The CSV retains each individual interval.
            for col, colour in [(4, PALE), (6, TEAL)]:
                intervals = [(r[col], r[col+1]-r[col]) for r in group if r[col] is not None]
                ax.broken_barh(intervals, (y-.2, .4), facecolor=colour, zorder=2)
            for j, trial in enumerate(TRIALS):
                if any(r[8+j] for r in group):
                    ax.scatter(trial, y, marker="D", s=33, color="white",
                               edgecolors=TEAL, linewidths=1.1, zorder=4)
        for d in TRIALS:
            ax.axvline(d, color=SLATE, linewidth=.7, linestyle=(0,(2,2)), zorder=1.8)
            ax.text(d, 3.66, f"{d:g} mm", color=SLATE, ha="center", weight="bold")
        ax.text(rows[0][2]-.06, 3.66, f"Warm minimum  {rows[0][2]:.3f} mm",
                color=COPPER, ha="right")
        fig.legend(handles=[
            Patch(facecolor=PALE, label="Seal geometry only"),
            Patch(facecolor="#E5F4F1", edgecolor="#99CBC7", label="Valve and plate range"),
            Patch(facecolor=TEAL, label="Overlap"),
            Line2D([], [], marker="D", ls="none", markersize=5, mfc="white",
                   mec=TEAL, label="Trial ID inside overlap")],
            loc="upper center", frameon=False, ncols=4, bbox_to_anchor=(.5,.99),
            handlelength=1.5, handletextpad=.55, columnspacing=1.7)
        fig.savefig(path, facecolor="white")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    folder.mkdir(parents=True, exist_ok=True)
    data = json.loads(Path(__file__).with_name("seal_bands.json").read_text(encoding="utf-8"))
    rows = screening(data)
    verify(rows)
    with (folder/"fit.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["synthetic_case", "ring", "valve_plate_lo_mm", "valve_plate_hi_mm",
                         "seal_lo_mm", "seal_hi_mm", "overlap_lo_mm", "overlap_hi_mm",
                         "inside_70_mm", "inside_71_2_mm", "inside_76_mm", "inside_77_85_mm"])
        writer.writerows(rows)
    render(rows, folder/"fit.pdf")
    for key in LABELS:
        group = [r for r in rows if r[0] == key]
        print(key, group[0][2:4], sum(r[6] is not None for r in group), "ring overlaps")


if __name__ == "__main__":
    main()
