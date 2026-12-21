"""Study 16 • Proposed bolt layouts, measured in each end's outside view.

Run python3 valves/clock_report.py /tmp/p15/plots16 with Matplotlib.
The figure shows the cap view. Each local +y points up. The rear view
reflects a physical through-axis in the y-axis, reversing angular order.
The cap and rod-side valves use the same *local* angles on different plates.
Their two sets of positions therefore do not coincide in a shared view.
All dimensions are synthetic study inputs in mm. The outer service discs
are projected working spaces. Their plate-edge overhang is not a hole.
"""
import argparse
import csv
from math import cos, sin, radians, degrees, atan2, hypot, isclose, pi
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, Wedge

COUNTS = (6, 8)
PCD, PHI = 110., 0.
PLATE, BARREL, BORE = 124., 96., 76.
GLAND, WIDTH = 90., 4.75
HOLE, TOOL = 5.5, 16.
PORT_RADIUS, PORT_OD, PORT_GAP = 26., 22., 1.
INK, TEAL, COPPER = "#14364A", "#006F6C", "#B24C1B"
METAL, RING, SERVICE = "#EEF4F6", "#F6D7C4", "#CEEBE6"
MUTED = "#547687"


def polar(r, angle):
    a = radians(angle)
    return tuple(0. if abs(v)<1e-12 else v for v in (r*cos(a), r*sin(a)))


def ports():
    return [polar(PORT_RADIUS, angle) for angle in (30., 210.)]


def free_space(x, y):
    """Clearance beyond the additional port/tool gap, in the local view."""
    return min(hypot(x-u, y-v) for u,v in ports()) - (TOOL+PORT_OD)/2 - PORT_GAP


def centres(n):
    """Match physical holes independently against both local bolt circles."""
    pitch = 360./n
    targets = [polar(PCD/2, PHI + i*pitch) for i in range(n)]
    rows = []
    for i,(x,y) in enumerate(targets):
        distances = [hypot(x+u, y-v) for u,v in targets]
        j = distances.index(min(distances))
        u, v = targets[j]
        if distances[j] > 1e-10:
            raise ValueError("No coincident rear station")
        theta = degrees(atan2(y,x))%360
        beta = degrees(atan2(v,u))%360
        if abs((theta+beta)%360-180.)>1e-9:
            raise AssertionError("Invalid mirrored angle")
        rows.append(dict(n=n, cap_no=i+1, cap_deg=theta, cap_x_mm=x, cap_y_mm=y,
                         rear_no=j+1, rear_deg=beta, rear_x_mm=u, rear_y_mm=v,
                         axis_mismatch_mm=distances[j],
                         cap_tool_margin_mm=free_space(x,y),
                         rear_tool_margin_mm=free_space(u,v)))
    if sorted(r["rear_no"] for r in rows) != list(range(1,n+1)):
        raise AssertionError("Rear station mapping must be one-to-one")
    for r,s in zip(targets, targets[1:]+targets[:1]):
        if not isclose(hypot(r[0]-s[0],r[1]-s[1]), PCD*sin(pi/n), abs_tol=1e-10):
            raise AssertionError("Neighbour chord mismatch")
    return rows


def layout(ax, rows):
    ax.set(xlim=(-74,74), ylim=(-74,74), aspect="equal")
    ax.axis("off")

    def circle(xy, d, edge, face="none", width=.8, **opts):
        ax.add_patch(Circle(xy,d/2,edgecolor=edge,facecolor=face,lw=width,**opts))

    circle((0,0), PLATE, INK, METAL, width=1.)
    circle((0,0), BARREL, MUTED, "white")
    ax.add_patch(Wedge((0,0), GLAND/2, 0, 360, width=WIDTH,
                       edgecolor=COPPER, facecolor=RING, lw=.48))
    circle((0,0), BORE, TEAL, width=.9)
    for pt in ports():
        circle(pt, PORT_OD, TEAL, SERVICE, width=.85)
    u,v = polar(37,30)
    ax.plot([-u,u],[-v,v],lw=.55,color=TEAL,ls=(0,(5,2,1,2)),zorder=2)
    for x,y in ports():
        ax.plot(x,y,marker="+",ms=5,mew=.85,color=TEAL)
    for row in rows:
        x,y = row["cap_x_mm"],row["cap_y_mm"]
        circle((x,y), TOOL, COPPER, width=.85, ls=(0,(2,1.2)), zorder=3)
        sx,sy = polar(63, row["cap_deg"])
        ax.plot([0,sx],[0,sy],color=MUTED,lw=.45,ls=(0,(6,2,1,2)),zorder=1.5)
        circle((x,y), HOLE, INK, INK, width=.5,zorder=4)
        ax.text(*polar(69,row["cap_deg"]),str(row["cap_no"]),
                ha="center",va="center",weight="bold",color=INK,fontsize=8.5)
    circle((0,0), PCD, MUTED, width=.6, ls=(0,(5,2,1,2)))
    ax.plot(0,0,marker="+",ms=6,mew=1,color=INK)


