"""PEAR Study 12. Rebuild the two report figures with Matplotlib.

Run python3 valves/wave_report.py OUTPUT_DIRECTORY. Input ordinates are a
synthetic arithmetic check, not a physical record. Q and Qref are in L/min,
P and Pref in mmHg gauge. Linear interpolation is implicit between vertices.
"""

import argparse
from math import isfinite, sqrt
from pathlib import Path


PULSE_CSV = """ms,Q,Qref,P,Pref
0,0,0,80,80
20,0,2.6,84,84
200,23.4,26,120,120
220,26,23.4,117.333333333,117.333333333
400,2.6,0,93.333333333,93.333333333
408,1.56,-0.64,92.266666667,92.266666667
410,1.3,-0.8,128,92
412,1.04,-0.96,91.733333333,91.733333333
420,0,-1.6,90.666666667,90.666666667
450,-2.4,-4,86.666666667,86.666666667
470,-4,-2.4,84,84
500,-1.6,0,80,80
520,0,0,80,80
1000,0,0,80,80"""

TEAL = "#006F6C"
AMBER = "#AB4D19"
SLATE = "#445D84"
INK = "#112F42"
GRID = "#DAE6EC"


def shift_error(rate, share, delay_ms=5.0):
    """Relative pulsatile RMS flow error for a pure shift, F2.485–489.

    Inputs are beats/min, ejection share (0 to 1 exclusive) and ms.
    Return a fraction. The periodic overlap includes the neighbouring beat.
    """
    if not all(map(isfinite, (rate, share, delay_ms))) or rate <= 0 or not 0 < share < 1:
        raise ValueError("Check rate, ejection share and delay.")
    period = 60000 / rate
    if not isfinite(period) or abs(delay_ms) > period / 2:
        raise ValueError("Supply the shortest periodic delay.")
    d = abs(delay_ms) / (period * share)
    neighbour = (period - abs(delay_ms)) / (period * share)

    def overlap(x):
        if x >= 1:
            return 0.0
        return (1 - x)**5 * (1 + 5*x + 9*x*x + 5*x**3 + x**4)

    # Expand the overlap loss for small shifts to avoid subtracting two
    # nearly equal quantities. This is the full ninth-degree polynomial.
    loss = d*d*(6 + d*d*(-21 + d*(21 + d*d*(-6 + d*d)))) if d < .1 else 1 - overlap(d)
    return sqrt(max(0, 20 * (loss - overlap(neighbour)) / (10 - 7*share)))


def axes_style(ax):
    ax.set_axisbelow(True)
    ax.grid(color=GRID, linewidth=.55)
    ax.tick_params(length=0, pad=4)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#B3C8D3")
        ax.spines[side].set_linewidth(.55)


def save(fig, destination, name):
    for suffix in ("pdf", "png"):
        fig.savefig(destination / f"{name}.{suffix}", dpi=216, facecolor="white")


def pulse_plot(plt, destination):
    rows = [tuple(map(float, r.split(","))) for r in PULSE_CSV.splitlines()[1:]]
    time, q, qref, p, pref = zip(*rows)
    fig, (flow, pressure) = plt.subplots(2, 1, sharex=True, figsize=(520/72, 202/72))
    fig.subplots_adjust(left=54/520, right=505/520, bottom=31/202, top=179/202, hspace=.21)
    for ax, y, ref, title in (
        (flow, q, qref, "Flow\n(L/min)"), (pressure, p, pref, "Pressure\n(mmHg)")
    ):
        axes_style(ax)
        ax.plot(time, y, color=TEAL, lw=1.9, label="Measured", solid_joinstyle="round")
        ax.plot(time, ref, color=AMBER, lw=1.25, ls=(0, (4, 2.5)), label="Reference")
        ax.set_ylabel(title, labelpad=8, linespacing=1.12)
    flow.set_xlim(0, 550)
    flow.set_ylim(-6, 31)
    flow.set_yticks([0, 10, 20, 30])
    flow.axhline(0, color="#92ACB8", lw=.7, zorder=1.5)
    pressure.set_ylim(76, 136)
    pressure.set_yticks([80, 100, 120])
    pressure.set_xticks(range(0, 551, 50))
    pressure.set_xlabel("Time from advance onset (ms)", labelpad=4)
    fig.text(54/520, 190/202, "Shown   0–550 ms of the 1,000 ms period", fontsize=8, color=SLATE)
    flow.legend(ncols=2, loc="lower right", frameon=False, bbox_to_anchor=(1, 1.065),
                borderaxespad=0, handlelength=2.45, columnspacing=1.6, handletextpad=.6)
    flow.plot(200, 26, "o", color=AMBER, ms=4)
    flow.plot(220, 26, "o", color=TEAL, ms=4)
    flow.annotate("20 ms later", xy=(220, 26), xytext=(264, 26), color=TEAL, weight="bold",
                  va="center", arrowprops={"arrowstyle": "-", "color": TEAL, "lw": .8})
    pressure.plot(410, 128, "o", color=TEAL, ms=4)
    pressure.plot(410, 92, "o", color=AMBER, ms=3.5)
    pressure.annotate("+36 mmHg at 410 ms", xy=(410, 128), xytext=(367, 128), ha="right",
                      va="center", weight="bold", color=TEAL,
                      arrowprops={"arrowstyle": "-", "color": TEAL, "lw": .8})
    save(fig, destination, "pulse")
    plt.close(fig)


def shift_plot(plt, destination):
    fig, ax = plt.subplots(figsize=(520/72, 186/72))
    fig.subplots_adjust(left=51/520, right=476/520, top=164/186, bottom=32/186)
    axes_style(ax)
    rates = range(40, 181)
    ax.set_xlim(40, 180)
    ax.set_ylim(0, 16)
    ax.set_xticks(range(40, 181, 20))
    ax.set_yticks(range(0, 17, 4))
    ax.set_ylabel("Pulsatile error D (%)", labelpad=8)
    ax.set_xlabel("Heart rate (beats/min)", labelpad=5)
    for share, colour, style, marker in (
        (.40, TEAL, "-", "o"), (.50, AMBER, (0, (5, 2.5)), "s"), (.60, SLATE, (0, (1.8, 2.2)), "^")
    ):
        errors = [100 * shift_error(h, share) for h in rates]
        ax.plot(rates, errors, label=f"{share:.0%} ejection", lw=1.75, color=colour, ls=style,
                marker=marker, ms=4, markevery=[0, 30, 60, 80, 140], clip_on=False)
        ax.annotate(f"{errors[-1]:.1f}%", xy=(180, errors[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", color=colour, weight="bold")
    ax.legend(ncols=3, frameon=False, loc="lower right", bbox_to_anchor=(1, 1.022),
              borderaxespad=0, handlelength=2.5, columnspacing=1.5, handletextpad=.55)
    fig.text(51/520, 174/186, "Fixed delay   5 ms", fontsize=8, color=SLATE)
    save(fig, destination, "shift")
    plt.close(fig)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    with plt.rc_context({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 8.5,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "pdf.fonttype": 42, "path.simplify": False, "savefig.bbox": None,
    }):
        pulse_plot(plt, args.directory)
        shift_plot(plt, args.directory)


if __name__ == "__main__":
    main()
