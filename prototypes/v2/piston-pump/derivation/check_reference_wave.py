"""PEAR Section 2.45 arithmetic and figure. This is an offline comparison.

python check_reference_wave.py              # standard library checks
python check_reference_wave.py --export     # also rebuild CSV and plot (Matplotlib)

Units here: seconds, mL, mL/s. See reference-ordinates.txt for the input
data and MIT notice. The calculated trace is a PEAR adaptation, not a
recording, a PWDB subject or a hardware command.
"""
import argparse
from bisect import bisect_right
import csv
import hashlib
from math import fsum, isclose, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
HR, MEAN = 70, 5000 / 60
T = 60 / HR
V = MEAN*T
TP, TE, TR, R = .079, .282, .309, .73
SPLITS = [.4, .5, .6]
DATA_HASH = "1acfe3999f0abe79130651fefd5fe24a622de168867be05cb7b1d9279bfef9d8"


def same(a, b, tol=3e-11):
    assert isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b)


def trap(t, y):
    return fsum((b-a)*(p+q)/2 for a, b, p, q in zip(t, t[1:], y, y[1:]))


def interpolate(t, x, y):
    i = min(len(x)-2, max(0, bisect_right(x, t)-1))
    return y[i]+(t-x[i])/(x[i+1]-x[i])*(y[i+1]-y[i])


def reference(tp=TP, te=TE, r=R):
    """Anchor onset, peak, downward zero and stop. Scale each lobe by area."""
    assert 0 < tp < te < te+(TR-TE) < T and r >= 0
    content = (HERE/'reference-ordinates.txt').read_text(encoding='utf8')
    assert hashlib.sha256(content.encode()).hexdigest() == DATA_HASH
    raw = [float(s) for s in content.splitlines() if s and not s.startswith('#')]
    p = raw.index(max(raw))
    j = next(i for i, x in enumerate(raw) if x < 0)
    assert (len(raw), p, j) == (309, 80, 282)
    assert all(y > 0 for y in raw[:j]) and all(y < 0 for y in raw[j:])
    z = j-1 + raw[j-1]/(raw[j-1]-raw[j])
    loc = [-1, p, z, len(raw)]
    times = [0., tp, te, te+(TR-TE)]
    knots = [-1]+list(range(j))+[z]+list(range(j, len(raw)+1))
    t = [interpolate(k, loc, times) for k in knots]+[T]
    y = [0.]+raw[:j]+[0.]+raw[j:]+[0., 0.]
    assert len(t) == len(y) and all(b > a for a, b in zip(t, t[1:]))
    plus, minus = [max(a, 0.) for a in y], [max(-a, 0.) for a in y]
    f1, f2 = (V+r)/trap(t, plus), r/trap(t, minus)
    q = [a*f1-b*f2 for a, b in zip(plus, minus)]
    same(trap(t, q), V)
    same(trap(t, [max(-a, 0.) for a in q]), r)
    same(t[q.index(max(q))], tp)
    return t, q


def flow(t, duration, peak):
    """Section 2.15, no cruise. This expression includes the symmetric case."""
    if not 0 < t < duration:
        return 0.
    w = t/peak if t < peak else (duration-t)/(duration-peak)
    return (15*V/(8*duration))*(w*(2-w))**2


def cases():
    for s in SPLITS:
        yield f'sym_{round(100*s)}', s*T, s*T/2
    for s in SPLITS:
        yield f'split_{round(100*s)}', s*T, TP
    yield 'sym_282ms', TE, TE/2
    yield 'split_282ms', TE, TP
    duration = 15*V/(8*max(reference()[1]))  # fixed at the baseline in sensitivity checks
    yield 'split_peak_match', duration, TP


def nodes(cuts):
    """5-point Gauss on each smooth interval, exact to degree 9."""
    a, b = (sqrt(5+sg*2*sqrt(10/7))/3 for sg in (-1, 1))
    wa, wb = ((322+sg*13*sqrt(70))/900 for sg in (1, -1))
    cuts = sorted(set(cuts))
    for t0, t1 in zip(cuts, cuts[1:]):
        m, d = (t0+t1)/2, (t1-t0)/2
        for p, w in ((-b, wb), (-a, wa), (0., 128/225), (a, wa), (b, wb)):
            yield m+d*p, d*w


