# Steady circular pipe verification

This one-dimensional radial calculation checks spatial discretisation, pressure units, volume flux and the axial force balance. The synthetic fluid is Newtonian and incompressible, and flow is laminar, axisymmetric and fully developed in a rigid straight tube. The prescribed pressure drop is 10 Pa over 0.2 m, with radius 0.005 m, dynamic viscosity 0.004 Pa s and density 1050 kg/m³. Density enters only the Reynolds number. These are test inputs independent of the pump specifications.

Build with any C++20 compiler and standard library. From the source directory run

```bash
mkdir -p build
g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror pipe.cpp -o build/pipe
./build/pipe
```

For axial speed $u$ in m/s, radius coordinate $r$ in m and $G=\Delta p/L$ in Pa/m, integrate $-(r u')'=rG/\mu$ over equal radial widths $h=R/N$. Zero area enforces axial symmetry at the centre. The outer face imposes zero axial speed half a cell width from the last centre. Thomas elimination solves the tridiagonal system. Sum each cell velocity times its exact annular area to obtain flow.

The independent reference is $u(r)=G(R^2-r^2)/(4\mu)$ and $Q=\pi R^4G/(8\mu)=3.06796158\times10^{-6}$ m³/s. The mean speed is 0.0390625 m/s and $\mathrm{Re}=2R\rho\bar u/\mu=102.54$. The first cell centre is at $r=h/2$. Its computed speed happens to equal the continuum centreline value for this stencil. Comparing it with the exact speed at its own radius exposes the discretisation error.

The CSV reports absolute relative errors in flow and first-cell speed, and the absolute difference between pressure thrust and wall drag divided by pressure thrust. The wall shear magnitude is $2\mu u_{N-1}/h$. All three error columns are dimensionless. The programme rejects non-finite outputs, nonphysical profiles and balance residuals above $10^{-11}$. For this quadratic solution the wall stencil adds a uniform velocity offset $Gh^2/(16\mu)$. Annular quadrature adds a second flow error of equal size. The expected relative errors are $1/N^2$ in flow and $1/(4N^2-1)$ in first-cell speed. Regression limits allow $1.01/N^2$ and $0.26/N^2$, respectively, and a ratio of at most 0.26 after halving cell width.

With 4 to 64 cells, flow error fell from 6.25% to 0.0244%, a factor of four per refinement. The force residual stayed below $2\times10^{-16}$ on the test compiler even on the coarsest mesh. Conservation alone cannot establish accuracy. This example excludes entrances, valves, moving boundaries and pulsatility. It provides no physical pump prediction or 3D solver validation.

The steady reference follows by integrating the radial equation twice. See also [NC State, Hagen–Poiseuille flows](https://rsmith.math.ncsu.edu/MA574_S19/LECTURES/Fluids.pdf#page=31). For the subsequent harmonic amplitude and phase test see [J. R. Womersley, Journal of Physiology 127 (1955), 553–563](https://doi.org/10.1113/jphysiol.1955.sp005276).
