"""Matplotlib export and shared phase boundaries. Use only the verified fine-grid records."""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from .duty import phase_ranges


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
    phases = phase_ranges(case, n)
    left, right = .085, .974
    result = dict(count=len(t), phases=[
        dict(name=name, start=i, end=j, lo=float(t[i]/t[-1]), hi=float(t[j]/t[-1]), hold=name.endswith("hold"))
        for i, j, name in phases
    ])
    for column, colour, bottom, unit in (
        (1, "#00786F", .565, "mm"), (2, "#6453B7", .132, "L/min")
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
        ax.tick_params(length=0, labelsize=9, pad=6, colors="#465D70", labelbottom=column==2)
        ax.grid(axis="y", lw=.65, color="#DFE7EB")
        for start, end, name in phases:
            if name.endswith("hold"):
                ax.axvspan(t[start], t[end], color="#F1F5F7", zorder=-1)
            if column == 1:
                ax.text((t[start]+t[end])/2, 1.10, name, ha="center", va="bottom",
                        color="#51697C", fontsize=9.3, transform=ax.get_xaxis_transform())
        ax.plot(t, y, lw=2.2, color=colour, solid_capstyle="round")
        ax.fill_between(t, lo, y, color=colour, alpha=.06)
    fig.savefig(job/"chart.png", facecolor="white")
    return result