def score(ref, duration, peak):
    times, q = ref
    pts = [(w, interpolate(t, times, q), flow(t, duration, peak))
           for t, w in nodes(times+[duration, peak])]
    for idx in (1, 2):
        same(fsum(pt[0]*pt[idx] for pt in pts), V)
    den = fsum(w*(y-MEAN)**2 for w, y, _ in pts)
    num = fsum(w*(y-f)**2 for w, y, f in pts)
    return sqrt(num/den), sqrt(num/T)


def constant_floor(ref):
    """Unavoidable signed error for any nonnegative source with this net volume."""
    t, q = ref
    # Linear interpolation is used throughout, including the clipping crossings.
    def clipped(h):
        times, values = [t[0]], [max(0., q[0]-h)]
        for x, y, a, b in zip(t, t[1:], q, q[1:]):
            if (a-h)*(b-h) < 0:
                times.append(x+(h-a)*(y-x)/(b-a))
                values.append(0.)
            times.append(y)
            values.append(max(0., b-h))
        return times, values

    lo, hi = 0., max(q)
    for _ in range(65):
        mid = (lo+hi)/2
        if trap(*clipped(mid)) > V:
            lo = mid
        else:
            hi = mid
    tc, qc = clipped(hi)
    same(trap(tc, qc), V)
    pts = [(w, interpolate(x, t, q), interpolate(x, tc, qc)) for x, w in nodes(tc)]
    den = fsum(w*(y-MEAN)**2 for w, y, _ in pts)
    d2 = fsum(w*(y-f)**2 for w, y, f in pts)/den
    same(fsum(w*f for w, _, f in pts), V)
    assert min(qc) >= 0
    return hi, sqrt(d2)


def verify(ref):
    times, q = ref
    print("benchmark peak, minimum, min time, volumes", max(q), min(q),
          times[q.index(min(q))], V+R, R, V)
    shift, floor = constant_floor(ref)
    print("projection (mL/s), minimum D (%)", shift, 100*floor)
    # Check the constrained minimum against an independent uniform-grid
    # solution via the sorted active set rather than continuous bisection.
    samples = sorted([interpolate(T*i/32768, times, q) for i in range(32768)],
                     reverse=True)
    running = 0.
    for j, amp in enumerate(samples, 1):
        running += amp
        h = (running-len(samples)*MEAN)/j
        if j == len(samples) or samples[j] <= h:
            break
    projected = [max(y-h, 0.) for y in samples]
    same(fsum(projected)/len(samples), MEAN)
    close_num = fsum((y-f)**2 for y, f in zip(samples, projected))
    close_den = fsum((y-MEAN)**2 for y in samples)
    same(sqrt(close_num/close_den), floor, 1e-6)
    same(h, shift, 1e-5)
    same(constant_floor(reference(r=0))[1], 0.)
    print("name  end_ms  peak_ms   peak_mL/s   D%   RMS_mL/s   accel/symmetric")
    scores = {}
    for name, duration, peak in cases():
        d, e = score(ref, duration, peak)
        scores[name] = d
        assert d >= floor
        print(name, *(round(a, 6) for a in (duration*1000, peak*1000,
              flow(peak, duration, peak), 100*d, e, duration/(2*peak))))
        # Compare the split form with the position derivative.
        for i in range(101):
            u = i/100
            same(flow(u*duration, duration, duration/2),
                 V/duration*30*u*u*(1-u)**2)
    # Independent uniform quadrature over the complete beat.
    for n in (512, 2048, 8192, 32768):
        ts = [T*j/n for j in range(n)]
        ys = [interpolate(x, times, q) for x in ts]
        err = []
        for name, duration, peak in cases():
            num = fsum((y-flow(x, duration, peak))**2 for x, y in zip(ts, ys))
            den = fsum((y-MEAN)**2 for y in ys)
            err.append(abs(sqrt(num/den)-scores[name]))
        print(f"max abs D discrepancy at {n} bins: {max(err):.7g}")
    assert max(err) < 1e-6

    print("sensitivity: PFT, end, reverse mL | symmetric and fixed split D (%)")
    for tp, te, r in [(TP, TE, R), (.068, TE, R), (.090, TE, R),
                      (TP, .2587, R), (TP, .3053, R),
                      (TP, TE, .10), (TP, TE, 1.36), (TP, TE, 0.)]:
        test = reference(tp, te, r)
        vals = [round(100*score(test, duration, peak)[0], 4)
                for _, duration, peak in cases()]
        print(tp, te, r, vals)

