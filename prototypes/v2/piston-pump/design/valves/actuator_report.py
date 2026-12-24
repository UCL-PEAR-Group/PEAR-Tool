"""Reproduce the Study 28 illustrations independently of the JavaScript handler.

Run python3 valves/actuator_report.py OUTPUT_DIR with NumPy and Matplotlib.
Mode II, unit delivery, direct drive, eccentric held fixed during each cycle.
"""
import argparse
import json
from math import pi
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, GREY, TEAL, AMBER, PURPLE = "#102F45", "#405E72", "#006E66", "#A85608", "#755092"
FILL = "#EAF1F5"
D, d, lead = 80., 8., 12.                # mm, mm, mm/rev
A = pi * (D**2 - d**2/2) / 4           # mean net area over two beats, mm²
s, b = .40, 1 - 4*pi/15                # move / beat, each ramp / move


def stroke(q, h):
    return 1e6*q/(h*A)                 # L/min, bpm -> mm


def canvas(n):
    fig, axes = plt.subplots(1, n, figsize=(7.26, 2.45), dpi=250)
    for ax in fig.axes:
        for edge in ax.spines.values():
            edge.set_visible(False)
        ax.tick_params(length=0, pad=4, labelsize=8, colors=GREY)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#D7E3E9", lw=.55)
    return fig, axes


def wave(out):
    q, h = 5., 70.
    S, beat = stroke(q, h), 60/h
    T = beat*s
    screw_peak = 60*S/(lead*T)*1.875
    disc_peak = 30/((1-b)*T)
    edges = [0., T, beat, beat+T, 2*beat]
    # Include all changes of phase and the exact mid-move point.
    u = np.unique(np.r_[np.linspace(0, 1, 1001), b, 1-b])
    screw = 60*S/(lead*T)*30*u**2*(1-u)**2
    ramp = np.minimum(1., np.minimum(u, 1-u)/b)
    disc = disc_peak*(1-np.cos(pi*ramp))/2
    t = np.r_[u*T, beat+u*T, 2*beat]
    traces = [np.r_[screw, -screw, 0.], np.r_[disc, disc, 0.]]
    # Integrate each drive over advance and return. The only gaps are zero holds.
    for rpm, rev in zip(traces, ([S/lead, -S/lead], [.5, .5])):
        for j in range(2):
            use = (t >= j*beat) & (t <= (j+1)*beat)
            turns = np.sum((rpm[use][:-1]+rpm[use][1:])*np.diff(t[use]))/120
            assert abs(turns-rev[j]) < 1e-7
    assert abs(screw.max()-screw_peak) < 1e-9
    assert abs(disc.max()-disc_peak) < 1e-9
    assert abs(disc_peak*2*pi/60*S/2 - screw_peak*lead/60) < 1e-9

    fig, axes = canvas(2)
    fig.subplots_adjust(left=.096, right=.965, wspace=.31, bottom=.22, top=.815)
    for ax, rpm, colour, title in zip(axes, traces, (TEAL, PURPLE),
            (f"Leadscrew  ·  ±{screw_peak:.1f} rpm", f"Disc  ·  +{disc_peak:.1f} rpm peak")):
        for start in (T, beat+T):
            ax.axvspan(start, start+beat-T, color=FILL, zorder=-1)
            ax.text(start+(beat-T)/2, .83, "Hold", transform=ax.get_xaxis_transform(),
                    ha="center", color=GREY, fontsize=7.8)
        ax.axhline(0, color=GREY, lw=.75)
        ax.plot(t, rpm, color=colour, lw=2)
        ax.set_xlim(0, 2*beat)
        ax.set_xticks(edges, ["0" if t0 == 0 else f"{t0:.3f}" for t0 in edges])
        ax.set_xlabel("Time (s)", color=GREY, fontsize=8.5)
        ax.set_title(title, loc="left", color=colour, weight="bold", fontsize=9.6, pad=10)
    axes[0].set_ylabel("Shaft speed (rpm)", color=INK, fontsize=8.5)
    axes[0].set_ylim(-445, 445)
    axes[1].set_ylim(-7, 117)
    fig.savefig(out/"wave.png")
    plt.close(fig)
    return dict(flow_L_min=q, rate_bpm=h, stroke_mm=S, radius_mm=S/2, move_s=T,
                hold_s=beat-T, screw_peak_rpm=screw_peak, disc_peak_rpm=disc_peak,
                disc_cycle_mean_rpm=h/2, piston_peak_mm_s=1.875*S/T,
                time_s=t.tolist(), screw_rpm=traces[0].tolist(), disc_rpm=traces[1].tolist())


def radius_range(out):
    low, high = 4., stroke(7., 50.)/2
    fig, ax = canvas(1)
    fig.subplots_adjust(left=.086, right=.972, bottom=.215, top=.84)
    ax.set(xlim=(40, 180), ylim=(0, 18.5))
    for y0, y1 in [(0., low), (high, 18.5)]:
        ax.axhspan(y0, y1, color=FILL, zorder=-1)
    for cap in (low, high):
        ax.axhline(cap, color=GREY, lw=.85, ls=":")
    ax.text(178, high+.85, f"140 mL design limit  ·  {high:.3f} mm",
            color=INK, fontsize=8, ha="right")
    ax.text(42, 1.25, "Below the earlier 4 mm setting", color=INK, fontsize=8)
    data = []
    for q, colour in [(2, AMBER), (5, TEAL), (7, PURPLE)]:
        first, last = (1e6*q/(2*A*r) for r in (high, low))
        h = np.unique(np.r_[np.linspace(40, 180, 561), np.clip([first, last], 40, 180)])
        r = stroke(q, h)/2
        # Shared boundary points make changes of line style exact.
        for mask, style in [(h<first+1e-9, "--"), (h>last-1e-9, "--"),
                            ((h>=first-1e-9) & (h<=last+1e-9), "-")]:
            ax.plot(h[mask], r[mask], ls=style, lw=1.85, color=colour,
                    label=f"{q} L/min" if style=="-" else None)
        for rate, boundary in [(first, high), (last, low)]:
            if 40 <= rate <= 180:
                ax.scatter(rate, boundary, color=colour, edgecolor="white", s=24, zorder=4)
        data.append(dict(flow_L_min=q, rate_at_design_limit_bpm=first,
                         rate_at_4mm_bpm=last, rate_bpm=h.tolist(), radius_mm=r.tolist()))
    ax.plot([], [], "--", color=GREY, lw=1.7, label="Outside example limits")
    ax.legend(frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(.5, 1.015),
              fontsize=8.2, labelcolor=INK)
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_xlabel("Heart rate (bpm)", color=GREY, fontsize=8.5)
    ax.set_ylabel("Pin radius (mm)", color=INK, fontsize=8.5)
    fig.savefig(out/"range.png")
    plt.close(fig)
    return dict(earlier_floor_mm=low, design_radius_mm=high, curves=data)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    data = dict(mode="II", bore_mm=D, rod_mm=d, lead_mm_rev=lead, area_mm2=A,
                move_fraction=s, ramp_fraction=b, wave=wave(out), radius=radius_range(out))
    (out/"study28.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
