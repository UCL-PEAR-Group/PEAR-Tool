"""Section 2.46. Offline arithmetic for the split-quintic timing comparison.

python check_asymmetry.py             # standard library
python check_asymmetry.py --export    # also rebuild Figure 50 with Matplotlib
The ideal, unloaded comparisons are not controller commands or limits.
Equations use SI except for explicitly converted display quantities.
"""
import argparse
from math import fsum, isclose, pi, sqrt
from pathlib import Path

R, L, KE = 7.8, .005, 10.3 * 30 / (1000 * pi)     # [39, 58]
KTS = (.090, .098)
JM, JH = 2.14e-5, 3.19e-6                        # [39, 58] and Sec. 2.19
ULIM, LEAD = 24., .012                           # comparison, [44]
B0 = (15 / 8) * (5e-3 / 60) / .4 / (1600 * pi / 30)
D0_MM = 1000 * sqrt(8 * B0 / LEAD)
KH = 8 / (3 * sqrt(3))
PEAK = .079                                      # resting comparison only
SPLITS = (.4, .5, .6)
REST, STRESS = (5, 70), (7, 180)
HERE = Path(__file__).resolve().parent


def close(a, b, tol=1e-10):
    assert isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b)


def h(x):
    return (x * (2 - x))**2


def hp(x):
    return 4 * x * (2 - x) * (1 - x)


def hpp(x):
    return 8 - 24 * x + 12 * x**2


def root(f, lo, hi):
    """Bisect a bracketed sign change. No global monotonicity assumption."""
    left, right = f(lo), f(hi)
    if left == 0:
        return lo
    if right == 0:
        return hi
    assert left * right < 0, (lo, hi, left, right)
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) * left > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def poly(c, x):
    value = 0
    for a in reversed(c):
        value = value * x + a
    return value


def derivative(c):
    return [k * c[k] for k in range(1, len(c))]


def roots01(c):
    """Bracket polynomial roots between successive turning points."""
    if len(c) < 2:
        return []
    cuts = [0., *roots01(derivative(c)), 1.]
    values = [poly(c, x) for x in cuts]
    candidates = [x for x, v in zip(cuts[1:-1], values[1:-1])
                  if abs(v) < 1e-13 * max(map(abs, c))]
    for a, b, u, v in zip(cuts, cuts[1:], values, values[1:]):
        if u * v < 0:
            candidates.append(root(lambda x: poly(c, x), a, b))
    return sorted(candidates)


def voltage_poly(omega, d, r, kt, inertia):
    """Ascending powers of local phase. Omega carries direction."""
    a, b, c = KE * omega, R * r * inertia * omega / (d * kt), L * inertia * omega / (d*d*kt)
    return [8*c, 8*b - 24*c, 4*a - 12*b + 12*c, -4*a + 4*b, a]


def peak_u(omega, d, r, kt, inertia=JM):
    coeffs = voltage_poly(omega, d, r, kt, inertia)
    return max((abs(poly(coeffs, x)), x)
               for x in [0., 1., *roots01(derivative(coeffs))])


def direct(x, omega, d, r, kt, inertia=JM):
    """Independent point evaluation via current and its time derivative."""
    i = r * inertia * omega * hp(x) / (d * kt)
    di = inertia * omega * hpp(x) / (d**2 * kt)
    return KE * omega * h(x) + R*i + L*di, i


def rise_limit(omega, kt, inertia=JM):
    """Voltage-only lower bound on rise time, using positive speed magnitude."""
    assert 0 < KE * omega < ULIM
    floor = R * inertia * omega * KH / (kt * (ULIM - KE * omega * 4 / 9))
    d = root(lambda t: peak_u(omega, t, 1, kt, inertia)[0] - ULIM, floor, 2.)
    u, x = peak_u(omega, d, 1, kt, inertia)
    close(u, ULIM)
    close(direct(x, omega, d, 1, kt, inertia)[0], ULIM)
    # At this phase voltage is concave in reciprocal duration.
    # At 1/floor it strictly exceeds 24 V. All still shorter times
    # exceed 24 V at the acceleration maximum (zero jerk).
    assert hpp(x) < 0 and floor < d
    check = direct(x, omega, floor, 1, kt, inertia)[0]
    assert check > ULIM, (d, floor, x, check)
    close(direct(1-1/sqrt(3), omega, floor, 1, kt, inertia)[0], ULIM)
    return d, floor, x, check