def accumulated(ref, pts, duration, peak):
    """Integrate the signed mismatch without time stepping either pulse."""
    times, ys = ref
    c = [0.]
    for a, b, y0, y1 in zip(times, times[1:], ys, ys[1:]):
        c.append(c[-1]+(b-a)*(y0+y1)/2)
    same(c[-1], V)

    def ramp(w):
        return (4/3)*w**3-w**4+w**5/5

    def delivered(t):
        scale = 15*V/(8*duration)
        if t <= peak:
            return scale*peak*ramp(t/peak)
        if t <= duration:
            return V-scale*(duration-peak)*ramp((duration-t)/(duration-peak))
        return V

    result = []
    for t in pts:
        j = min(len(times)-2, bisect_right(times, t)-1)
        local = (t-times[j])*(ys[j]+interpolate(t, times, ys))/2
        result.append(delivered(t)-c[j]-local)
    return result


def storage(ref):
    out = []
    for n in (4096, 65536):
        pts = [i*T/n for i in range(n+1)]
        row = []
        for name, duration, peak in cases():
            v = accumulated(ref, pts, duration, peak)
            same(v[0], 0.)
            same(v[-1], 0.)
            row.append(max(v)-min(v))
        out.append(row)
    diffs = [abs(a-b) for a, b in zip(*out)]
    print("Inventory swings (mL)", [round(v, 5) for v in row])
    print("Max change in mL with refinement:", max(diffs))
    assert max(diffs) < .0005
    # Independent trapezoidal check on a uniform grid.
    refvals = [interpolate(t, *ref) for t in pts]
    for (_, duration, peak), expected in zip(cases(), row):
        val, low, high, last = 0., 0., 0., 0.
        for t, q in zip(pts, refvals):
            now = flow(t, duration, peak)-q
            val += .5*(last+now)*T/n
            last, low, high = now, min(low, val), max(high, val)
        assert abs(val) < .00001 and abs((high-low)-expected) < .00001


def export(ref):
    """Export waveform comparison only. Include all knots for correct integration."""
    runs = list(cases())
    ts = sorted(set([i/1000 for i in range(int(T*1000)+1)]+ref[0]+
                    [d for _, d, _ in runs]+[p for _, _, p in runs]))
    # Merge knots that are identical at file precision.
    ts = [t for i, t in enumerate(ts) if not i or t-ts[i-1] > 1e-11]
    path = HERE/'PEAR_Root_Flow_Comparison.csv'
    with path.open('w', encoding='ascii', newline='') as out:
        write = csv.writer(out, lineterminator='\n').writerow
        write(['time_s', 'root_comparator_mL_s']+[k+'_mL_s' for k, _, _ in runs])
        for t in ts:
            write([f'{t:.12f}', f'{interpolate(t, *ref):.10f}']+
                  [f'{flow(t, d, p):.10f}' for _, d, p in runs])
    with path.open(encoding='ascii') as src:
        data = list(csv.reader(src))[1:]
        cols = list(zip(*[[float(x) for x in row] for row in data]))
    assert all(y > x for x, y in zip(cols[0], cols[0][1:]))
    err = max(abs(trap(cols[0], q)-V) for q in cols[1:])
    assert err < .001
    print(f'Exported {len(data)} data rows. Max integrated error {err:.6g} mL.')
    plot(ref, ts)


