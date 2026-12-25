# PEAR V2 · Model architecture and equation ownership

**24 December 2026 · Study 30.** The first prediction target is the position and ideal displacement history for a chosen cylinder and paired duty. The longer-term target is the pressure and net flow delivered at the rig measurement planes with predicted actuator demand and structural response. Extrapolation to EVAR deployment requires a separate phantom and device model and validation.

## Data flow

```mermaid
flowchart TD
  H[Handler and sizing] --> C[Motion case]
  C --> M[C++ cycle]
  C --> G[CadQuery solids]
  M --> R[Recorded results]
  G --> V[VTK review]
  M --> V
  M -.-> L[Valve and circuit model]
  G -.-> F[FreeCAD FEM and CalculiX]
  G -.-> D[OpenFOAM fluid domain]
  L -.-> D
  L -.-> F
  F -.-> R
  D -.-> R
  R --> P[Python metrics and plots]
```

Solid links operate in this revision. Dashed links require new boundary conditions, verified adapters and physical inputs. The two reduced numerical tests also write records. Their constants are isolated from the case. CAD is regenerated from the case plus a separate features file. A STEP or STL file alone cannot specify material law, constraints, valve closure or a watertight fluid domain.

## Implementation sequence

| Stage | Function and responsibility | Check before progressing |
| --- | --- | --- |
| 1 · Browser | `PumpBarrel.size`, `PumpActuator.trial/test`, `PumpCase30.candidates` retain the agreed coverage and operating pair. | Keep the sized barrel fixed when a test point changes. Exclude incompatible commands and non-unit delivery ratios at this interface. |
| 2 · Inputs | `run.validate`, `command` check field names, units, route, travel and neutral datum, then convert mm to m. | Reject inconsistent geometry and invalid timing. Treat a trial as a demand, even if nominal speeds look plausible. |
| 3 · Cycle | `read_case`, `sample`, `screw_move`, `disc_move`, `write_cycle` evaluate the exact motion laws at discrete times. | Compare every output channel with the handler across both drives and all routes. |
| 4 · Geometry | `cad.build` makes five solids and checks volumes, clearances, interference and STEP round trip. `view.scene` registers the measured mesh extents against the motion. | Check separate groove lands, plunger OD, rod clearance, plate port spacing and axial gaps. Freeze no stock or seal sizes. |
| 5 · Evidence | `capture`, `reduce_cycle`, `plots.report`, `verify` preserve raw data, compute observables and generate PDFs. | Two grids, conservation, revision and hashes. Treat a missing metric as unavailable. |
| 6 · Next | Add `circuit.rhs`, `valve.events` and `load.resolve` as separate tested modules. | Recover blocked compliance, steady orifice and ideal limits. Reuse the signed motor calculations and keep gearing fixed over each design. |
| 7 · External | Add independent `prepare`, `run`, `extract` functions for each solver after manual fixtures pass. | Validate model groups and units, solver termination, residuals, mesh and time refinement, then compare with withheld rig tests. |

The Python layer should run each solver as a separate process in a versioned folder. Use fixed argument lists and explicit file inputs. The offline browser never launches a solver. Sweep dimensions in Python only after demonstrating reproducible single runs. A compiled C++ kernel is useful for repeated motion, event and pressure calculations. Keep orchestration and plots in Python. Profile a representative batch before adding bindings, threads or a more complex build system.

## Governing equations

The checked-in [262-page pump derivation](../../derivation/pump.pdf) matches the research PDF at `4f55c610` (Git blob `c81375777758b78b2a4d3b201f92b726f685f2d0`). The sections marked for review remain provisional. The pages labelled R1 onward are retained history. The reduced FE and FV benchmarks have independent references. They are not attributed to this derivation.

**Geometry and sizing.** Pages 5–9 and 15–22, G1.17–30 and F2.4, F2.10–24, F2.30–32. Use SI internally. For mean flow $Q$ in L/min and heart rate $H$ in beats/min, the target per beat in cubic metres is $V_b=10^{-3}Q/H$. With bore $D$, rod OD $d$, radial land clearance $g_r$, plunger thickness $t_p$ and end gaps $c_c,c_r$,

$$
D_p=D-2g_r,\quad A_c=\frac{\pi D^2}{4},\quad A_r=A_c-\frac{\pi d^2}{4},\quad
S=\begin{cases}V_b/A_c&\mathrm{I,III}\\2V_b/(A_c+A_r)&\mathrm{II}.\end{cases}
$$

