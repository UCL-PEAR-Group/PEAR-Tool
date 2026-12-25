"""Matplotlib preview and cursor geometry. Use only the verified fine-grid records."""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def render(folder, job, case):
    data = np.genfromtxt(folder/"cycle.csv", names=True, delimiter=",")
    t, z, v, q = (data[k] for k in ("time_s", "z_m", "v_m_s", "Qout_m3_s"))
    # Display units only. z_m is absolute, referenced to the inner rear plane.
    trace = np.column_stack((t, 1000*z, 60000*q, v))
    if not np.isfinite(trace).all():
        raise ValueError("Non-finite recorded sample")
    np.save(job/"trace.npy", trace, allow_pickle=False)
    fig = Figure(figsize=(10, 2.52), dpi=180)
    FigureCanvasAgg(fig)
    intervals = len(t)-1
    beats = 2 if case["mode"] == "II" else 1
    n = intervals//beats
    move = round(case["move_fraction"]*n)
    phases = [(0, move, "Advance"), (move, n, "Return")]
    if beats == 2:
        phases = [(0, move, "Advance"), (move, n, "Hold"),
                  (n, n+move, "Return"), (n+move, intervals, "Hold")]

    left, right = .085, .974
    result = dict(left=left, right=right, count=len(t))
    for column, key, colour, bottom, unit in (
        (1, "z", "#00786F", .565, "mm"), (2, "q", "#6453B7", .132, "L/min")
    ):
        y = trace[:, column]
        lo, hi = float(y.min()), float(y.max())
        pad = (hi-lo)*.09
        ax = fig.add_axes([left, bottom, right-left, .32])
        ax.set_xlim(0, t[-1])
        ax.set_ylim(lo-pad, hi+pad)
        ax.spines[:].set_visible(False)
        ax.set_yticks([lo, (lo+hi)/2, hi], [f"{a:.2f}" for a in (lo, (lo+hi)/2, hi)])
        ax.set_ylabel(unit, color=colour, size=9.5, rotation=90, weight="bold", labelpad=8)
        ticks = np.linspace(0, t[-1], 9)
        ax.set_xticks(ticks, [f"{a:.3f}" for a in ticks])
        ax.tick_params(length=0, labelsize=9, pad=6, colors="#465D70", labelbottom=key=="q")
        ax.grid(axis="y", lw=.65, color="#DFE7EB")
        for start, end, name in phases:
            if name == "Hold":
                ax.axvspan(t[start], t[end], color="#F1F5F7", zorder=-1)
            if key == "z":
                ax.text((t[start]+t[end])/2, 1.10, name, ha="center", va="bottom",
                        color="#51697C", fontsize=9.3, transform=ax.get_xaxis_transform())
        ax.plot(t, y, lw=2.2, color=colour, solid_capstyle="round")
        ax.fill_between(t, lo, y, color=colour, alpha=.06)
        # Fractions in the final image. Do not infer measurements from plot pixels.
        result[key] = dict(low=lo, high=hi, base=1-bottom-.32*.09/1.18, span=.32/1.18)
    fig.savefig(job/"chart.png", facecolor="white")
    return result
