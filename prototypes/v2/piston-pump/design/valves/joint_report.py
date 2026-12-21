"""Study 15 • Independent check of the synthetic six-bolt faceplate example.

Run python3 valves/joint_report.py /tmp/p15/plots from the design directory.
Requires Python 3.10+, NumPy, Matplotlib and Node.js. The CSV and PDF report
numerical checks, not instructions for assembly or a pressure rating.
See PDS_Pump.pdf p. 5 for the provisional pressures. All geometry, loads
other than pressure, limits and scatter assumptions below are illustrative.
The cap and rod checks are alternative free bodies, never summed.
"""
import argparse
import csv
import json
from math import cos, radians, sin, pi
from pathlib import Path
import subprocess

import numpy as np
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
KPA_PER_MMHG = 0.133322387415
PRESSURES = (0., 200., 250., 300.)
FACES = {"Cap": 0., "Rod": 8.}
PATTERN = dict(seal=90., n=6, pcd=110., phi=0., external=0., mx=1.2, my=0.,
               tool=16., hole=5.5, inner=96., plate=124., web=3.,
               ports=[dict(x=r*cos(pi/6), y=r*sin(pi/6), d=22., gap=1.) for r in (-26., 26.)])
PLATE = dict(a=45., t=4., E=70_000., nu=.30, wLimit=.020, sLimit=30.)
CLAMP = dict(seat=400., loss=80., capacity=900., gain=40., Clo=0., Chi=.30,
             d=5., kLo=.15, kHi=.22, err=.05)


def disc(p, edge):
    """Solid disc benchmark. Solve w(r)=A + B r² + C r⁴ in SI units."""
    a, t, E, v = PLATE["a"]/1000, PLATE["t"]/1000, PLATE["E"]*1e6, PLATE["nu"]
    rigidity = E*t**3/(12*(1-v*v))
    C = p/(64*rigidity)
    # Zero slope or zero radial bending moment at the supported edge.
    B = -2*C*a*a if edge == "clamped" else -2*C*a*a*(3+v)/(1+v)
    A = -B*a*a-C*a**4
    moments = []
    for r in (0., a):
        radial, hoop = 2*B + 12*C*r*r, 2*B + 4*C*r*r
        moments.extend((-rigidity*(radial+v*hoop), -rigidity*(hoop+v*radial)))
    stress = 6*max(map(abs, moments))/t**2/1e6
    w = A*1000
    return dict(w=w, stress=stress, tW=t*1000*(w/PLATE["wLimit"])**(1/3),
                tS=t*1000*(stress/PLATE["sLimit"])**.5)


def solve(mmhg, face):
    """Static equilibrium and torque extrema calculated independently of JS."""
    g, c = PATTERN, CLAMP
    p = mmhg*KPA_PER_MMHG*1000
    thrust = pi*p*((g["seal"]/2000)**2-(FACES[face]/2000)**2)
    theta = np.arange(g["n"])*2*pi/g["n"]+radians(g["phi"])
    x, y = g["pcd"]/2000*np.array((np.cos(theta), np.sin(theta)))
    # Minimum norm equilibrium distribution is the rigid equal-stiffness case.
    M = np.stack((np.ones_like(x), y, -x))
    loads = [thrust+g["external"], g["mx"], g["my"]]
    forces = np.linalg.lstsq(M, loads, rcond=None)[0]
    np.testing.assert_allclose(M @ forces, loads, atol=1e-11)
    q = max(0., max(forces))
    gaps = [np.hypot(x*1000-port["x"], y*1000-port["y"])-(g["tool"]+port["d"])/2
            - port["gap"] for port in g["ports"]]
    pattern = dict(thrust=thrust, q=q, toolGap=np.min(gaps))
    # Intersect all corners, including the least favourable share of load,
    # independent preload changes and the full torque-to-force scatter.
    fmin = max(c["seat"]+c["loss"]+(1-share)*q for share in [c["Clo"], c["Chi"]])
    fmax = min(c["capacity"]-c["gain"]-share*q for share in [c["Clo"], c["Chi"]])
    factors = [k*(c["d"]/1000)/(1+err) for k in [c["kLo"], c["kHi"]]
               for err in [-c["err"], c["err"]]]
    clamp = dict(fMin=fmin, fMax=fmax, tMin=fmin*max(factors), tMax=fmax*min(factors))
    return dict(pattern=pattern, clamp=clamp, forces=forces, clamped=disc(p, "clamped"),
                simple=disc(p, "simple"))


