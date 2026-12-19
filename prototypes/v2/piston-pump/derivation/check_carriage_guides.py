"""PEAR 2.54 numerical checks, Python 3 standard library.

Use python3 check_carriage_guides.py beside carriage-guides.tex.
No duty, material properties, friction coefficient or fit is selected here.
Synthetic tests use internally consistent units. The figure benchmark uses N, mm.
"""
from itertools import product
from math import fsum, hypot, isclose, pi, sqrt
from pathlib import Path
from random import Random

SIGNS = list(product((-1, 1), repeat=2))
TEX = Path(__file__).with_name("carriage-guides.tex").read_text(encoding="utf8")


def close(a, b, tol=1e-9):
    assert isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b, tol)


def dot(a, b):
    return fsum(i*j for i, j in zip(a, b))


def eliminate(rows, rhs=None):
    """Small dense Gauss-Jordan solve or numerical rank for test matrices."""
    n = len(rows[0])
    a = [list(r) + ([] if rhs is None else [rhs[i]]) for i,r in enumerate(rows)]
    k = 0
    for j in range(n):
        if k == len(a):
            break
        p = max(range(k, len(a)), key=lambda i: abs(a[i][j]))
        if abs(a[p][j]) < 1e-11:
            continue
        a[p], a[k] = a[k], a[p]
        a[k] = [v/a[k][j] for v in a[k]]
        for i in range(len(a)):
            if i != k:
                a[i] = [v-a[i][j]*u for u,v in zip(a[k],a[i])]
        k += 1
    if rhs is None:
        return k
    assert k == n == len(a)
    return [row[-1] for row in a]


def station(x, y):
    return [(1,0,0,0,-y), (0,1,y,-x,0)]


def balance(rows, w, errors, stiffness):
    """Zero-gap equilibrium by energy minimisation, independent of F2.659."""
    cols = list(zip(*rows))
    mat = [[fsum(k*u*v for k,u,v in zip(stiffness,a,b)) for b in cols] for a in cols]
    rhs = [val-fsum(k*u*e for k,u,e in zip(stiffness,a,errors))
           for val,a in zip(w,cols)]
    q = eliminate(mat, rhs)
    forces = [-k*(dot(row,q)+e) for k,row,e in zip(stiffness,rows,errors)]
    for col,val in zip(cols,w):
        close(dot(col,forces),-val)
    return q,forces


def ranks_and_preload():
    left, right = station(-1,-1),station(-1,1)
    other, last, centre = station(1,-1),station(1,1),station(1,0)
    primary = left+right
    full = primary+other+last
    tri = primary+centre[1:]
    cases = [primary,left+other,left+last,primary+centre,full,
             primary+other[1:]+last[1:],tri]
    ranks = list(map(eliminate,cases))
    assert ranks == [4,3,4,5,5,5,5]
    w = [0,0,4,0,0]
    _,f = balance(tri,w,[0]*5,[1]*5)
    _,g = balance(full,w,[0]*8,[1]*8)
    close(f[-1],0)
    close(max(map(abs,f)),2*max(map(abs,g)))
    err = [v for i,j in SIGNS for v in (0,.4*i*j)]
    q,r = balance(full,[0]*5,err,[5]*8)
    close(max(map(abs,q)),0)
    close(sum(map(abs,r)),8)
    compatible = [dot(row,(.3,.4,.1,-.1,.1)) for row in full]
    _,r = balance(full,[0]*5,compatible,list(range(1,9)))
    close(max(map(abs,r)),0)
    print("Ranks",ranks,"; primary pair load ratio 2, diagonal and rigid error checks passed")


def family(w,B,s,extra=(0,0,0)):
    wx,wz,mx,my,mz = w
    a,b,c = extra
    return [(-wx/4+j*mz/(2*s)+i*a+i*j*b,
             -wz/4-j*mx/(2*s)+i*my/(2*B)+i*j*c) for i,j in SIGNS]


def limit(w,B,ra):
    wx,wz,mx,my,mz = w
    b = (mz/2,-mx/2)
    bounds = []
    for sign in (-1,1):
        a = (-wx/4,-wz/4+sign*my/(2*B))
        h = ra*ra-dot(a,a)
        j = abs(dot(a,b))
        if h < 0 or (h == 0 and dot(b,b)>0):
            return float("inf")
        bounds.append((j+sqrt(j*j+h*dot(b,b)))/h if dot(b,b) else 0.)
    return max(bounds)


