# Numerical verification of lead screw inertia

16 December 2026 · [Section 2.18](screw.tex) · [Calculation note, pp. 71–73](pump.pdf)

This check tests the axial integration against two solids with the same simplified thread. It does not measure the physical screw or select V2 dimensions. All coordinates below are in millimetres. The comparison uses unit density so that material properties cancel.

## Traceable inputs

- [Ooznest TR12×12–2P](https://ooznest.co.uk/product/tr12x12-2p-lead-screw-cut-to-size/), product code `LS-TR12-12-2P-CTS`. The catalogue specifies a trapezoidal thread with six starts. Use the short supplier STEP sample only to inspect the repeating profile.
- PEAR, `PEAR_Leadscrew_RevC.zip`, drawing p. 1, `Verification/Stations.csv` and the finished screw STEP below. The threaded region runs from 39.3 to 204.3. The original 300 mm blank includes material removed during machining.
- PEAR, `PEAR_Coupling_and_Mount_F.pdf`, p. 3. Use its trial with 9 mm insertion on each side of the coupling. The Rev F geometry here is reconstructed from Rev C.

SHA-256 digests of the unmodified STEP members identify the exact solids used. The source archives stay outside this repository.

| STEP member | SHA-256 |
| --- | --- |
| `Lead-Screw-Tr12x12-2P-(6-Start).step` | `28af3748136f0da06c6112176738d5b34d30b3b678afcbcd90c4130c908c01f0` |
| `CAD/PEAR_TR12x12_221p3_RevC.step` | `38c1b4f25c575155a597d644759a1e428e16f9eb7ccafd16dc034db8f6bb4135` |

## Geometry and integration

Use Python 3.12, CadQuery 2.7.0 and cadquery-ocp 7.8.1.1.post1. These tools are separate from the pump notebook environment.

1. Import the supplier and Rev C files with `cadquery.importers.importStep`. Inspect the coaxial cylindrical faces of the thread. Their radii are 5 and 6. Both screws turn about the global Z axis.
2. Load each shape into `IntCurvesFace_ShapeIntersector` with a tolerance of $10^{-7}\,\mathrm{mm}$. Intersect lines parallel to positive Z from 70 to 76.2 at radii 5.1, 5.3, 5.5, 5.7 and 5.9 on the positive X side. Adjacent crossings are about 1 mm apart at all five radii. At radius 5.5, rotating the line by 15 degrees shifts the sequence by half a millimetre. A 60 degree rotation recovers the sequence. This supports a rectangular approximation for the archived solids. The production flank widths remain unknown.
3. Keep Rev C intact. To form the Rev F trial, intersect a copy with a 32 by 32 by 198.3 box starting at $(-16,-16,20)$. Fuse a cylinder of radius 3 from Z stations 6 to 20. The thread stays in place. Check that each case contains one valid solid.
4. Set `axis = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))`. For each tolerance, create a fresh `GProp_GProps` instance named `props` and call `BRepGProp.VolumeProperties_s(shape.wrapped, props, eps, True, False)`. Read `props.Mass()` for volume and `props.MomentOfInertia(axis)` for the integral of squared radius over volume. Use the fixed shaft axis for every case.

## Convergence and analytical comparison

Here $\varepsilon$ is the requested numerical integration tolerance. $V$ and $W$ denote the finished volume and the geometric moment defined in (F2.178). Extra digits serve to compare integration settings.

| Geometry | Method or $\varepsilon$ | $V$ (mm³) | $W$ (mm⁵) |
| --- | ---: | ---: | ---: |
| Rev C | $10^{-5}$ | 18332.145573 | 267735.036203 |
| Rev C | $10^{-8}$ | 18332.143956 | 267734.974580 |
| Rev C | $10^{-10}$ | 18332.143894 | 267734.975697 |
| Rev C | Analytical | 18332.135611 | 267734.851159 |
| Rev F trial | $10^{-5}$ | 17879.756231 | 264115.921466 |
| Rev F trial | $10^{-8}$ | 17879.754614 | 264115.859846 |
| Rev F trial | $10^{-10}$ | 17879.754551 | 264115.860960 |
| Rev F trial | Analytical | 17879.746269 | 264115.736423 |

The last refinement changes $W$ by less than $0.0012\,\mathrm{mm^5}$ in either case. Compute the analytical rows from (F2.181) with equal root and crest widths of 1 mm, diameters of 10 and 12 mm, 165 mm of thread and a 14 mm long tip of diameter 6 mm. The two 8 mm diameter journals total 42.3 mm for Rev C and 33.3 mm for the Rev F trial.

The relative difference in each case is $\epsilon_W=\left|W_{\mathrm{analytical}}/W_{\mathrm{CAD}}-1\right|$ using the tightest tolerance. Both differences are below $0.00005\%$. This numerical agreement applies only to the two solids above.

## Design implications

The thread accounts for 92.98% of the Rev C geometric moment. Replacing only the thread by a solid 12 mm diameter section gives $W=354\,690.21\,\mathrm{mm^5}$, a 32.48% increase at fixed density. The Rev F trial reduces the screw inertia by 1.35% relative to Rev C. These percentages apply to the screw alone.

For V2 obtain the finished axial dimensions and an axial thread profile. Use the straight flank expression in (F2.182) where appropriate, or integrate a measured profile using (F2.179). Include reliefs and other departures from the idealised section. Record the measurement uncertainties. Use the mass of that same finished shaft or a traceable material density in (F2.178). Convert the geometry to SI before combining with the motor and coupling inertias.

## Additional Rev F archive check

The [coupling check](coupling-check.md) also located the original `CAD/PEAR_TR12x12_212p3_TRIAL.step` in `PEAR_Drive_F.zip`, SHA-256 `e728c8fe2efacc8be7835bb8ae9582cb67c54357e4359f357ebd0c723f795e4f`. This part is in assembly coordinates. Its shaft axis runs parallel to Y through $(0,0,35)\,\mathrm{mm}$. Use that line for the moment calculation. With the same integration settings at $10^{-10}$, the archived solid gives $V=17\,879.742180\,\mathrm{mm^3}$ and $W=264\,115.645136\,\mathrm{mm^5}$. The analytical result above differs from this archived moment by $0.000035\%$. Page 73 retains the original comparison against the separately reconstructed trial. Both checks concern simplified CAD geometry.
