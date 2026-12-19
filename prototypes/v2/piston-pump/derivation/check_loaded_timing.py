"""Independent numerical checks for Section 2.47. Offline design comparisons.

python check_loaded_timing.py              # Python 3, standard library
python check_loaded_timing.py --export     # rebuild Figs. 51-52 with Matplotlib
Uses the adjacent Section 2.46 motor and motion calculations. Quantities
are SI except input bore in mm, explicit mmHg conversion, beats/min and
L/min. The reference screw is a sensitivity calculation, not a measurement.
"""
import argparse
from math import cos, pi, sin, sqrt
from pathlib import Path
from random import Random

from check_asymmetry import (B0, D0_MM, JH, JM, KE, KH, KTS, L, LEAD, PEAK,
                             R, REST, SPLITS, STRESS, ULIM, close, direct,
                             duty, hpp, peak_u, phases, root)

HERE = Path(__file__).resolve().parent
KZ, TAU = LEAD / (2*pi), L/R
MMHG = 133.3224                       # [90]
SCREW = 264115.74e-15 * 7900          # Sec. 2.18 Rev F, proxy density [88-89]
JREF = JM + JH + SCREW
FIT = .04576223386814                  # Sec. 2.46, 40/60 resting trace only
DREF = 60.                            # discussion diameter, not a requirement
PTEST = 120 * MMHG                    # coordinate of the load plot, not outlet pressure
BASE = duty(*REST, .4)
TIMES = (BASE[0]/2, PEAK, FIT)


def b_of(diam):
    if diam <= 0:
        raise ValueError("Bore must be positive")
    return LEAD*(diam/1000)**2/8


def mm_of(b):
    return 1000*sqrt(8*b/LEAD)


def stage(case, a, kt, inertia=JREF):
    """Return C_U, C_I, active ramp index, local phase and max axial acceleration
    corrected for the electrical time constant (scaled by b)."""
    parts = phases(case, a)
    peaks = [peak_u(om, d, r, kt, inertia) for om, d, r in parts]
    volts, w = max(peaks)
    ci = max(inertia*abs(om)*KH/d for om, d, _ in parts) * B0
    # Back emf cancels in the per-kg term. Compute its exact peak.
    def accel(om, d, r):
        # hp = 4(y - y^3), hpp = 12 y^2 - 4, y = 1 - w.
        # Stationary points of r*hp + (tau/d)*hpp.
        t = TAU/d
        ys = [t/r+v*sqrt(t*t+1/3) for v in (-1, 1)]
        valid = [0., 1.] + [y for y in ys if 0 < y < 1]
        return abs(om)/d * max(abs(4*r*(y-y**3)+t*(12*y*y-4)) for y in valid)
    slope_b = max(accel(*part) for part in parts) * B0 * KZ
    return volts*kt/R*B0, ci, peaks.index((volts, w)), w, slope_b


def remaining(case, a, kt, diam, mass=0, pressure=0):
    """Allowable F under voltage, needed symmetric armature limit at F=0,
    sufficient force debit per kg and pressure capacity for F=0."""
    b = b_of(diam)
    cv, ci, _, _, slope = stage(case, a, kt, JREF+KZ**2*mass)
    f0 = (kt*ULIM/R - cv/b)/KZ
    return f0 - pressure*b/KZ, (ci/b+pressure*b)/kt, slope/b, f0*KZ/b


def interval(c, h, p):
    """Bore interval in mm for a positive inertial coefficient."""
    if p < 0 or c <= 0:
        raise ValueError("Require nonnegative magnitude and positive coefficient")
    disc = h*h - 4*p*c
    if h <= 0 or disc < 0:
        return None
    if p == 0:
        return mm_of(c/h), float("inf")
    den = h+sqrt(disc)
    return mm_of(2*c/den), mm_of(den/(2*p))