def reactions(n=6000):
    rng = Random(254)
    pick = rng.uniform
    assert limit([4,0,0,0,0],1,1)==0.
    assert limit([4,0,1,0,0],1,1)==float("inf")
    close(limit([0,0,10,0,0],1,5),1.)
    for _ in range(n):
        B,s = pick(.4,3),pick(.4,3)
        wx,wz,mx,my,mz = [pick(-3,3) for j in range(5)]
        drag = [pick(-1,1) for j in range(4)]
        xy = [(i*B/2,j*s/2) for i,j in SIGNS]
        w = (wx,wz,mx,my,mz-sum(x*d for (x,y),d in zip(xy,drag)))
        f = family(w,B,s,[pick(-1,1) for j in range(3)])
        residual = [wx,wz,mx,my,mz]
        for (x,y),(X,Z),D in zip(xy,f,drag):
            residual = [a+b for a,b in zip(residual,(X,Z,y*Z,-x*Z,-x*D-y*X))]
        close(max(map(abs,residual)),0)
        assert max(hypot(*p) for p in f)+1e-12 >= abs(mx)/(2*s)
        rows = [row for x,y in xy for row in station(x,y)]
        _,springs = balance(rows,w,[0]*8,[pick(.5,2)]*8)
        for i,(X,Z) in enumerate(family(w,B,s)):
            close(X,springs[2*i])
            close(Z,springs[2*i+1])
        ra = max(hypot(-wx/4,-wz/4+i*my/(2*B)) for i in (-1,1))+pick(.1,2.)
        s0 = limit(w,B,ra)
        def peak(span):
            return max(hypot(*v) for v in family(w,B,span))
        close(peak(s0),ra)
        assert peak(.999*s0) > ra > peak(1.001*s0)
        mu,ht,arm,load = pick(.01,.4),pick(0,4),pick(0,.4)*s,pick(.1,4.)
        gain = 2*mu*arm/s
        thrust = (load+2*mu*ht*load/s)/(1-gain)
        radial = (ht*load+arm*thrust)/(2*s)
        close(thrust,load+4*mu*radial)
    print(n,"signed equilibria, independent stiffness solves, inverse spans and friction checks")


def geometry():
    # t, insertion, outboard extension, active length, gap, s, force, pressure
    for t,l,o,width,gap,s,F,p in (
        (24,6,0,6,12,18,180.6,3.76), (24,8,0,8,8,16,203.1,3.17),
        (24,6,2,8,12,20,162.5,2.54), (24,8,2,10,8,18,180.6,2.26),
        (30,14,0,14,2,16,203.1,1.81)):
        close(t-2*l,gap)
        close(t+2*o-width,s)
        R = 6500/(2*s)
        assert round(R,1) == F and round(R/(8*width),2)==p
        assert f"&{t}&{l}&{gap}&{width}&{s}&{F:.1f}&{p:.2f}" in TEX
        # F2.664 uniform signed projected pressure on the two bands
        integral = 2*fsum((s/2-width/2+(i+.5)*width/128)*width/128 for i in range(128))
        close(integral,s*width)
        close(R/(8*width)*8*integral,3250.)
    close(18/16,1.125)
    close(18*6/(16*8),.84375)
    print("All five drawing cases and projected moment equalities verified")


def beam_fem(L,s,u,EI,Q):
    """Three cubic Hermite elements with nodes at the loads and supports.

    Positive displacement is down. The only restrained DOFs are end
    displacements. Return internal deflections, vertical support reactions
    and end moments of all three elements. No closed form is used here.
    """
    spans = [(L-s)/2+u,s,(L-s)/2-u]
    assert min(spans)>0.
    K = [[0.]*8 for _ in range(8)]
    components = []
    for j,h in enumerate(spans):
        k0 = ((12,6*h,-12,6*h),(6*h,4*h*h,-6*h,2*h*h),
              (-12,-6*h,12,-6*h),(6*h,2*h*h,-6*h,4*h*h))
        k = [[v*EI/h**3 for v in row] for row in k0]
        for i in range(4):
            for m in range(4):
                K[2*j+i][2*j+m] += k[i][m]
        components.append(k)
    free = (1,2,3,4,5,7)
    f = [0,0,Q/s,0,-Q/s,0,0,0]
    x = eliminate([[K[i][j] for j in free] for i in free],[f[i] for i in free])
    d = [0.]*8
    for j,v in zip(free,x):
        d[j]=v
    supports = [dot(K[i],d) for i in (0,6)]
    moments = [dot(k[i],d[2*j:2*j+4]) for j,k in enumerate(components) for i in (1,3)]
    return d[2],d[4],supports,moments