def verify():
    bridge = """
const args = JSON.parse(require('fs').readFileSync(0,'utf8'));
const results = args.map(x => {
  const pattern = require('./pattern.js').solve(x.pattern);
  const clamp = require('./clamp.js').solve({...x.clamp,q:pattern.q});
  const plate = require('./plate.js').solve(x.plate);
  return {pattern,clamp,...plate,forces:pattern.stations.map(s=>s.signed)};
});
process.stdout.write(JSON.stringify(results));
"""
    cases = [(p, face) for face in FACES for p in PRESSURES]
    args = [dict(pattern=dict(PATTERN, p=p*KPA_PER_MMHG, rod=FACES[face]), clamp=CLAMP,
                 plate=dict(PLATE, p=p*KPA_PER_MMHG)) for p, face in cases]
    raw = subprocess.run(["node", "-e", bridge], input=json.dumps(args), check=True,
                         cwd=HERE, text=True, capture_output=True)
    rows = []
    for (p, face), js in zip(cases, json.loads(raw.stdout), strict=True):
        ref = solve(p, face)
        for group in ("pattern", "clamp", "simple", "clamped"):
            for key, value in ref[group].items():
                np.testing.assert_allclose(value, js[group][key], rtol=1e-11, atol=1e-11)
        np.testing.assert_allclose(ref["forces"], js["forces"], atol=1e-11, rtol=1e-11)
        pattern, c = ref["pattern"], ref["clamp"]
        width = c["tMax"] - c["tMin"]
        if js["clamp"]["window"] != (width > 0):
            raise AssertionError("Different decisions for effective torque")
        row = dict(face=face, pressure_mmHg=p, pressure_kPa=p*KPA_PER_MMHG,
                   pressure_thrust_N=pattern["thrust"], peak_sector_N=pattern["q"],
                   min_tool_gap_mm=pattern["toolGap"], preload_lower_N=c["fMin"],
                   preload_upper_N=c["fMax"], torque_lower_Nm=c["tMin"],
                   torque_upper_Nm=c["tMax"], torque_width_Nm=width, overlap=width>0)
        for i, force in enumerate(ref["forces"], start=1):
            row[f"sector_{i}_N"] = force
        for edge in ("clamped", "simple"):
            for k, unit in [("w","mm"), ("stress","MPa"), ("tW","mm"), ("tS","mm")]:
                row[f"{edge}_{k}_{unit}"] = ref[edge][k]
        rows.append(row)
    print(f"{len(rows)} cases verified against Node.js, including all three reaction sums.")
    return rows


def draw(path):
    # The governing sector is unchanged in this example. Both bounds are
    # exactly affine in pressure. Two end values suffice for the entire plot.
    endpoints = [solve(p,"Cap")["clamp"] for p in (0.,320.)]
    low, high = [np.array([c[k] for c in endpoints]) for k in ("tMin", "tMax")]
    gap = high-low
    if not (gap[0]>0>gap[1]):
        raise ValueError("Expected a single crossing in the displayed range")
    crossing = 320*gap[0]/(gap[0]-gap[1])
    torque = (low[1]-low[0])*crossing/320+low[0]
    print(f"Cap torque overlap vanishes at {crossing:.5f} mmHg, {torque:.8f} N m.")
    teal, copper, ink, grid = "#006F6C", "#B24C1B", "#14364a", "#DAE6EC"
    with mpl.rc_context({"font.size": 8.5, "text.color": ink, "xtick.color": ink,
                         "ytick.color": ink, "axes.labelcolor": ink, "pdf.fonttype":42}):
        fig = plt.figure(figsize=(520/72,188/72))
        ax = fig.add_axes([.114,.223,.853,.595])
        ax.set(xlim=(0,320), ylim=(.558,.620), xlabel="Cap gauge pressure (mmHg)",
               ylabel="Effective torque (N m)")
        ax.set_xticks([0,50,100,150,200,250,300,320])
        ax.set_yticks([.56,.57,.58,.59,.60,.61,.62])
        ax.spines[["top","right"]].set_visible(False)
        for side in ("left","bottom"):
            ax.spines[side].set_color("#b7c9d2")
        ax.tick_params(length=0,pad=4)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=grid, linewidth=.5)
        for p in PRESSURES[1:]:
            ax.axvline(p, color="#647f8d",lw=.75,ls=(0,(3,3)),zorder=1)
        first, = ax.plot((0,320), low, color=teal, lw=1.75, label="Minimum")
        second, = ax.plot((0,320), high, color=copper, ls="--", lw=1.75, label="Maximum")
        feasible = ax.fill_between([0,crossing], [low[0],torque], [high[0],torque],
                                   color="#ccebe6", label="Overlap", zorder=.5)
        none = ax.fill_between([crossing,320], [torque,low[1]], [torque,high[1]],
                               color="#f7ccb2",label="No overlap", zorder=.5)
        ax.plot(crossing,torque,"o",ms=5,color=ink,mec="white",mew=.8,zorder=4)
        ax.annotate(f"{crossing:.1f} mmHg",xy=(crossing,torque),xytext=(194,.6135),
                    ha="right",va="center",weight="bold",fontsize=8.2,
                    arrowprops=dict(arrowstyle="-",color=ink,lw=.8,shrinkB=3))
        fig.legend(handles=[first,second,feasible,none],loc="upper center",
                   bbox_to_anchor=(.525,.995),frameon=False,ncol=4,columnspacing=2.4)
        fig.savefig(path, format="pdf", bbox_inches=None)
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    rows = verify()
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "joint.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    draw(folder / "torque.pdf")