def earliest(case, kt, diam, budget, mass=0):
    """Earliest early peak under the voltage magnitude screen, for printed rows.
    A fixed interior phase and the acceleration maximum exclude shorter rises.
    Both signs of all four ramps are checked at the root.
    """
    b = b_of(diam)
    j = JREF + KZ*KZ*mass
    om = case[2]*B0/b
    ua = ULIM-R*KZ*budget/kt
    assert ua > 4*KE*om/9
    dc = R*j*om*KH/(kt*(ua-4*KE*om/9))
    d = root(lambda t: peak_u(om, t, 1, kt, j)[0]-ua, dc, case[0]/2)
    u, w = peak_u(om, d, 1, kt, j)
    close(u, ua)
    close(direct(w, om, d, 1, kt, j)[0], ua)
    close(direct(1-1/sqrt(3), om, dc, 1, kt, j)[0], ua)
    # For w with hpp nonnegative, voltage is increasing in 1/d.
    if hpp(w) < 0:
        assert direct(w, om, dc, 1, kt, j)[0] > ua
    available, i0, _, _ = remaining(case, d, kt, diam, mass)
    close(available, budget)
    return d, 1-2*d/case[0], i0+budget*KZ/kt


def max_mass(case, a, kt, diam, pressure, loss=0):
    """Maximum incremental mass for voltage. The feasible sublevel is convex."""
    def margin(m):
        return remaining(case, a, kt, diam, m, pressure)[0] - loss
    if margin(0) < 0:
        return None  # not used to infer infeasibility at positive mass
    hi = 1.
    while margin(hi) > 0:
        hi *= 2
    m = root(margin, 0, hi)
    close(margin(m), 0.)
    return m


def report():
    print("kz, tau, screw, screw eq, Jref, N per mmHg", KZ, TAU, SCREW,
          SCREW/KZ**2, JREF, MMHG*b_of(DREF)/KZ)
    for kt in KTS:
        print("Kt", kt)
        for a in TIMES:
            cv, ci, n, x, slope = stage(BASE, a, kt)
            h = kt*ULIM/R
            assert n == 0
            dp = mm_of(2*cv/h)
            df = mm_of(sqrt(cv/PTEST))
            dmin, dmax = interval(cv, h, PTEST)
            loss, i, debit, pc = remaining(BASE, a, kt, DREF, pressure=PTEST)
            mlim = max_mass(BASE, a, kt, DREF, PTEST)
            f0 = loss + PTEST*b_of(DREF)/KZ
            print(" a %.4f ms  peak V time %.4f ms  f0 %.6f N  debit %.5f N/kg"
                  " Pmax %.4f mmHg  F120 %.5f N I120 %.5f A  mlo %.5f kg  mlim %.5f kg" %
                  (a*1000, a*x*1000, f0, debit, pc/MMHG, loss, i, loss/debit, mlim))
            print("  D0 Pmax %.4f  DP %.4f  Popt %.4f  DF %.4f  Fopt %.4f  roots %.4f %.4f" %
                  (remaining(BASE, a, kt, D0_MM)[3]/MMHG, dp, h*h/(4*cv*MMHG), df,
                   (h-2*sqrt(cv*PTEST))/KZ, dmin, dmax))
            # An exact limiting mass for the motion envelope must attain equality.
            close(remaining(BASE, a, kt, DREF, mlim, PTEST)[0], 0.)
            assert 0 < loss/debit <= mlim
        for diam in [D0_MM, DREF]:
            for p in (0., PTEST):
                w = b_of(diam)*p/KZ
                print("  rise D %.5f P %.1f: t=%.5f ms A=%.6f I=%.6f A" %
                      (diam, p/MMHG, *as_display(earliest(BASE, kt, diam, w))))
        for case_id in (REST, STRESS):
            for s in SPLITS:
                c = duty(*case_id, s)
                a = c[0]/2 if case_id == STRESS else PEAK
                f, i, debit, pc = remaining(c, a, kt, DREF)
                cv, ci, n, x, slope = stage(c, a, kt)
                print("  duty", case_id, s, "ramp", n,
                      "F=%.4f N P=%.4f mmHg debit=%.5f N/kg Dp=%.4f mm" %
                      (f, pc/MMHG, debit, mm_of(2*cv*R/(kt*ULIM))))