def duty(q_lpm, bpm, s):
    beat = 60 / bpm
    angle = (q_lpm * 1e-3 / bpm) / B0
    t, ret = s * beat, (1-s) * beat
    return t, ret, 15*angle/(8*t), -15*angle/(8*ret)


def phases(case, a):
    t, ret, advance, back = case
    assert 0 < a <= t / 2
    return [(advance, a, 1), (advance, t-a, -1),
            (back, ret/2, 1), (back, ret/2, -1)]


def peaks(case, a, kt, inertia=JM):
    return [peak_u(*part, kt, inertia)[0] for part in phases(case, a)]


def current_rms(case, a, kt, inertia=JM):
    return sqrt(fsum((omega*inertia/kt)**2 * 128/(105*d)
                     for omega, d, _ in phases(case, a)) / sum(case[:2]))


def check_tables():
    print("b0, D0 (mm)", B0, D0_MM)
    for pair in (REST, STRESS):
        for s in SPLITS:
            c = duty(*pair, s)
            t, ret, advance, back = c
            close(advance*t, -back*ret)
            print(pair, s, "rpm", advance*30/pi, back*30/pi)
            for kt in KTS:
                d, floor, x, check = rise_limit(advance, kt)
                sym = peaks(c, t/2, kt)
                fits = d <= t/2 and max(sym[2:]) <= ULIM
                assert fits == (pair == REST or s == .5)
                if fits:
                    close(max(peaks(c, d, kt)), ULIM)
                print("   kt %.3f  earliest %.5f ms  A %s  sym(A,R) %.4f %.4f V  "
                      "sym Dmin %.4f mm  witness %.4f %.5f %.4f" %
                      (kt, 1000*d, ("%.5f" % (1-2*d/t)) if fits else "none",
                       max(sym[:2]), max(sym[2:]), D0_MM*sqrt(max(sym)/ULIM),
                       1000*floor, x, check))
                if pair == REST:
                    assert max(peaks(c, PEAK, kt)) < ULIM
                    print("     79ms  A %.6f  Umax %.5f  i@rise_limit %.5f" %
                          (1-2*PEAK/t, max(peaks(c, PEAK, kt)), JM*advance*KH/(kt*d)))
    c = duty(*REST, .4)
    t, ret, omega, back = c
    for kt in KTS:
        cap = root(lambda j: max(peaks(c, PEAK, kt, j))-ULIM, 0., 1.e-3)
        print("kt", kt, "Jmax, remaining after coupling body (1e-6)",
              cap*1e6, (cap-JM-JH)*1e6)
        for j in (JM, JM+JH):
            d = rise_limit(omega, kt, j)[0]
            close(max(peaks(c, d, kt, j)), ULIM)
            for a in (t/2, PEAK):
                u, w = peak_u(omega, a, 1, kt, j)
                close(u, max(peaks(c, a, kt, j)))
                ibounds = [r*j*speed*KH/(kt*dur) for speed, dur, r in phases(c, a)]
                margin = (ULIM-u)*kt/R
                print("   J %.7g  earliest %.4f ms  a %.4f ms  U %.6f V @ %.5f ms  "
                      "i [%.5f, %.5f] A  rms %.6f A  margin %.6f Nm or %.4f mmHg" %
                      (j, d*1e3, a*1e3, u, w*a*1e3, min(ibounds), max(ibounds),
                       current_rms(c, a, kt, j), margin, margin/(B0*133.3224)))


