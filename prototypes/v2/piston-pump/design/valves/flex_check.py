"""PEAR Study 17 · independent check of the worked strip comparison.

From the design directory run python3 valves/flex_check.py [directory].
NumPy is required. An optional output directory receives flex.csv.
Loads and dimensions are hypothetical. Each result is a pitch average
under a unit line load, not a peak, a seal gap or a pressure rating.
"""
import argparse
import csv
from functools import lru_cache
from math import asin, pi
from pathlib import Path

import numpy as np

# N, mm, radians. For each case give radial width, stock, recess and boss.
# The wide strip is r = 12–52 mm. The narrow control is r = 38–48 mm.
DESIGNS = {
    "through":  (40.,  8., 0., 0.),
    "recessed": (40.,  8., 3., 0.),
    "thick":    (40., 10., 3., 0.),
    "boss":     (40.,  8., 3., 2.),
    "narrow":   (10.,  8., 0., 0.),
}
R = 42.625                  # radius of unrolled line, mm
E, NU = 70000., .30         # MPa, dimensionless
KG = (5/6)*E/(2*(1+NU))     # effective shear modulus, MPa
Q = 1.                      # common distributed load, N/mm
PORT_R = 26.
PORT = pi/6
RADII = (8., 11., 14.)     # through, recess and boss radii, mm


def section(design, angle_rad, stock=None):
    """Return area, centroidal second moment and centroid in mm², mm⁴, mm.

    Use signed raw area moments about the wet face. In the worked wide
    strip the largest feature fits entirely in r = 12–40 mm. The groove
    starts at r = 40.25 mm. No clipping or overlap subtraction is needed.
    The two opposed ports give a half-turn periodic distance to the ray.
    The narrow control excludes the ports and boss by definition.
    """
    width, t, cut, rise = DESIGNS[design]
    if stock is not None:
        t = stock
    angle_rad = np.asarray(angle_rad)
    patches = [(np.full_like(angle_rad, width, dtype=float), 0., t),
               (-4.75, 0., 2.64)]  # groove
    if design != "narrow":
        d2 = (PORT_R*np.sin(angle_rad-PORT))**2
        h, c, b = (2*np.sqrt(np.maximum(r*r-d2, 0.)) for r in RADII)
        patches.extend([(-h, 0., t), (h-c, t-cut, t), (b-c, t, t+rise)])
    A, first, second = (sum(w*(hi**k-lo**k)/k for w, lo, hi in patches)
                        for k in (1, 2, 3))
    z = first/A
    return A, second-z*first, z


@lru_cache(maxsize=None)
def rule(order):
    """Gauss–Legendre points mapped to [0, 1] with flat ends."""
    s, w = np.polynomial.legendre.leggauss(order)
    # The change of variable removes square-root chord slopes at tangency.
    return .5*(1+np.sin(.5*pi*s)), w*(pi/4)*np.cos(.5*pi*s)


def samples(a, b, order):
    """Split a pitch at all tangencies before integrating along x in mm."""
    edges = [a, b]
    for r in RADII:
        alpha = asin(r/PORT_R)
        for axis in (PORT, PORT+pi, PORT+2*pi):  # boss wraps 360°
            for theta in (axis-alpha, axis+alpha):
                if a < theta < b:
                    edges.append(theta)
    edges = np.array(sorted(edges))
    s, w = rule(order)
    da = np.diff(edges)[:, None]
    angle = edges[:-1, None]+da*s
    return angle.ravel(), (R*da*w).ravel()


