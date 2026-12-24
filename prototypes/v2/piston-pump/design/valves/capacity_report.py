"""Draw Study 27 example plots from the handler. Use Python 3, Matplotlib and Node."""
import argparse
import json
from pathlib import Path
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, StrMethodFormatter

SOURCE = Path(__file__).resolve().parent
CALCULATE = r"""
const E=require('./envelope24'),B=require('./barrel26'),O=require('./capacity27');
const x={...E.example(),cc:5,cr:6,ic:0,ir:0};
const duties=B.read('5,70\n7,50\n2,180');
const frontiers=[76,80,84,87].map(D=>O.frontier(x,B.size(x,D,duties)));
const sample=frontiers.find(f=>f.D===80),a=O.choose(x,sample);
const moves=[[7,50],[5,70],[5,120],[2,180]].map(([q,h])=>O.request(x,a,q,h,'II')[0]);
const {lower,upper,point}=a;
const target=O.choose(x,sample,'target',7150).point;
const blocked=O.request(x,a,7,40,'II')[0];
console.log(JSON.stringify({lower,upper,point,moves,blocked,target,
   curves:frontiers.map(({D,points})=>({D,points}))}));
"""
INK, TEAL, GREY = "#102F45", "#006E66", "#405E72"
palette = ["#9D5418", TEAL, "#2A5799", "#814A83"]


def canvas(height):
    fig, ax = plt.subplots(figsize=(7.26, height))
    for edge in ax.spines.values():
        edge.set_visible(False)
    ax.tick_params(length=0, pad=5, labelsize=8.1, colors=GREY)
    ax.set_axisbelow(True)
    return fig, ax


def endpoints(data, out):
    fig, ax = canvas(2.36)
    fig.subplots_adjust(left=.177, right=.974, bottom=.26, top=.85)
    lo, hi, centre = data["lower"], data["upper"], data["point"]["L"]/2
    ax.axvspan(lo, hi, color="#F1F7FA")
    for pos, name, colour in [(lo, "Rod limit", GREY), (centre, "Centre", GREY),
                              (hi, "Cap limit", GREY)]:
        ax.axvline(pos, color=colour, lw=.85, ls="--")
        ax.text(pos, 3.66, f"{name}  {pos:.2f}", ha="center", color=colour, fontsize=8)
    for j, row in enumerate(data["moves"]):
        a, b = row["bdc"], row["tdc"]
        ax.plot([a, b], [3-j, 3-j], lw=4.2, color=TEAL, solid_capstyle="round")
        ax.scatter([a, b], [3-j]*2, s=34, edgecolors="white", color=[INK, TEAL], zorder=4)
        for val, sign, align in [(a, -1, "right"), (b, 1, "left")]:
            ax.text(val+.56*sign, 3-j, f"{val:.2f}", ha=align, va="center", color=INK,
                    fontsize=8, bbox=dict(pad=.3, fc="white", ec="none"))
    ax.set_yticks([3, 2, 1, 0], [f"{r['q']} L/min · {r['h']} bpm" for r in data["moves"]])
    ax.set_xlim(10.5, 47.9)
    ax.set_ylim(-.54, 3.46)
    ax.set_xlabel("Plunger mid-plane from the inner rod plate (mm)", fontsize=8.7, color=GREY, labelpad=6)
    fig.savefig(out/"positions.png", dpi=260)
    plt.close(fig)


def coverage(data, out):
    fig, ax = canvas(2.8)
    fig.subplots_adjust(left=.11, right=.975, bottom=.20, top=.839)
    for trial, colour in zip(data["curves"], palette):
        x = [p["L"] for p in trial["points"]]
        y = [p["n"] for p in trial["points"]]
        ax.step(x, y, where="post", lw=1.7, label=f"{trial['D']} mm", color=colour)
        ax.scatter([x[0], x[-1]], [y[0], y[-1]], color=colour, s=23, zorder=4)
    p = data["target"]
    ax.scatter([p["L"]], [p["n"]], color=TEAL, s=28, zorder=5)
    ax.annotate("80 mm ID · 7,151 pairs", (p["L"], p["n"]), (62.95, 7148),
                ha="right", fontsize=7.35, color=TEAL,
                arrowprops=dict(arrowstyle="-", color=TEAL, linewidth=.7))
    ax.set_xlim(52.8, 63.25)
    ax.set_ylim(7105, 7196)
    ax.set_yticks([7110, 7130, 7150, 7170, 7191])
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.xaxis.set_major_locator(MultipleLocator(1))
    ax.grid(axis="y", color="#D2DFE6", linewidth=.7)
    ax.legend(frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(.5, 1.0),
              fontsize=8.3, labelcolor=INK)
    ax.set_xlabel("Minimum inner faceplate separation (mm)", fontsize=8.7, color=GREY, labelpad=5)
    ax.set_ylabel("Pairs covered", fontsize=8.7, color=GREY)
    fig.savefig(out/"coverage.png", dpi=260)
    plt.close(fig)


def main(out):
    out.mkdir(exist_ok=True, parents=True)
    data = json.loads(subprocess.check_output(["node", "-e", CALCULATE], cwd=SOURCE))
    (out/"study27.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    endpoints(data, out)
    coverage(data, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