def checks():
    # Direct sampled values vs quartic extrema and exact full-cycle integrals.
    # Each ramp includes both endpoints. The composite trapezoid includes
    # each side of any discontinuity with the correct half weight.
    errors = []
    for n in (128, 2048, 16384):
        eu = ei = 0.
        count = 0
        for pair in (REST, STRESS):
            for s in SPLITS:
                c = duty(*pair, s)
                t, ret, advance, back = c
                for kt in KTS:
                    times = [t/2]
                    if pair == REST:
                        times.append(PEAK)
                    if pair == REST or s == .5:
                        times.append(rise_limit(advance, kt)[0])
                    for a in times:
                        total = 0.
                        for omega, d, r in phases(c, a):
                            count += 1
                            trace = [direct(k/n, omega, d, r, kt) for k in range(n+1)]
                            close(trace[0][1], 0.)
                            close(trace[-1][1], 0.)
                            peak = peak_u(omega, d, r, kt)[0]
                            eu = max(eu, abs(peak - max(abs(u) for u, _ in trace)))
                            total += d/n * fsum(i*i for _, i in trace)
                        irms = sqrt(total / (t + ret))
                        ei = max(ei, abs(irms-current_rms(c, a, kt)))
        errors.append((eu, ei))
        print("ramps, bins, U error (V), rms error (A)", count, n, eu, ei)
    assert errors[-1][0] < errors[0][0] and errors[-1][0] < 1e-6
    assert errors[-1][1] < 1e-10

    # Five-point Gauss rule, exact through degree nine.
    x1, x2 = (sqrt(5+z*2*sqrt(10/7))/3 for z in (-1, 1))
    w1, w2 = ((322+z*13*sqrt(70))/900 for z in (1, -1))
    nodes = [(0., 128/225), (x1, w1), (-x1, w1), (x2, w2), (-x2, w2)]

    def integral(f):
        return .5*fsum(weight*f((1+x)/2) for x, weight in nodes)

    close(integral(h), 8/15)
    close(integral(lambda w: hp(w)**2), 128/105)
    # Values here are synthetic, normalised test fixtures.
    for omega in (-1., 1.):
        for torque in (-1., 0., 1.):
            for a in (.01, .23, .5, .79, .99):
                for kt in KTS:
                    actual = 0.
                    for d, r in [(a, 1), (1-a, -1)]:
                        def square(w):
                            return (direct(w, omega, d, r, kt)[1] + torque/kt)**2
                        actual += d * integral(square)
                    expected = (torque**2 + (JM*omega)**2*128/105/(a*(1-a))) / kt**2
                    close(actual, expected)
    # For a varying load compare the z expansion with an independent
    # finite difference of current in time, on both velocity signs.
    for omega in (-1., 1.):
        for d, r in [(.23, 1), (.77, -1)]:
            for kt in KTS:
                for k in range(1, 100):
                    w = k/100
                    z = 1/d
                    load, slope = 1 - w + w*w, 2*w - 1
                    expanded = (KE*omega*h(w) + R*load/kt
                                + r*z*(R*omega*JM*hp(w)+L*slope)/kt
                                + z*z*L*omega*JM*hpp(w)/kt)

                    def current(dt):
                        x = w + r*dt/d
                        return (1-x+x*x+JM*omega*r*hp(x)/d)/kt
                    dt = 1e-6
                    numeric = (KE*omega*h(w) + R*current(0)
                               + L*(current(dt)-current(-dt))/(2*dt))
                    close(expanded, numeric, 1e-9)
    print("Signed torque, current integration and voltage checks passed.")


def shape_check():
    """RMS comparison using the anchored trace and piecewise quadrature of Sec. 2.45.

    The search interval contains all early timings that could pass either
    voltage check. Verify the candidate directly for each torque constant.
    The interpolation remainder bounds the gap in the objective, not timing.
    """
    import check_reference_wave as wave
    data = times, flow = wave.reference()
    max_slope = max(abs((b-a)/(v-u)) for a, b, u, v in
                    zip(flow, flow[1:], times, times[1:]))
    norm = fsum(w*(wave.interpolate(t, times, flow)-wave.MEAN)**2
                for t, w in wave.nodes(times))
    print("reference slope, norm", max_slope, norm)
    for s in SPLITS:
        c = duty(*REST, s)
        t = c[0]
        close(t, wave.T*s)
        close(PEAK, wave.TP)
        qpk = 15*wave.V/(8*t)
        lower = min(rise_limit(c[2], kt)[0] for kt in KTS)

        def score(a):
            return wave.score(data, t, a)[0]

        def slope(a):
            # Derivative of cross integral, via the local ramp coordinates.
            val = []
            for x, weight in wave.nodes(times+[a, t]):
                if x >= t:
                    break
                d, r = (a, 1) if x <= a else (t-a, -1)
                w = (x if r == 1 else t-x)/d
                val.append(-r * weight * wave.interpolate(x, times, flow)*w*hp(w)/d)
            return qpk * fsum(val)

        n = 1024
        dx = (t/2 - lower)/n
        grid = [score(lower + i*dx) for i in range(n+1)]
        idx = grid.index(min(grid))
        assert 0 < idx < n
        left, right = lower+(idx-1)*dx, lower+(idx+1)*dx
        assert slope(left) > 0 and slope(right) < 0
        a = root(slope, left, right)
        e = score(a)
        assert e <= min(grid) + 1e-13
        gap = 16*qpk*max_slope/(15*norm) * dx**2 / 8
        assert 0 <= min(grid)**2 - e**2 <= gap < 2e-6
        print("split", s, "grid 256, 1024, refined, D^2 gap",
              min(grid[::4]), min(grid), e, gap)
        for kt in KTS:
            earliest = rise_limit(c[2], kt)[0]
            assert max(peaks(c, a, kt)) < ULIM
            print("  kt", kt, "ms, D%, peak V/A, D% at earliest", 1000*a, 100*e,
                  max(peaks(c, a, kt)), JM*c[2]*KH/(kt*a), 100*score(earliest))
            if s == .4:
                for when in (t/2, PEAK, a, earliest):
                    print("    timing, D%, U, current, RMS, margin", when, 100*score(when),
                          max(peaks(c, when, kt)), JM*c[2]*KH/(kt*when),
                          current_rms(c, when, kt), (24-max(peaks(c, when, kt)))*kt/R)