def formulas(L,s,u,EI,Q):
    a = (L-s)/2+u
    b = a+s
    A = (Q*L**2-(Q/s)*((L-a)**3-(L-b)**3))/L
    def w(x):
        return (A*x-Q*x**3/L+Q/s*(max(x-a,0)**3-max(x-b,0)**3))/(6*EI)
    theta = Q*((L-s)**2+12*u*u)/(12*EI*L)
    mean = Q*u*(L*L-s*s-4*u*u)/(6*EI*L)
    close(w(0),0.)
    close(w(L),0.)
    close((w(a)-w(b))/s,theta)
    close((w(a)+w(b))/2,mean)
    return theta,mean


def beam_check(n=2000):
    rng = Random(2542)
    pick = rng.uniform
    worst = 0.
    for _ in range(n):
        L,EI,Q = pick(.5,2.),pick(.5,2.),pick(-2,2)
        s = L*pick(.07,.4)
        u = (L-s)*pick(-.43,.43)
        theta,mean = formulas(L,s,u,EI,Q)
        wa,wb,supports,moments = beam_fem(L,s,u,EI,Q)
        expected = abs(Q)*((L-s)/2+abs(u))/L
        close(max(map(abs,moments)),expected)
        close(supports[0],-Q/L)
        close(supports[1],Q/L)
        close(mean,(wa+wb)/2)
        close(theta,(wa-wb)/s)
        worst = max(worst,abs((wa-wb)/s/theta-1))
        # F2.676-677 and F2.679 with independently displaced stations.
        k = pick(.5,20)
        angle = (wa+Q/(s*k)-wb+Q/(s*k))/s
        close(angle,theta+2*Q/(k*s*s))
        allowance = abs(theta)+pick(.02,1.)
        req = 2*abs(Q)/(s*s*(allowance-abs(theta)))
        assert (abs(angle)<=allowance) == (k>=req)
        h = pick(.1,1.)
        bn,tn,bq,tq,bu,tu = [pick(-1,1) for j in range(6)]
        close((tn-h*tq-tu)-(bn-h*bq-bu),tn-bn-h*(tq-bq)-(tu-bu))
    assert worst < 2e-9
    print(f"{n} three-element beam checks: max relative pitch error {worst:.3g}")


def figure_check():
    L,d,E,s,Q = 150.,8.,2e5,18.,3250.
    EI = pi*d**4/64*E
    U = sqrt((L*L-s*s)/12)
    for formula in (".782346+1.629888", "2.555664", "1.394459"):
        assert formula in TEX
    for i in range(81):
        x = (i-40)/40
        u = 55*x
        theta,mean = formulas(L,s,u,EI,Q)
        wa,wb,_,_ = beam_fem(L,s,u,EI,Q)
        close((wa-wb)/s,theta)
        close((wa+wb)/2,mean)
        close(1000*theta,.782346+1.629888*x*x,1.e-6)
        close(1.4*mean/.06,2.555664*x-1.394459*x**3,1.e-6)
    for u in (0.,U,55.):
        theta,mean = formulas(L,s,u,EI,Q)
        print(f"offset {u:.5f} mm, pitch {theta*1000:.6f} mrad, "
              f"mean {mean:.7f} mm, h*theta {65*theta:.7f} mm")
    assert formulas(L,s,U,EI,Q)[1] > formulas(L,s,55,EI,Q)[1]
    for sign in (-1,1):
        theta,mean = formulas(L,s,sign*U,EI,Q)
        for delta in (-1.,1.):
            assert abs(mean)>abs(formulas(L,s,sign*U+delta,EI,Q)[1])
    close(formulas(L,s,55,EI,Q)[0]/formulas(L,s,0,EI,Q)[0],1+3*(110/(L-s))**2)
    print("Figure 75: 81 plotted positions and interior extrema verified.")


if __name__ == "__main__":
    geometry()
    ranks_and_preload()
    reactions()
    beam_check()
    figure_check()