The ideal swept area is based on the bore. The clearance changes solid geometry and seal requirements. The installed design stroke $S_*$ covers all required rows and any deliberate extra coverage. For allowed utilisation $0<\lambda<1$,

$$
L=t_p+\max\{S_*+2\max(c_c,c_r),\ c_c+c_r+S_*/\lambda\},
\qquad z_{B,T}=(L\mp S)/2.
$$

The rear inner plate is at zero. The calculation uses an absolute plunger mid-plane in metres, unlike the Study 29 export measured from commanded BDC in mm. Convert via $z=z_B+10^{-3}z_{29}$. For the same bore, operating travel changes with $Q/H$. A single installed length may cover many settings.

**Motion.** Pages 57, 64–68 and Studies 28–29. One beat lasts $T=60/H$ seconds. Modes I and III advance in $sT$ and return in $(1-s)T$. Mode II makes one move of duration $sT$ then holds for $(1-s)T$ per beat, giving a $2T$ cycle with unequal individual pulse volumes. With normalised advance time $u$, a reversing direct TR12×12 uses $z=z_B+S(10u^3-15u^4+6u^5)$ and output speed $2\pi\dot z/0.012$. The yoke uses $z=z_B+(S/2)(1-\cos\theta)$, increasing angle and raised-cosine speed ramps as in Study 28. Radius is fixed per cycle. The ideal external flow is

$$
Q_{out}=\max(0,A_c\dot z)+\mathbf{1}_{II}\max(0,-A_r\dot z).
$$

Mode I vents the rear. In III its flow is internal, and the missing volume per cycle is $(A_c-A_r)S$. Provide a make-up path before simulating hydraulic performance. The delivery formula assumes perfect directional valves. It cannot determine actual pressure or flow at the phantom.

**Pressure and valves, proposed.** Pages 27, 30–32, 89–92 and 147–178, F2.48, F2.56–66, F2.230 and F2.235. Compliance $C_i$ in m³/Pa includes liquid, gas and structural storage. $Q_I,Q_O,Q_L$ denote inlet, outlet and leakage using the same control planes. Positive displacement is towards the cap.

$$
C_i\dot p_i=\epsilon_i A_i\dot z+Q_{I,i}-Q_{O,i}-Q_{L,i},\qquad \epsilon_c=1,\quad\epsilon_r=-1 .
$$

For a spring valve with moving mass $m_v$, damping $b_v$, stiffness $k_v$, lift $h$, pressure area $A_f$, preload $F_0$ and other forces $F_a$, test

$$
m_v\ddot h+b_v\dot h+k_vh=A_f\Delta p-F_0+F_a,\quad
Q_g=C_d A_g(h)\operatorname{sgn}(\Delta p)\sqrt{2|\Delta p|/\rho}.
$$

Use seat and stop events, signed backflow and the seat swept-volume terms at the nominated planes. Start with measured valve curves and a lumped downstream resistance and compliance. Use Python/SciPy Radau initially for stiff pressure and lift dynamics with event detection and state restarts. Refine tolerances and maximum time steps independently. Check periodicity of all states over a full mechanical cycle. A moving piston with closed ports requires compliance, leakage or another physical volume path. Do not impose motion and an incompatible rigid incompressible sealed volume.

**Loads, existing analytic screen.** Pages 87–92, 180–190, 195–224 and 252. With chamber gauge pressures, signed moving load $F$, slide drag magnitude $F_f$, direction $\sigma$, output travel per radian $k$, ideal reduction $g$, output and rotor inertias $J_o,J_m$ and signed rotational loss $\tau_f$, Study 29 uses

$$
F=p_cA_c-p_rA_r+\sigma F_f+m\ddot z,\quad
\tau_m=(kF+J_o\alpha+\tau_f)/g+J_mg\alpha,
\quad i=\tau_m/K_t,\quad U=K_eg\omega+R_ai+L_a\dot i .
$$

Preserve both winding constants. Replace uniform pressure forces with integrated surface tractions where resolved. Replace lumped losses with the corresponding resolved terms once. Retain pressure, acceleration, thrust and torque at common times. For a carriage submodel recover all six cut resultants with actual offsets. For end plates include pressure thrust, seal contact, material, pretension and joint geometry separately. There is no conversion from shaft torque to bolt tightening torque.