def draw(path, cases):
    # Both boxes have exactly the same width/height and physical scale.
    W,H = 520.,241.
    scale = 1.28
    side = 148*scale
    with mpl.rc_context({"font.size": 8.2, "text.color": INK, "pdf.fonttype":42}):
        fig=plt.figure(figsize=(W/72,H/72))
        for cx,rows in zip((116.,404.),cases):
            ax=fig.add_axes([(cx-side/2)/W,(130-side/2)/H,side/W,side/H])
            layout(ax,rows)
            n=len(rows)
            fig.text(cx/W,230/H,f"{n} bolts   /   {360/n:g}° spacing",size=9.5,
                     va="center",ha="center",weight="bold")
        # Reference arrows and a length scale preserve legibility at report size.
        key=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(0,H),frame_on=False)
        key.axis("off")
        key.text(260,201,"Cap view",ha="center",weight="bold")
        key.text(260,187,"PCD 110 mm",ha="center")
        for point in [(271,139),(244,166)]:
            key.annotate("",xy=point,xytext=(244,139),arrowprops=dict(
                arrowstyle="-|>",lw=.9,color=INK,shrinkA=0,shrinkB=0))
        key.text(274,139,"+x",va="center")
        key.text(244,170,"+y",ha="center")
        key.text(260,116,"Scale (mm)",ha="center",size=7.7)
        key.plot([260-20*scale,260+20*scale],[104,104],color=INK,lw=1)
        for val in (0,20,40):
            x=260+(val-20)*scale
            key.plot([x,x],[101,107],color=INK,lw=.9)
            key.text(x,91,str(val),ha="center",size=7.5)
        key.text(260,71,"Rear transform",ha="center",weight="bold")
        key.text(260,58,"x → −x",ha="center")
        key.text(260,46,"y unchanged",ha="center",size=7.7)
        handles=[Patch(facecolor=METAL,edgecolor=INK,label="Plate Ø124"),
                 Line2D([],[],lw=1,color=MUTED,label="Barrel Ø96"),
                 Patch(facecolor=RING,edgecolor=COPPER,label="Gland Ø90"),
                 Line2D([],[],lw=1.2,color=TEAL,label="Bore Ø76"),
                 Patch(facecolor=SERVICE,edgecolor=TEAL,label="Valve space Ø22"),
                 Line2D([],[],lw=1,ls="--",color=COPPER,label="Tool Ø16"),
                 Line2D([],[],ls="none",marker="o",ms=5,color=INK,label="Hole Ø5.5")]
        fig.legend(handles=handles,loc="center",bbox_to_anchor=(.5,24/H),frameon=False,
                   ncol=7,handlelength=1.35,handletextpad=.5,columnspacing=1.1,fontsize=7.8)
        fig.text(.5,7.5/H,"Diameters in mm   ·   First bolt on +x   ·   Each face has local ports at 30° and 210°",
                 size=7.9,ha="center",va="center",color=MUTED)
        fig.savefig(path,format="pdf",bbox_inches=None)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    folder.mkdir(exist_ok=True, parents=True)
    cases = [centres(n) for n in COUNTS]
    with (folder/"centres.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=cases[0][0].keys())
        writer.writeheader()
        for rows in cases:
            for row in rows:
                writer.writerow({k:round(v,9) for k,v in row.items()})
            print(f"{len(rows)} bolts, rear order {[r['rear_no'] for r in rows]}, "
                  f"minimum cap margin {min(r['cap_tool_margin_mm'] for r in rows):.5f} mm, "
                  f"minimum rear margin {min(r['rear_tool_margin_mm'] for r in rows):.5f} mm.")
    draw(folder/"layout.pdf",cases)


if __name__ == "__main__":
    main()