def as_display(triple):
    return triple[0]*1000, triple[1], triple[2]


def verification():
    # Scaling and signed coefficients checked against the original torque
    # and winding equations on smooth, synthetic periodic load traces.
    rng = Random(247)
    sample_count = 0
    error_limits = [0., 0., 0.]
    for kt in KTS:
        for a in TIMES:
            t, ret = BASE[:2]
            for j, n in enumerate((64, 512, 4096)):
                partial = []
                for om, d, r in phases(BASE, a):
                    # Independent grid estimate of each voltage peak.
                    for x in range(n+1):
                        u, i = direct(x/n, om, d, r, kt, JREF)
                        partial.append(abs(u))
                exact = stage(BASE, a, kt)[0]*R/(kt*B0)
                error_limits[j] = max(error_limits[j], abs(exact-max(partial)))
            # The motion envelope with Jm alone recovers the preceding section.
            prev = stage(BASE, a, kt, JM)[0]*R/(kt*B0)
            if kt == KTS[0]:
                close(prev, {TIMES[0]:16.84559742069, PEAK:18.10843168418,
                             FIT:20.81797008161}[a], 1e-9)
            # Exercise pressure and friction with overlapping peaks and signs.
            for sgn in (-1., 1.):
                diam = rng.uniform(35, 98)
                b, ac = b_of(diam), pi*(diam/1000)**2/4
                m = rng.uniform(.01, 9)
                inertia = JREF + m*KZ**2
                angle_rate = 2*pi/(t+ret)
                # Synthetic p(t) is a sine. f(t) is proportional to shaft speed.
                amp, level = rng.uniform(1000, 27000), rng.uniform(-9000, 9000)
                visc = rng.uniform(.01, .25)
                pbound = abs(level)+amp*sqrt(1+(angle_rate*TAU)**2)
                parts = phases(BASE, a)
                fbound = max(visc*abs(v)*B0/b*(1+TAU*KH/d) for v, d, r in parts)
                w_bound = ac*pbound+fbound
                cv, ci, _, _, _ = stage(BASE, a, kt, inertia)
                start = vol = 0.
                ends = []
                for v, d, r in parts:
                    speed = v*B0/b
                    for l in range(501):
                        x = (l if r == 1 else 500-l)/500
                        phase = angle_rate*(start+l*d/500)
                        p = level+sgn*amp*sin(phase)
                        dp = sgn*amp*angle_rate*cos(phase)
                        w = speed*x*x*(2-x)**2
                        dw = speed*r*4*x*(1-x)*(2-x)/d
                        ddw = speed*(8-24*x+12*x*x)/(d*d)
                        f, df = visc*w, visc*dw
                        i = (inertia*dw+KZ*(p*ac+f))/kt
                        di = (inertia*ddw+KZ*(dp*ac+df))/kt
                        u = KE*w+R*i+L*di
                        close(i, (inertia*b*dw/b + b*p+KZ*f)/kt)
                        close(u*kt/R, (kt*KE/R*b*w+inertia*b*(dw+TAU*ddw))/b
                              + b*(p+TAU*dp) + KZ*(f+TAU*df))
                        assert abs(i)*kt <= ci/b+KZ*w_bound+1e-12
                        assert abs(u)*kt/R <= cv/b+KZ*w_bound+1e-12
                        if l in (0, 500):
                            ends.append(i)
                        sample_count += 1
                    start += d
                    vol += speed*b*d*8/15
                close(vol, 0.)
                for idx in (0, 2, 4, 6):
                    close(ends[idx-1], ends[idx])
    assert error_limits[-1] < 5e-6 and error_limits[-1] < error_limits[0]
    print("synthetic signed samples, error (V) at 64, 512, 4096", sample_count, error_limits)

    # Independent randomised test of both diameter bounds including the
    # zero-pressure and empty limits. The samples are numerical fixtures.
    count = 0
    for _ in range(10000):
        c = 10**rng.uniform(-9, -5)
        h = rng.uniform(-.03, .35)
        p = rng.choice((0., rng.uniform(0., 35000.)))
        diam = rng.uniform(15, 150)
        span = interval(c, h, p)
        b = b_of(diam)
        accepted = (span is not None and span[0] <= diam <= span[1])
        assert accepted == (c/b+p*b <= h)
        count += 1
    assert interval(1, 2, 1) == (mm_of(1), mm_of(1))
    assert interval(1, 0, 0) is None
    assert interval(1, 1, 0)[1] == float("inf")
    print("bore interval equivalence", count)

    # For every point of the plotted mass range compare the sufficient
    # linear condition to the exact extrema, retaining moving peak phases.
    count = 0
    for a in TIMES:
        for kt in KTS:
            f0, i0, debit, _ = remaining(BASE, a, kt, DREF, pressure=PTEST)
            for row in range(101):
                m = row/10
                f, im, _, _ = remaining(BASE, a, kt, DREF, m, PTEST)
                assert f >= f0-m*debit-1e-10
                assert im >= i0-1e-12
                count += 1
            # Check pressure- and loss-optimum diameters by differentiation
            # at nearby positive diameters, using the unreduced function.
            c = stage(BASE, a, kt)[0]
            for d, j in [(mm_of(2*c*R/(kt*ULIM)), 3), (mm_of(sqrt(c/PTEST)), 0)]:
                y = remaining(BASE, a, kt, d, pressure=PTEST)[j]
                for r in (.9999, 1.0001):
                    assert y > remaining(BASE, a, kt, d*r, pressure=PTEST)[j]
    print("mass bound checks", count)

    # Signed mass interval. Intersect both sides, including zero slopes,
    # and compare with direct tests on a time series of affine constraints.
    checked = 0
    for _ in range(1000):
        rows = [(rng.uniform(-2, 2), rng.uniform(-1, 1), -2., 2.) for k in range(8)]
        rows.append((rng.uniform(-2.1, 2.1), 0., -2., 2.))
        lo, hi = 0., float("inf")
        for z, slope, low, upper in rows:
            if slope == 0:
                if not low <= z <= upper:
                    hi = -1.
                continue
            end1, end2 = (low-z)/slope, (upper-z)/slope
            lo, hi = max(lo, min(end1, end2)), min(hi, max(end1, end2))
        for n in range(51):
            m = n/10
            assert (lo <= m <= hi) == all(l <= z+m*s <= u for z, s, l, u in rows)
            checked += 1
    print("signed mass interval equivalence", checked)