## Design comparison and release checks

1. **FEA** — Evaluate FreeCAD FEM with Gmsh for preparation and field review. Keep standalone CalculiX for repeatable CLI jobs. Check the [unit patch](ccx/patch.md), free cylindrical wall and ideal disc before introducing plate holes, grooves or contact. Use $\nabla\cdot\boldsymbol\sigma+\mathbf b=\rho_s\ddot{\mathbf u}$ with a verified material law. Refine local fillets, support and interfaces independently. Compare bore expansion, plate opening along the seal path, guide deflection, bolt load changes and reaction balance. Demonstrating leak resistance requires a seal model and test data.
2. **CFD** — OpenFOAM Foundation 14. Verify a rigid pipe first, then pulsatile amplitude and phase, then a fixed valve opening and an individual port. For a Newtonian incompressible fluid solve $\nabla\cdot\mathbf u=0$ and $\rho[\partial_t\mathbf u+(\mathbf u\cdot\nabla)\mathbf u]=-\nabla p+\mu\nabla^2\mathbf u$. Use moving-volume fluxes relative to mesh velocity for the later plunger case. Check mesh quality throughout travel. Treat the open CAD clearances explicitly or close them with documented seal surfaces. Measure fluid density and viscosity at test temperature. Check flow regime. Do not carry a laminar fixture assumption into valves by default.
3. **Signals** — Preserve raw surface fluxes, pressure, traction, node/path displacement and integration-point stress. Integrate $Q=\int_A\mathbf u\cdot\mathbf n\,dA$ at fixed ports with documented normals. Resolve actual sensor planes and gauge datum. Check field dimensions before multiplying kinematic pressure by density. Keep pressure loss, local minimum absolute pressure and actuator power distinct. Compute mean, beat integral, peaks, reverse volume, phase, repeatability and work per cycle in Python. Keep labels for input, prescribed, predicted, measured and unavailable. Never infer a value from plot pixels.
4. **Optimisation** — Filter infeasible cases first. Compare matched duties at fixed geometry and ratio, time and mesh accuracy, material and boundary data. Sweep bore and valve layout, then thickness, groove lands and port radii. Track delivery error and timing, pressure loss and reverse flow, opening, deflection, mass and energy against uncertainty. Keep unresolved constraints open. No weighting or procurement scoring in this study. Use one-way load transfer first. Revisit two-way coupling when predicted deformation changes fluid results beyond numerical and measurement uncertainty.
5. **Independent tests** — Calibrate valve loss and drag with separate trials. Reserve different pressure/flow histories for prediction checks. Compare synchronised position, current, cap/rod pressure, valve differential, temperature, flow and deflection at known locations and bandwidths. Record mesh and step refinement, noise and calibration uncertainty. Rig agreement does not establish clinical predictive validity.

**Decision record · 25 December 2026.** Use local Codex in VS Code for toolchains, job logs, display and rig files, with the shared checkout for development and repeatable verification. Keep MAPDL as historical preparation. [FreeCAD FEM](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/FEM_Install.md) is the first Linux candidate because it can write a deck and read results while CalculiX runs independently. If deck or field checks fail, assess [CalculiX GraphiX](https://www.calculix.de/) with the same solver build. Revisit the solver choice only for a demonstrated gap such as a missing contact law or impractical moving mesh. See the [run instructions](README.md#external-tools).

**Sources for planned CFD checks.** [Foundation v14 solvers](https://doc.cfd.direct/openfoam/user-guide-v14/solvers-modules), [surface integrals](https://cpp.openfoam.org/v14/classFoam_1_1functionObjects_1_1fieldValues_1_1surfaceFieldValue.html), [forces](https://cpp.openfoam.org/v14/classFoam_1_1functionObjects_1_1forces.html), [moving wall](https://cpp.openfoam.org/v14/classFoam_1_1movingWallVelocityFvPatchVectorField.html), [Womersley harmonic reference](https://doi.org/10.1113/jphysiol.1955.sp005276) and the [FDA nozzle PIV dataset](https://www.fda.gov/medical-devices/regulatory-science-tools-catalog/benchmark-dataset-validating-computational-fluid-dynamic-cfd-simulation-blood-flow-through). The last provides a separate flow-field benchmark, with no claim of pump-specific validation.