def export():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "pdf.fonttype": 42})
    navy, teal, ochre, slate = "#153449", "#007575", "#ae461d", "#566e7b"
    c, kt = duty(*REST, .4), KTS[0]
    t = c[0]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7.1, 3.77))
    fig.subplots_adjust(left=.104, right=.973, top=.83, bottom=.15, hspace=.19)
    for ax in axes:
        ax.set_xlim(0, 860)
        ax.axvspan(t*1000, 860, color="#f0f4f6")
        ax.axvline(79, color=teal, lw=.8, alpha=.55, ls=":")
        ax.axvline(t*1000, color=slate, lw=.65)
        ax.axhline(0, color=slate, lw=.65)
        ax.grid(axis="y", lw=.5, color="#cfd9dc")
        ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
        ax.tick_params(axis="both", length=0, pad=4, colors=navy, labelsize=8.4)
    axes[0].set(ylim=(-15, 26), yticks=[-12, 0, 12, 24], ylabel="Voltage (V)")
    axes[0].axhline(24, color=ochre, ls=(0, (4, 3)), lw=.9)
    axes[1].set(ylim=(-.47, .91), yticks=[-.4, 0, .4, .8], ylabel="Current (A)",
                xticks=list(range(0, 851, 100)), xlabel="Time from start of advance (ms)")
    for a, col, style, width in [(PEAK, teal, "-", 1.9), (t/2, navy, (0, (3, 2)), 1.35)]:
        start = 0
        for omega, d, r in phases(c, a):
            x = [k/600 for k in range(601)]
            values = [direct(u if r == 1 else 1-u, omega, d, r, kt) for u in x]
            for i, ax in enumerate(axes):
                ax.plot([(start + u*d)*1000 for u in x], [v[i] for v in values],
                        color=col, ls=style, lw=width)
            start += d
    u, w = peak_u(c[2], PEAK, 1, kt)
    axes[0].scatter([w*79], [u], s=17, zorder=6, color=ochre)
    axes[0].annotate("18.1 V at 61.8 ms", (79*w, u), (201, 17.3), fontsize=8, color=ochre,
                     arrowprops={"arrowstyle": "-", "color": ochre, "lw": .75},
                     bbox=dict(fc="white", ec="none", pad=.4))
    axes[0].text(590, 13, "Return", color=slate, ha="center", fontsize=9)
    axes[1].text(206, .59, "Advance", color=slate, ha="center", fontsize=9)
    axes[1].text(91, .57, "79 ms", color=teal, fontsize=8)
    handles = [Line2D([], [], color=teal, lw=2, label="Split advance"),
               Line2D([], [], color=navy, lw=1.5, ls=(0, (3, 2)), label="Symmetric advance"),
               Line2D([], [], color=ochre, lw=1, ls=(0, (4, 3)), label="Upper voltage limit")]
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(.525, .997), columnspacing=1.8, labelcolor=navy)
    fig.savefig(HERE / "asymmetry-comparison.pdf", metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true")
    args = parser.parse_args()
    check_tables()
    checks()
    shape_check()
    if args.export:
        export()
