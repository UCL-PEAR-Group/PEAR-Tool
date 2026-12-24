# Verification of an open elastic cylinder

This independent C++20 example tests a radial finite element formulation against Lamé’s solution. Synthetic inputs are inner radius $a=0.040$ m, outer radius $b=0.045$ m, Young’s modulus $E=3.0$ GPa, Poisson ratio $\nu=0.35$ and bore gauge pressure $p=16$ kPa. The outer gauge pressure is zero. Assume a homogeneous isotropic solid, uniform loading, small strains, open ends and zero axial stress. Positive displacement is outwards and tensile stress is positive. These values carry no material or operating approval for the pump.

## Formulation

For radial displacement $u(r)$, use strains $u'$ and $u/r$. In plane stress, $C=E/(1-\nu^2)$, $\sigma_r=C(u'+\nu u/r)$ and $\sigma_\theta=C(u/r+\nu u')$. Multiply radial equilibrium $(r\sigma_r)'=\sigma_\theta$ by a test function $v$ and integrate by parts. With $\sigma_r(a)=-p$ and $\sigma_r(b)=0$, the weak form per radian and unit axial length is

$$
\int_a^b \left(r\sigma_r v' + \sigma_\theta v\right)\,dr = pa\,v(a).
$$

Use two-node linear elements, two-point Gaussian quadrature and direct elimination of the symmetric tridiagonal system. A uniform radial shift creates hoop strain, so no artificial radial support is required. The closed form serves only as an independent check. For $A=pa^2/(b^2-a^2)$,

$$
\sigma_r=A(1-b^2/r^2),\qquad \sigma_\theta=A(1+b^2/r^2),\qquad
u=\frac{r}{E}(\sigma_\theta-\nu\sigma_r).
$$

## Reading the CSV

Compile with a C++20 compiler, for example `make build/elastic`. Run `./build/elastic` without arguments. Each row reports the bore motion and the hoop stress at the first element midpoint $r=a+(b-a)/(2n)$ for $n$ cells, with reference values at the same positions. The stress sampling radius changes between meshes. Compare each relative error with its own exact value. The dimensionless residual is $|\int_a^b\sigma_\theta\,dr/(pa)-1|$, evaluated by the same quadrature as assembly. It checks global discrete equilibrium. The two closed-form comparisons check accuracy separately.

The process fails for a non-positive or invalid pivot, non-finite result, lack of decreasing error, finest-mesh relative error above $10^{-5}$ for either observable, or a force residual above $10^{-8}$ on any mesh. These tolerances apply only to this numerical fixture. Reject output on a non-zero exit. No axial end thrust, clamping, grooves, ports, moving seals, local contact, dynamics or creep are represented. This verifies a reduced formulation only. Separate checks are required for each external solver and for the assembled pump.

[University of Washington, Thick Walled Cylinders](https://courses.washington.edu/me354a/Thick%20Walled%20Cylinders.pdf) gives the open-ended stress reference. Displacement here follows directly from the circumferential strain. [MOOSE, axisymmetric small-strain test](https://mooseframework.inl.gov/source/kernels/lagrangian/TotalLagrangianStressDivergenceAxisymmetricCylindrical.html) illustrates a related comparison with Lamé’s solution using its own loads and boundary conditions.
