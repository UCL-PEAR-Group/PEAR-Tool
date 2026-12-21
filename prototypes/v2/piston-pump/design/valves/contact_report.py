"""PEAR Study 16. Check an assumed full-contact pressure on two stop lands.

Run python3 valves/contact_report.py plots16 from the design directory.
Requires NumPy and Matplotlib. The loads are hypothetical in-service bolt
forces, not preload settings. A negative pressure contradicts full contact.
The signed continuation is retained to display that contradiction. The
calculation does not predict the post-lift contact patch or the leakage.
"""
import argparse
import csv
from math import pi, sqrt
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Cap viewed externally, +x right and +y up. Lengths mm, forces N.
LANDS = ((38., 40.25), (45., 48.))
R = max(b for a,b in LANDS)
AREA = pi * sum(b*b-a*a for a,b in LANDS)
INERTIA = pi/4 * sum(b**4-a**4 for a,b in LANDS)
BOLT_R = 55.
PRESSURE = 300 * .133322387415 / 1000  # provisional sizing case, MPa
THRUST = PRESSURE*pi*90**2/4
MX, MY = 1200., 0.  # N mm
RING = 2400.  # N, centred resultant
SHIFTS = (0.,25.,50.)


def reactions(d):
    """The three unknown resultants are integral p, integral xp and integral yp."""
    a = np.arange(6)*pi/3
    B = np.array([500., 500.-d, 500.-d, 500., 500.+d, 500.+d])
    x, y = BOLT_R*np.cos(a), BOLT_R*np.sin(a)
    return np.array([B.sum()-THRUST-RING, x @ B+MY, y @ B-MX])


def check(d, target, coeff):
    """Gauss quadrature on each annulus using the polar area Jacobian."""
    expected = [3000.-THRUST-RING, MY, -MX-2*sqrt(3)*d*BOLT_R]
    np.testing.assert_allclose(target,expected,atol=1e-9,rtol=1e-12)
    errors = []
    for order in (16,32):
        # Two radial Gauss nodes integrate through degree three exactly.
        u, wu = np.polynomial.legendre.leggauss(2)
        v, wv = np.polynomial.legendre.leggauss(order)
        theta = pi*(1+v)
        integrals = np.zeros(3)
        for inner,outer in LANDS:
            r = ((outer+inner)+(outer-inner)*u[:,None])/2
            x, y = r*np.cos(theta), r*np.sin(theta)
            basis = np.array([np.ones_like(x), x, y])
            p = np.einsum("i,ijk->jk",coeff,basis)
            da = r*wu[:,None]*(outer-inner)/2*wv*pi
            integrals += (basis*p*da).sum(axis=(1,2))
        np.testing.assert_allclose(integrals,expected,atol=1e-8,rtol=1e-11)
        errors.append(np.abs(integrals-expected))
    return np.max(errors,axis=0)


def data():
    deg = np.arange(361)
    rad = np.deg2rad(deg)
    curves = []
    print(f"A = {AREA:.10f} mm², I = {INERTIA:.9f} mm⁴, cap thrust = {THRUST:.10f} N")
    for d in SHIFTS:
        forces = reactions(d)
        coeff = forces/np.array([AREA, INERTIA, INERTIA])
        errors = check(d,forces,coeff)
        p = coeff[0]+R*(coeff[1]*np.cos(rad)+coeff[2]*np.sin(rad))
        amp = R*np.hypot(*coeff[1:])
        lo,hi = coeff[0]-amp, coeff[0]+amp
        np.testing.assert_allclose([p[90],p[270],p[360]],[lo,hi,p[0]],atol=1e-12)
        curves.append(p)
        print(f"d = {d:g} N, N = {forces[0]:.10f} N, Hx = {forces[1]:.10f} N mm, "
              f"Hy = {forces[2]:.10f} N mm, p min/max = {lo:.10f}, {hi:.10f} MPa, "
              f"maximum absolute integration errors (N, N mm, N mm) = {errors}")
    # For this loading pattern the minimum is at +y and falls linearly with d.
    d_zero = ((3000.-THRUST-RING)*INERTIA/(R*AREA)-MX)/(2*sqrt(3)*BOLT_R)
    print(f"First zero at d = {d_zero:.9f} N, angle 90°")
    return deg,curves


def draw(path,deg,curves):
    ink,teal,copper = "#14364A","#006F6C","#B24C1B"
    with mpl.rc_context({"font.size":8.5,"text.color":ink,"xtick.color":ink,
                         "ytick.color":ink,"axes.labelcolor":ink,"pdf.fonttype":42}):
        fig=plt.figure(figsize=(520/72,184/72))
        ax=fig.add_axes([.114,.22,.85,.60])
        ax.set(xlim=(0,360),ylim=(-.17,.66),
               xlabel="Cap angle from +x, anticlockwise (°)",
               ylabel="Outer land pressure (MPa)")
        ax.set_xticks(np.arange(0,361,45))
        ax.set_yticks([-.1,0,.1,.2,.3,.4,.5,.6])
        ax.spines[["top","right"]].set_visible(False)
        for side in ("left","bottom"):
            ax.spines[side].set_color("#b7c9d2")
        ax.tick_params(length=0,pad=4)
        ax.set_axisbelow(True)
        ax.grid(color="#DAE6EC",lw=.5)
        ax.axhspan(-.17,0,facecolor="#FDEDE2",zorder=-1)
        ax.axhline(0,color=ink,lw=.9)
        for d,p,col,style in zip(SHIFTS,curves,[ink,teal,copper],["--","-","-"]):
            ax.plot(deg,p,color=col,lw=1.65,ls=style,label=f"d = {d:g} N")
            ax.plot(90,p[90],"o",color=col,ms=4.7,mew=.7,mec="white")
        ax.text(270,-.085,"Full contact invalid",color=copper,ha="center",va="center",weight="bold")
        fig.legend(loc="upper center",bbox_to_anchor=(.53,.995),ncol=3,frameon=False,columnspacing=3)
        fig.savefig(path,format="pdf",bbox_inches=None)
        plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    folder=parser.parse_args().directory
    deg,curves=data()
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"contact.csv").open("w",encoding="utf-8",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(["angle_deg","radius_mm"]+[f"p_d{d:g}N_MPa" for d in SHIFTS])
        writer.writerows(zip(deg,np.full_like(deg,R,dtype=float),*curves))
    draw(folder/"contact.pdf",deg,curves)


if __name__ == "__main__":
    main()