def export():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    navy, teal, rust, grey = "#153449", "#007575", "#B14D21", "#526B7C"
    plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "pdf.fonttype": 42})
    styles = [(navy, (0, (5, 2)), "171.43 ms   symmetric"),
              (teal, "-", "79 ms   reference peak"),
              (rust, (0, (3, 1, 1, 1)), "45.76 ms   RMS fit")]
    # The earliest peak is the first intersection with the chosen loss level.
    fig, ax = plt.subplots(figsize=(7.15, 3.12))
    fig.subplots_adjust(left=.112, right=.97, top=.87, bottom=.19)
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.grid(axis="y", lw=.55, color="#cfdbdf")
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=5, colors=navy)
    ax.set(xlim=(10, 172), ylim=(-18, 65), xlabel="Time to peak plunger speed (ms)",
           ylabel="Loss allowance (N)", xticks=[20, 40, 60, 80, 100, 120, 140, 160])
    ax.axhspan(-18, 0, color="#fbf2ec", zorder=-2)
    ax.axhline(0, color=grey, lw=.7)
    for a, txt in [(FIT, "45.76 ms"), (PEAK, "79 ms")]:
        ax.axvline(1000*a, color=grey, ls=(0, (2, 2)), lw=.7)
        ax.text(1000*a, 68, txt, color=grey, fontsize=8, ha="center")
    for d, col, style, ylab in [(DREF, teal, "-", 57.4), (D0_MM, navy, (0, (5, 2)), 24.2)]:
        aa = [.01+i*(BASE[0]/2-.01)/360 for i in range(361)]
        ff = [remaining(BASE, a, KTS[0], d, pressure=PTEST)[0] for a in aa]
        ax.plot([a*1000 for a in aa], ff, color=col, lw=2, ls=style)
        tip = earliest(BASE, KTS[0], d, b_of(d)*PTEST/KZ)[0]*1000
        ax.scatter([tip], [0], s=22, color=col, zorder=4)
        ax.text(tip+2, -7.4, "%.2f ms" % tip, color=col, fontsize=8)
        ax.text(128, ylab, "%.2f mm bore" % d, color=col, fontsize=8.5)
        for a in (FIT, PEAK):
            ax.scatter([1000*a], [remaining(BASE, a, KTS[0], d, pressure=PTEST)[0]],
                       color=col, s=14, zorder=4)
    ax.text(111, -11.5, "No allowance for additional loss", color=rust, fontsize=8)
    fig.savefig(HERE/"loaded-peak.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    for mode in ("mass", "bore"):
        fig, ax = plt.subplots(figsize=(7.15, 3.48))
        fig.subplots_adjust(left=.114, right=.975, top=.84, bottom=.17)
        ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
        ax.grid(axis="y", lw=.55, color="#cfdbdf")
        ax.tick_params(length=0, pad=5, colors=navy)
        ax.set_axisbelow(True)
        if mode == "mass":
            ax.set(xlim=(0, 10), ylim=(0, 60), xlabel="Additional equivalent moving mass (kg)",
                   ylabel="Loss allowance (N)", xticks=list(range(11)))
            for a, (col, line, label) in zip(TIMES, styles):
                pts = [i/16 for i in range(161)]
                if a == FIT:
                    end = max_mass(BASE, a, KTS[0], DREF, PTEST)
                    pts = [m for m in pts if m < end] + [end]
                y = [remaining(BASE, a, KTS[0], DREF, m, PTEST)[0] for m in pts]
                ax.plot(pts, y, color=col, ls=line, lw=2., label=label)
                if a == FIT:
                    ax.scatter([end], [0], s=19, color=rust, clip_on=False, zorder=6)
                    ax.annotate("9.53 kg at zero loss", xy=(end, 0), xytext=(6.45, 17.8),
                                color=rust, fontsize=8.4,
                                arrowprops=dict(arrowstyle="-", color=rust, lw=.8))
            ax.text(1.7, 9., "Below each curve the corresponding\nvoltage test passes.",
                    color=grey, fontsize=8.6, ha="left")
        else:
            ax.set(xlim=(28, 108), ylim=(0, 345), xticks=range(30, 111, 10),
                   yticks=[0, 60, 120, 180, 240, 300], xlabel="Cylinder internal diameter (mm)",
                   ylabel="Pressure allowance (mmHg)")
            ax.axhline(120, color=grey, lw=.9, ls=(0, (2, 2)))
            ax.axvline(60, color=grey, lw=.85, ls=(0, (2, 2)))
            ax.text(61.3, 316, "60 mm comparison", fontsize=8.4, color=grey)
            ax.text(71, 101, "120 mmHg comparison", fontsize=8.4, color=grey)
            for a, (col, line, label) in zip(TIMES, styles):
                c = stage(BASE, a, KTS[0])[0]
                h = KTS[0]*ULIM/R
                dstar = mm_of(2*c/h)
                start = mm_of(c/h)
                pts = [start] + [i/10 for i in range(280, 1081) if i/10 > start]
                y = [(h-c/b_of(d))/b_of(d)/MMHG for d in pts]
                ax.plot(pts, y, color=col, ls=line, lw=2., label=label)
                ax.scatter([dstar], [h*h/(4*c)/MMHG], s=22, color=col, zorder=5)
        ax.axhline(0, color=grey, lw=.8)
        fig.legend(loc="upper center", bbox_to_anchor=(.526, .996), frameon=False,
                   ncol=3, columnspacing=1.6, handlelength=2.4, fontsize=8.5, labelcolor=navy)
        fig.savefig(HERE/("loaded-"+mode+".pdf"), metadata={"CreationDate": None})
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true")
    args = parser.parse_args()
    report()
    verification()
    if args.export:
        export()