def plot(ref, ts):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    ink, teal, ochre, slate = '#153449', '#007575', '#B04A20', '#455F70'
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':9.2,
                        'pdf.fonttype':42, 'text.color':ink,
                        'axes.labelcolor':ink, 'ytick.color':ink, 'xtick.color':ink,
                        'axes.edgecolor':'#A3B8C0', 'axes.spines.top':False,
                        'axes.spines.right':False, 'axes.spines.left':False,
                        'axes.labelsize':9.5, 'axes.titleweight':'bold',
                        'axes.titlecolor':ink, 'axes.titlesize':11,
                        'path.simplify':False})
    fig, (a, b) = plt.subplots(2, 1, figsize=(6.42, 5.6), sharex=True,
                                gridspec_kw={'height_ratios':[1.62, 1.]})
    fig.subplots_adjust(left=.116, right=.966, top=.84, bottom=.102, hspace=.36)
    series = [(ink, '-', 'Root reference'), (ochre, (0, (4, 2)), 'Symmetric'),
              (teal, (0, (7, 1.6, 1.3, 1.6)), 'Split')]
    handles = [Line2D([0], [0], color=c, lw=2, ls=ls, label=label)
               for c, ls, label in series]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.514, .999),
               ncol=3, frameon=False, handlelength=3.0, columnspacing=1.8)
    xt = [1000*t for t in ts]
    a.plot(xt, [interpolate(t, *ref) for t in ts], color=ink, lw=2)
    for axis in (a, b):
        axis.set_xlim(0, 400)
        axis.grid(axis='y', color='#DEE7EA', lw=.64)
        axis.set_axisbelow(True)
        axis.tick_params(length=0, pad=5)
        axis.axhline(0, color='#92AAB2', lw=.9)
        axis.set_xticks(range(0,401,50))
        axis.axvspan(282,309,color='#DDE6EE',alpha=.72,lw=0,zorder=-1)
    a.set_ylim(-90, 520)
    a.set_yticks([0,100,200,300,400,500])
    a.set_ylabel('Flow (mL/s)')
    a.set_title('A    Flow at equal net volume', loc='left', pad=8)
    b.set_title('B    Cumulative volume difference', loc='left', pad=8)
    a.annotate('79 ms', (79, max(ref[1])), xytext=(10, 486), fontsize=9,
               arrowprops=dict(arrowstyle='-', color=ink, lw=.7))
    a.annotate('171 ms', (1000*.2*T, 15*V/(8*.4*T)), xytext=(192,431),
               fontsize=9, color=ochre,
               arrowprops=dict(arrowstyle='-', color=ochre, lw=.7))
    a.text(295.5, 360, 'Reverse\ninterval', ha='center', va='center', fontsize=8.2)
    a.annotate('−49.5', (298.05, -49.45), xytext=(333, -70),
               fontsize=8.5, arrowprops=dict(arrowstyle='-', color=ink, lw=.7))
    b.set_ylabel('Difference (mL)')
    b.set_xlabel('Time from common onset (ms)', labelpad=6)
    b.set_ylim(-26.5, 3)
    b.set_yticks([-25,-20,-15,-10,-5,0])
    for (c, ls, _), p in zip(series[1:], (.2*T, TP)):
        a.plot(xt, [flow(t, .4*T, p) for t in ts], color=c, ls=ls, lw=1.9)
        vals = accumulated(ref, ts, .4*T, p)
        b.plot(xt, vals, color=c, lw=1.9, ls=ls)
        x0, y0 = xt[vals.index(min(vals))], min(vals)
        loc = (214, -24.1) if p != TP else (155, -14.5)
        b.annotate(f'{y0:.2f} mL'.replace('-', '−'), (x0, y0), xytext=loc,
                   fontsize=8.6, color=c, arrowprops=dict(arrowstyle='-', color=c, lw=.8))
    fig.savefig(HERE/'reference-comparison.pdf',
                metadata={'Title':'PEAR | Aortic-root comparison, 40/60', 'CreationDate':None})
    plt.close(fig)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O to enable verification.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    base = reference()
    verify(base)
    storage(base)
    if args.export:
        export(base)
