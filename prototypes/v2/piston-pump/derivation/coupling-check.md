# Axial inertia of the RS PRO 132-159 coupling

16 December 2026 · [Section 2.19](coupling.tex) · [Calculation note, pp. 74–76](pump.pdf)

The Rev F model gives a way to convert two measured masses into an approximate inertia. No component was weighed. The physical inertia is still open.

## Inputs and scope

- [RS PRO data sheet 0132159, pp. 1–3](https://docs.rs-online.com/8ab6/A700000011930141.pdf) identifies a 7075 aluminium BCA body, 25.4 mm outside diameter, 31.8 mm length and two 6 mm bores. The size-specific note gives two M4 set screws per hub, separated by 120 degrees. The [RS listing](https://uk.rs-online.com/web/p/flexible-couplings/0132159) also mentions clamping and one screw at each end. Use the BCA size table and check the part on receipt.
- PEAR, `PEAR_Coupling_and_Mount_F.pdf`, 13 December 2026, p. 1 and `PEAR_Drive_F.zip`, `Verify/coupler.json`. The slots, relief, edge breaks, screw geometry and hole positions are reconstructed. The earlier Ruland six-beam part has different bores and dimensions. Exclude it from the mass calculation.
- The standalone `PEAR_RS_132159_F.step` matches the file in the archive's `CAD` folder byte for byte. SHA-256 is `c7dd760121583875589de91ccda57b149db6f4ce6a11bdf0363bb1ef809617f1`. The assembly contains one body and four screw solids. Its Z axis passes through the bores. Neither drive shaft belongs to this STEP model.
- [Kaiser Aluminum 7075, p. 2](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1017/Kaiser_Aluminum_7075_Sheet_Coil_and_Plate.pdf) gives a nominal density of $2\,800\,\mathrm{kg/m^3}$ at $20\,^\circ\mathrm C$. [GLEICH ALPLAN 7075](https://gleich.de/wp-content/uploads/2023/11/Data-Sheet-ALPLAN%C2%AE-7075-1.pdf) gives $2\,810\,\mathrm{kg/m^3}$. These are reference values for alloy products. Neither certifies the density of an RS component. The screw material is unspecified in the RS sheet.

## Reproduce the geometry check

The following independent CAD check uses Python 3.12, CadQuery 2.7.0 and cadquery-ocp 7.8.1.1.post1. Run it beside the standalone STEP file. These packages are separate from the review notebook. All lengths in the code are in millimetres. The integration uses unit density, yielding volume in mm³ and the geometric moment about the shaft in mm⁵.

```python
from hashlib import sha256
from itertools import combinations
from math import isclose, pi
from pathlib import Path
import cadquery as cq
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt

path = Path("PEAR_RS_132159_F.step")
assert sha256(path.read_bytes()).hexdigest() == (
    "c7dd760121583875589de91ccda57b149db6f4ce6a11bdf0363bb1ef809617f1"
)
shape = cq.importers.importStep(str(path)).val()
parts = shape.Solids()
assert len(parts) == 5 and all(s.isValid() for s in parts)
for a, b in combinations(parts, 2):
    assert sum(x.Volume() for x in a.intersect(b).Solids()) < 1e-8
axis = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))

def integrate(solid, eps):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props, eps, True, False)
    volume = props.Mass()
    moment = props.MomentOfInertia(axis)
    x, y, _ = props.CentreOfMass().Coord()
    shifted = props.MatrixOfInertia().Value(3, 3) + volume * (x*x + y*y)
    assert isclose(moment, shifted, rel_tol=1e-10)
    return volume, moment, moment / volume

for eps in (1e-5, 1e-8, 1e-10):
    results = sorted((integrate(p, eps) for p in parts), reverse=True)
    total = integrate(shape, eps)
    for j in (0, 1):
        assert isclose(sum(row[j] for row in results), total[j], rel_tol=1e-9)
    assert all(isclose(row[2], results[1][2], rel_tol=1e-9) for row in results[1:])
    print(eps, results[0], results[1], total[:2])

outer, inner, length = 12.7, 3.0, 31.8
annulus = cq.Solid.makeCylinder(outer, length).cut(cq.Solid.makeCylinder(inner, length))
v0, w0, _ = integrate(annulus, 1e-10)
assert isclose(v0, pi * length * (outer**2 - inner**2), rel_tol=1e-10)
assert isclose(w0, pi * length * (outer**4 - inner**4) / 2, rel_tol=1e-10)
```

## Numerical checks

$W_h$ is the body moment and $W_1$ is the moment of a single set screw about the shaft. The total column is a unit-density check on the geometry. Real parts have individual densities.

| Requested tolerance | $W_h$ (mm⁵) | $W_1$ (mm⁵) | Five solids (mm⁵) |
| ---: | ---: | ---: | ---: |
| $10^{-5}$ | 1137654.910727 | 5869.127759 | 1161131.421763 |
| $10^{-8}$ | 1137654.911055 | 5869.128032 | 1161131.423182 |
| $10^{-10}$ | 1137654.911056 | 5869.128026 | 1161131.423162 |

The final refinement changes the summed moment by less than $0.00002\,\mathrm{mm^5}$. The annulus gives $W_0=1\,295\,410.846749\,\mathrm{mm^5}$. The parallel axis check uses the same integrator. The analytical annulus provides a separate check of the axis, dimensions and integration.

## Using the coefficients

For a homogeneous solid, divide its geometric moment by its volume to obtain the squared radius of gyration. The Rev F body volume is $13\,159.715792\,\mathrm{mm^3}$ and each screw volume is $98.546096\,\mathrm{mm^3}$. With $m_h$ the mass of the bare body and $m_f$ the **combined** mass of the four screws, both in kilograms, the conditional result is

$$
J_c^{\mathrm F} \simeq
(86.44981\,m_h + 59.55718\,m_f)\,10^{-6}\,\mathrm{m^2}.
$$

The coefficients assume the installed mass distribution follows the fit study. Measure seating depth as well as mass. If all screw centres shift radially by $\delta$ at fixed shape, the change in their squared radius of gyration is $2e\delta+\delta^2$, with $e$ their original centre-of-mass radius. The model gives $e=7.2574\,\mathrm{mm}$. Recompute each screw separately if seating differs.

At the first reference density the body contributes $3.18543\times10^{-6}\,\mathrm{kg\,m^2}$. Divide by the rotor inertia from (F2.174) to obtain 14.9%. Divide instead by the squared travel per radian from (F2.169) to obtain 0.873 kg of equivalent translating mass. This comparison holds the lead, motion and available net braking torque fixed. Retain any other rotating contributions from (F2.171).

## Physical check still required

Use the measured masses, radial limits and their uncertainties in (F2.193). Compare the resulting interval with the braking allowance on each sweep. If the interval spans the feasibility boundary, use an axial inertia measurement. [Klaus (2017), §3.1, equations 19–20](https://doi.org/10.1515/msr-2017-0002) gives the torsion pendulum relation. Equation (F2.194) follows by eliminating a common spring constant between three configurations. The paper uses multiple added bodies and regression at a larger inertia scale.

Record repeat periods after remounting, check damping and amplitude dependence, verify centring, and use a separate check standard of comparable inertia. The spread in inferred inertia must be small enough to resolve the available margin. A rigid fixture locks both hubs for this measurement. Relative hub rotation, shaft slip and stop overtravel require separate measurements under load.