def pitch_result(design, n, index, order=32, stock=None):
    """Solve one pitch with both end rotations free or both restrained."""
    a, b = index*2*pi/n, (index+1)*2*pi/n
    angle, dx = samples(a, b, order)
    length = 2*pi*R/n
    x = R*(angle-a)
    A, I, _ = section(design, angle, stock)
    # The squared norm of the weighted moment and shear fields gives
    # twice strain energy in N mm. Each column represents a unit end
    # moment. Solve the least-squares problem without normal equations.
    bend = np.sqrt(dx/(E*I))
    shear = np.sqrt(dx/(KG*A))
    base = np.r_[bend*Q*x*(length-x)/2, shear*Q*(length/2-x)]
    B = np.column_stack((np.r_[bend*(1-x/length), -shear/length],
                         np.r_[bend*x/length, shear/length]))
    moments, _, rank, _ = np.linalg.lstsq(B, -base, rcond=None)
    if rank != 2:
        raise ArithmeticError("End moment fields are dependent")
    fixed = base+B@moments
    scale = 1000/(Q*length)  # convert mean displacement to µm
    return dict(design=design, n=n, pitch=index+1, start_deg=index*360/n,
                end_deg=(index+1)*360/n, L_mm=length,
                pinned_um=scale*(base@base), fixed_um=scale*(fixed@fixed),
                pinned_shear_um=scale*np.sum(base[x.size:]**2),
                fixed_shear_um=scale*np.sum(fixed[x.size:]**2),
                Ml_Nmm=moments[0], Mr_Nmm=moments[1])


def cases(order=32):
    return [pitch_result(d, n, i, order) for d in DESIGNS
            for n in (6, 8) for i in range(n)]


def matching_stock(rows, mode):
    """Compare the six-pitch stock with eight pitches at 8 mm, same recess."""
    target = max(z[mode] for z in rows if z['design']=='recessed' and z['n']==8)
    lo, hi = 8., 16.
    for _ in range(25):
        t = (lo+hi)/2
        value = max(pitch_result("recessed", 6, i, stock=t)[mode] for i in range(6))
        if value > target:
            lo = t
        else:
            hi = t
    assert 8. < lo < hi < 16.
    return hi


def check():
    """Check dimensional limits, symmetry, monotonicity and quadrature."""
    # Hand subtraction on the port axis. Net groove area = 12.54 mm².
    areas = [179.46, 161.46, 209.46, 173.46, 67.46]
    np.testing.assert_allclose([section(d, PORT)[0] for d in DESIGNS], areas)
    rows = cases(32)

    def values(data):
        return np.array([[r["pinned_um"], r["fixed_um"]] for r in data])

    for order in (8, 16, 64):
        trial = values(cases(order))
        change = np.max(np.abs(trial-values(rows)))
        print(f"Max change from order 32 to {order} = {change:.3g} µm")
        if order == 64:
            np.testing.assert_allclose(trial, values(rows), rtol=1e-10, atol=1e-12)
    D = values(rows).reshape(len(DESIGNS), 14, 2)
    np.testing.assert_array_less(D[:, :, 1], D[:, :, 0])
    for n, start in ((6, 0), (8, 6)):
        arr = D[:, start:start+n, :]
        np.testing.assert_allclose(arr[:, :n//2], arr[:, n//2:], atol=1e-12)
        # Exact mean deflection for a uniform section including shear.
        L = 2*pi*R/n
        A, I, _ = section("narrow", 0.)
        expected = 1000*Q*(L**4/(np.array([120., 720.])*E*I)
                           + L**2/(12*KG*A))
        np.testing.assert_allclose(arr[-1], np.tile(expected, (n, 1)), rtol=1e-11)
        for row in rows:
            if row["n"] == n and row["design"] == "narrow":
                np.testing.assert_allclose([row["Ml_Nmm"], row["Mr_Nmm"]],
                                           -Q*L**2/12, rtol=1e-11)
        print(f"{n} bolts · largest pitch means (µm)")
        for d, (p, f) in zip(DESIGNS, arr.max(axis=1)):
            print(f"  {d:10s}  pinned {p:.8f}  fixed {f:.8f}")
    # Removing the shoulder cannot stiffen the through-bored section.
    # Thickening or adding the boss cannot soften the recessed one.
    for stiff in (0, 2, 3):
        np.testing.assert_array_less(D[stiff], D[1]+1e-12)
    print("Six-bolt matching thickness, mm", [matching_stock(rows,m) for m in ("pinned_um","fixed_um")])
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?")
    folder = parser.parse_args().directory
    rows = check()
    if folder:
        folder.mkdir(exist_ok=True, parents=True)
        with (folder/"flex.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
