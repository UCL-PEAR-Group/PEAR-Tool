# V2 piston pump · visual prototype handler

**Study 30 · 24 December 2026** · [Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2) · [Viewer](PEAR_GUI_Review.html) · [Jupyter](PEAR_GUI_Review.ipynb) · [Specifications](valves/specifications.json) · [Design docket](../DOCKET.md) · [Earlier matrix](../VALVE_MATRIX.md)

Download the HTML using the raw-file download on GitHub. Open it locally and select **Valves**. Appending `#valves` to the local file URL opens that view directly. The notebook can open it too. WebGL is optional. Follow source links in the standalone viewer if your notebook restricts pop-ups. The section, cycle, assembly and spreadsheet remain available. No controller is connected.

**Save before closing.** Use **Valves → Download study** for the four configurations, pressure records, signed traces, waveforms, drive loads, faceplate and joint records, hydraulic checks, offers, tasks and current pump settings. **Open study** replaces the local draft on confirmation. **Spreadsheet → Save case** stores only the pump settings as before. Keep raw test data outside both files. Do not commit private supplier or operator data to this branch.

## From the handler to C++ and parametric CAD · Study 30

Open **Valves → Port duty → Study 29 → Try worked example**. Below the test commands, **Study 30** offers one **Motion case · JSON** per compatible test pair, bore, drive, mode and timing fraction. Select a row before downloading. The export requires unit delivery ratios. The check is geometric only. Save the full study separately to preserve design and motor inputs.

The [simulation workflow](simulation/README.md) builds a cycle from that export, verifies two independent example problems, plots the results and optionally generates a five-part STEP assembly. The [architecture and equation map](simulation/ARCHITECTURE.md) separates those calculations from the proposed pressure and external solver work. The existing WebGL assembly stays available as a schematic.

## One motor and two transmissions · Study 29

Open **Valves → Port duty → Study 29 → Try worked example**. The [VS Code workspace](PEAR_V2.code-workspace) opens the full checkout. See [local development and Ansys preparation](valves/FEA29.md) for the repeatable checks and [the LaTeX note](valves/PEAR_Motor_29.tex) for the derivation and the worked example.

1. Choose a bore range and required flow and rate pairs. Keep the rod, gaps, delivery factors, installed valve limits and timing consistent. The existing hydraulic calculation gives stroke, barrel length and commanded reversals for each choice.
2. Select one hydraulic mode under **Test a pair**. In **McLennan M66CE-24**, select **Test pair** or **Required rows together**. The latter intersects the constraints at a single ratio for that mode and bore. Check other routes separately. Changing the motor inputs leaves the earlier kinematic coverage counts alone.
3. Enter chamber gauge pressures for both moves, slide resistance, masses and output inertia. A single set of pressures applies across this comparison. Separate tests with different pressure assumptions. Leave unknown electrical limits blank. The 5 A supply rating does not establish an armature current limit.
4. Inspect the entered ratio and the common range. The screw is direct. For the disc, the pin radius changes with stroke and the motor turns per disc turn stay fixed. The lowest peak current uses the voltage bounds when available. Compare it with the separate current limit. **Motor · CSV** records the conditions, both winding cases and the signed values at electrical peaks. **FEA events · CSV** records mechanical demands at the same instant within each row, including those outside the electrical bounds.

With positive translation towards the cap, the signed drive force and ideal motor demand in SI units are

$$
F=p_c A_c-p_r A_r+\sigma F_f+ma,\qquad
\tau_m=\frac{kF+J_o\alpha+\tau_f}{g}+J_mg\alpha,\qquad
i=\frac{\tau_m}{K_t},\qquad U=R_ai+L_a\dot i+K_e g\omega .
$$

Here $p_c,p_r$ are chamber gauge pressures on the cap and annular areas. $\sigma$ is the direction of motion, $F_f$ the sliding resistance, $m$ translating mass and $a$ acceleration. The signed travel per output radian $k$ is the screw lead divided by $2\pi$ or the yoke radius times $\sin\theta$. The ideal reduction $g$ multiplies output shaft speed $\omega$ and angular acceleration $\alpha$. $J_o$ excludes the rotor $J_m$. The loss torque $\tau_f$ is signed by shaft direction. For armature resistance $R_a$, inductance $L_a$ and back EMF constant $K_e$, the model retains two torque constants $K_t$ from [RS V10751 p. 2](https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf) and [McLennan pp. 2–3](https://www.mclennan.co.uk/datasheet/1455). Check the installed winding and bridge before accepting either.

**Worked example.** To match the note, select Mode II, required rows together, a 40% required move fraction and the three pairs 5/70, 7/50 and 2/180 in L/min and bpm. At 80 mm ID and 8 mm rod OD, the illustrative ±1.5 A and ±22 V bounds exclude a common disc ratio. Mid-stroke load at 7/50 requires more reduction than rotor acceleration at 2/180 permits. This conclusion depends on the assumed loads, timing and current limit. Recheck the real drive, valve losses and acceleration profile before selecting stock.

The calculation uses 64 intervals per smooth piece, including one-sided ramp joins and the screw acceleration extrema. Tests compare peak current and voltage with 1,024 intervals at the example 80 mm bore. This checks numerical sensitivity for those rows. Holds, switching transients, changing pressure, gearbox losses, temperature and controller response remain open. See [the pump derivation](../derivation/pump.pdf), pp. 57, 64–68, 80–83, 180 and 190.

## Leadscrew and rotating disc · Study 28

**Keep one hydraulic requirement and compare two mechanical drives.** Under **Valves → Port duty → Study 29 → Try worked example**, choose both drives or isolate one. Hydraulic Modes I, II and III remain independent of that choice. The assembly, the single-case cards and Study 13 retain their original leadscrew model. This comparison calculates steady repeating commands only.

1. Keep the flow and beat rate paired. Enter candidate IDs, rod OD, plunger and end gaps as in Study 27. Use *Shared travel* for any common physical limit. Delete the example 32 mm if it does not apply. Put an additional screw-only constraint in *Usable screw stroke*. Leave unverified limits blank.
2. Choose the coverage mode, objective and required timing. Every sizing row retains its specified hydraulic route. The optional grid counts one pair when all selected routes and required timing fractions fit. The sizing objective is solved separately for each actuator and bore. The required volume and travel at any one duty are the same for either drive.
3. In *Actuator settings*, enter the measured limits at each output shaft, pin centre range and radial edge allowance where available. The latter includes the outer pin carriage envelope and rim material. A blank disc ramp uses the peak-matched calculation below. Enter 0 to test uniform rotation. For that comparison choose only I or III in both the sizing rows and coverage scope, and 50% as the required timing.
4. Inspect the two sets of extrema. The first table reports the **required rows only**. The expandable table includes all eligible pairs counted on the selected barrel, including stress settings. These are separate maxima at potentially different conditions. A count is not a qualification result.
5. Test a pair to see commanded reversals, pin radius or screw turns and signed shaft speeds. When several splits are selected the two directional maxima may occur on different splits. **Actuators · CSV** gives individual fractions, motion times, port peaks and stroke thresholds. A conflict suppresses commands. Quantities retained beside a conflict are theoretical demands. **Download study** retains custom settings. The worked example is temporary.

### Common motion requirement

See [pump.pdf](../derivation/pump.pdf) pp. 2, 15–22, 57, 64–65, 68, 77 and 161. Study 27 supplies the net delivery area and the centred positions BDC and TDC. Use S = TDC − BDC in mm. With beat duration P = 60/H in seconds and selected move fraction s, advance takes sP. Return takes (1 − s)P in I and III. In II both moves take sP with a hold of (1 − s)P after each. One complete mechanical cycle spans two beats in II. Move time T below always excludes the hold.

### A · Direct leadscrew

Decision 16 and F2.169–170 give the Ooznest TR12×12–2P screw LS-TR12-12-2P-CTS and flanged brass nut LSRFN-TR12-12-2P-B. Nominal diameter 12 mm, six starts, pitch 2 mm, lead l = 12 mm/rev, coupling 1:1. The revised 300 mm stock is separate from usable travel. Establish the latter from the actual nut, support, fixture and end-stop stack. Leave motor speed limits open pending evidence at load.

With normalised time u from 0 to 1, the piston completes the fraction 10u³ − 15u⁴ + 6u⁵ of a move. Turns per move are ±S/l. Peak speed magnitude is 60 × 1.875 S/(lT) rpm. Peak shaft acceleration is (2π/l)(10/√3) S/T² rad/s². The shaft reverses for return. At fixed delivery ratios, bore and split, doubling H at the same Q halves turns and move duration, so peak rpm stays constant.

### B · Adjustable Scotch yoke

The project concept sheet *PEAR One Way Drives*, p. 1, Concept 01, and *PEAR Drive Speed*, §2, give a pin moving in a transverse slot. *PEAR Eccentric Feasibility*, first input cell, proposed 4–25 mm for an earlier trial. No radius limit is imposed by default. A finite connecting rod would change the waveform and requires the separate Concept 02 model.

Set the pin radius r = S/2 between operating conditions. For disc angle θ measured from BDC, the plunger mid-plane is z = L/2 − r cos θ. Each move advances the disc by π radians. Its cycle mean is H rpm for I and III or H/2 rpm for II. Uniform rotation fits equal non-dwelling half-turns only. Holding the piston stationary at fixed radius requires stopping the disc during each dwell. A motor or transmission has yet to be selected for the disc.

**Proposed speed law for timed movement.** Use a raised-cosine speed ramp over fraction b of each end of a move with 0 < b ≤ 0.5. During the first ramp, ω/ωpeak = [1 − cos(πu/b)]/2. Coast at full speed, then mirror the ramp. Integrating the speed gives π radians with ωpeak = π/[(1 − b)T]. Peak disc speed is 30/[(1 − b)T] rpm and peak angular acceleration is π²/[2b(1 − b)T²] rad/s². A smaller b reduces peak rpm but raises the required angular acceleration. Zero selects a separate constant-speed model.

The peak piston speed is cv S/T where cv = π/[2(1 − b)]. The default b = 1 − 4π/15 ≈ 0.162242 matches the existing 1.875 speed factor. Peak geometric port demands use the corresponding cv times mean flow during each move. Matching this peak does not reproduce the waveform. Forcing an exact quintic piston displacement through the cosine relation would give an unbounded disc acceleration at the ends of the move. The code maximises r(cos θ ω² + sin θ α) over the initial ramp, checks the coast entry and uses symmetry for the remaining motion. At the default setting the piston acceleration factor is approximately 7.91742 compared with 5.77350 for the screw.

**Ramp bounds.** For each mandatory move, a shaft speed limit n gives b ≤ 1 − 30/(nT). A positive acceleration limit α requires b(1 − b) ≥ π²/(2αT²). Piston speed and all active port limits impose further upper bounds through cv. Intersect these bounds over the specified duties. This interval is necessary only. Check the selected fraction separately for piston acceleration, radius, packaging, pressure and load. The disc output diameter must be at least 2(rmax + edge allowance) using the outermost design pin centre. This lower bound omits the envelope of any larger hub, counterweight, motor or guard.

### What the example reveals

With Study 27 inputs, the 80 mm ID and 8 mm rod give 58.152 mm inner length and 27.992 mm design stroke for the three mandatory pairs. In Mode II the pin must span 1.111–13.996 mm. The ratio of required settings is 140/(2,000/180) = 12.6 at fixed effective area. A 4–25 mm adjustment gives only 6.25. Changing bore alone cannot make that proposed range cover both ends. Across all three hydraulic modes the smallest required radius is 1.105 mm. Check access to the centre, radial setting accuracy, the support and balance before choosing this concept.

| Mode II, 40% move | S (mm) | Screw rev/move | Screw peak rpm magnitude | Pin r (mm) | Disc peak rpm |
|---|---:|---:|---:|---:|---:|
| 7 L/min, 50 bpm | 27.992 | 2.333 | 546.7 | 13.996 | 74.6 |
| 5 L/min, 70 bpm | 14.282 | 1.190 | 390.5 | 7.141 | 104.4 |
| 5 L/min, 120 bpm | 8.331 | 0.694 | 390.5 | 4.165 | 179.0 |
| 2 L/min, 180 bpm | 2.222 | 0.185 | 156.2 | 1.111 | 268.6 |

For the same axial force F in N, the ideal signed torque contribution is F l/(2π × 1,000) N m at the screw and F r sin θ/1,000 N m at the disc. The CSV reports the largest absolute lever arm in mm. At 5/70 the arms are 1.910 and 7.141 mm. Zero arm at either dead centre does not remove bearing and pin reactions. Add the actual shaft inertia, friction, guide loads, adjustment mechanism, motor and transmission losses at coincident states before drawing conclusions on torque or power.

**Verification and next decision.** Run `node valves/actuator28.test.cjs`. The tests check integrated turns, derivatives, radius limits, speed signs and independent counts on the grid. Run `python3 valves/actuator_report.py OUTPUT_DIR` with NumPy and Matplotlib for independent plot data. Both drives need encoder position, signed flow and pressure measurement at common planes under repeatable loading. In particular check the screw reversal error and the disc inner radius, locks, inertia and dwell. The required adjustment rate between settings remains open. No simulation, actuator procurement or design freeze follows from these calculations.

## Stroke capacity and operating reversals · Study 27

Expand **Study 27** for the earlier reference calculation with quintic piston motion and all three sizing fractions. The additional actuator limits apply only to the Study 28 results.

**Which pairs must the pump deliver, and how much extra travel buys useful flexibility?** Use **Valves → Port duty → Study 29 → Try worked example**. Switch back to enter your own cases. Only the trial settings persist in a saved study. The separate live test defaults to the viewer settings for a new trial.

1. Use a working bore D compatible with the installed valves, rod, seal and plunger. Compare several IDs with the same physical rod diameter d where appropriate. Any change in plunger thickness, required gaps, moving parts or load assumptions calls for a separate comparison.
2. Enter the mandatory combinations as paired values of Q in L/min and H in beats/min. Optionally specify I, II or III on a row. A blank mode requires all three. Include the minimum controllable stroke, drive travel, speed, acceleration and installed port flow limits where known. A blank limit remains open.
3. Choose **Required rows only**, **At least this many pairs** or **Most pairs, then shortest**. The mode selector here determines which optional settings count. Every mandatory row retains its own modes. The three movement fractions 0.40, 0.50 and 0.60 must all fit. A blocked mandatory duty stops that candidate.
4. Change **Test a pair** to read the two reversal coordinates for each selected barrel without resizing it. The test may use a different mode or timing. A failed check suppresses that command. Expand **Reversals for every required duty** for the original cases. **Capacity · CSV** includes all breakpoints, the limiting coordinates, the permissible centre interval for each accepted command, chamber sweeps, assumptions and conflicts.

### Design variables and objective

For each candidate D, minimise inside length L subject to every required duty and, if requested, a minimum count of grid settings. The full flexibility option first maximises that count, then minimises L. Report the alternatives across D. Choosing one requires the radial space, load and control constraints for each layout.

Use net volume V = 1,000 Q/H in mL/beat. Let Ac = πD²/4 and Ar = π(D² − d²)/4 in mm². The effective delivery area A in mm² is ηc Ac in Modes I and III, and (ηc Ac + ηr Ar)/2 in Mode II. The η values are net delivered volume divided by geometric sweep for each chamber under the declared conditions. Mode II averages two alternating deliveries. Mode III requires an independent replenishment check.

For duty i, Sᵢ = 1,000 Vᵢ/Aᵢ in mm. The design stroke S must cover the largest Sᵢ plus any increase needed for the coverage target. The swept cap volume is Ac S/1,000 mL. The design net capacity for the selected modes is the smallest of their A S/1,000 values. This volume limit alone does not establish achievable flow. Required port rates, drive motion and delivery under load can restrict a setting further.

With plunger thickness t, total rod and cap gaps cr and cc in mm and permissible utilisation u, calculate

**L = max(t + cr + cc + S/u, t + 2 max(cr, cc) + S).**

Track the plunger mid-plane from the inner rod plate. The physical limits are cr + t/2 and L − cc − t/2. The operating points are **BDCᵢ = (L − Sᵢ)/2** and **TDCᵢ = (L + Sᵢ)/2**. A shorter stroke brings both ends inwards. The design fraction Sᵢ/S differs from the geometric travel fraction Sᵢ/(L − t − cr − cc). Moving the centre changes the residual volumes. The current rule retains the cylinder midpoint even when the clearances differ.

See [pump.pdf](../derivation/pump.pdf) pp. 1–3, 9, 15–22 and 161, especially G1.4–11, F2.4, F2.17–25, F2.30–32 and F2.468. The optimisation below is an extension of those geometry and delivery relations.

### Finding the shortest length

The exploratory grid contains 51 flows from 2 to 7 L/min at 0.1 L/min spacing and 141 whole rates from 40 to 180 bpm. A grid point counts once if all selected routes and splits pass the entered limits. No probability or physiological importance is assigned to the count. Enter a specific duty as mandatory whenever its loss would matter. A large count can hide a missing low-rate, high-flow duty.

First remove points that fail a length-independent check, including the drive travel limit. With fixed delivery ratios, maximum required stroke over the selected modes is proportional to Q/H. Sort the surviving points on this ratio. To cover at least k, take the greater of the compulsory maximum stroke and the kth smallest surviving stroke. Shortening it would lose either a mandatory duty or the kth setting. Equal thresholds enter together. Both terms in L increase with S. This gives the shortest length for that bore. The handler checks the resulting count again using the fitted barrel and Study 25. Re-evaluate the ordering if delivery ratios change with stroke, rate or load.

| Example ID (mm) | Minimum L (mm) | L for at least 7,150 pairs (mm) | Most pairs | Shortest L at that count (mm) | Net capacity at that count (mL/beat) |
|---:|---:|---:|---:|---:|---:|
| 76 | 61.531 | Unavailable | 7,128 | 62.562 | 144.19 |
| 80 | 58.152 | 60.374 | 7,175 | 62.595 | 160.00 |
| 84 | 55.248 | 57.262 | 7,191 | 62.297 | 175.00 |
| 87 | 53.328 | 55.205 | 7,191 | 59.898 | 175.00 |

The editable example uses the assumptions in Study 26, including hypothetical 32 mm drive travel, cap and rod port limits of 33 and 32.7 L/min respectively, and unit delivery ratios. All four minimum builds cover 7,110 pairs. At 80 mm ID the minimum design has 140 mL/beat common capacity and 140.70 mL cap sweep. At 5 L/min and 70 bpm, Mode II uses 14.282 mm from 21.935 to 36.217 mm. This is 51.0% of the selected design stroke and 45.9% of geometric travel. At least 7,150 settings gives 7,151 because several share a threshold.

**Open evidence.** These are steady repeating commands. A change of setpoint can involve an extra displacement between the old and new endpoints. Check the transition volume and timing before controller use. The example leaves the control floor, speed and acceleration open. Check tolerances, measured delivery, filling, pressure, load and signed waveforms before any CAD freeze. No dynamic simulation, qualification or valve rating is implied.

Run `node valves/capacity27.test.cjs` to test the calculation. Run `python3 valves/capacity_report.py <output-directory>` with Node and Matplotlib installed to reproduce the example data and plots. The plotted steps end at the shortest length achieving the best discrete coverage for each bore.

## Cylinder length from required delivery · Study 26

**Vary the working bore. Calculate the required length for each candidate.** The control order follows [the project derivation, pp. 3, 9 and 15–22](../derivation/pump.pdf), [Decisions 03–07 and the CAD boundary](../DOCKET.md) and [the reference sizing module](../sizing.py). No production dimensions, control settings or physiological load combinations are selected here.

1. Open **Valves → Port duty → Study 29** and expand **Study 26** for the baseline results. Enter candidate working IDs in mm and the physical rod OD for this comparison. The bore must eventually accommodate both valve layouts, port access and the plunger assembly. Check those interfaces for each build. Keep the physical valve passage separate from cylinder ID.
2. List the compatible **sizing duties**, one row for each paired mean pump flow in L/min and heart rate in beats/min. Append I, II or III for a specific route. Omit the route to test all three at that pair. Never combine an independent maximum flow with a minimum rate automatically. A 7 L/min, 40 bpm request is optional. Keep 7 L/min at 180 bpm as the separate high-rate stress check from p. 84.
3. Supply the assembled plunger thickness and total minimum gaps at the cap and rod ends in mm. Include wet-side protrusions once. The defaults use Faceplates data if available, adding each gap and its intrusion. Enter the travel utilisation limit to calculate the length with reserve. Ratios and end geometry must apply throughout the comparison. Run separate trials when assembly details, fluid, load or measured efficiencies differ. Record their references.
4. **Test a pair** changes the requested settings on the already sized barrels. It never resizes them. Different mode and timing selections in this check change the map only. The outer viewer has its own case and cards. **Sizing · CSV** exports input conditions, one length per ID, stroke and volume balances, and the range at every whole rate for the selected mode and timing scope. **Download study** saves custom inputs. The worked example is isolated.
5. Expand **Study 25** to compare an existing cylinder using its original axial geometry. **Study 24** retains the inverse bore screen at that supplied length. The earlier 60 mm trial belongs to this separate question. A known drive limit flags shortfall independently. Neither actual stock length nor drive travel can reduce the required length.

### Calculation and rationale

| Step | Governing reference | Result |
|---|---|---|
| Count intended external beats | F2.1–4, pp. 15–16 | Net mL/beat = 1000 Q/H. The pump outlet and phantom inlet may have different targets. |
| Calculate both sweeps | G1.32–35, p. 9 and F2.10–16, p. 18 | Area times commanded motion gives displacement. The rod reduces the return area. Fixed cavities cancel from the volume difference. |
| Apply net delivery ratios | F2.30–32, p. 22 | Modes I and III count the cap delivery once. Mode II has two deliveries per cycle at H/2 cycles/min. Check individual pulse differences. Mode III still needs periodic replenishment. |
| Find the largest one-way stroke S | F2.17, p. 19 | Take the maximum over the specified pairs and modes at each working ID. Keep the governing row and recalculate the rod area fraction at each ID. |
| Separate geometry, reserve and placement | F2.19–20, p. 19 and F2.22–24, p. 20 | For thickness t, end gaps c and r, and utilisation ceiling u, the geometric minimum is t + c + r + S. With reserve use t + c + r + S/u. Centring about the cylinder midpoint also requires t + 2 max(c,r) + S. Use the larger of these last two lengths. |
| Check the resulting assembly | F2.468, p. 161 and F2.625–627, p. 229 | Reapply the length to the original travel check. The map can then apply separate constraints from travel, valve capacities, speed, acceleration and minimum sweep. Pressure, loading, rod guidance, compliance and signed waveforms still require evidence. |

Length here means **inner faceplate separation**. Only the travel term receives the utilisation factor. A blank limit leaves the reserve and resulting design length open. The table can still report stroke and any available geometric checks. Stock cut length needs the actual end-fitting datums. Use unrounded results and recheck tolerances before any CAD release. These are mathematical minima.

### Same delivery, different lengths

The editable illustration uses 5/70, 7/50 and 2/180 in all modes. The 7/50 row is an illustration from Study 25, not an agreed physiological case. It sets 140 mL/beat. Retain the example 8 mm rod, 16.05 mm plunger, 5 and 6 mm total end gaps, 0.90 utilisation and unit delivery ratios for comparison. The 32 mm drive and assumed installed bounds of 33 L/min per cap port and 32.7 per rod port are screening inputs only.

| Working ID (mm) | Largest stroke (mm) | Geometric minimum (mm) | Inside length with reserve and centring (mm) |
|---:|---:|---:|---:|
| 76 | 31.033 | 58.083 | 61.531 |
| 80 | 27.992 | 55.042 | 58.152 |
| 84 | 25.378 | 52.428 | 55.248 |
| 87 | 23.650 | 50.700 | 53.328 |

At 40 bpm the common travel-limited ceiling is 5.6 L/min for all four. The different ceilings in Study 25 arose from imposing a common inside length on different bores. If 7/40 is deliberately included, the 80 mm example needs a 34.990 mm sweep and a 65.928 mm internal length. Its 32 mm trial drive is then short by 2.990 mm. Changing a test point alone leaves the design unchanged.

### Reproduction

Run from this folder. The [handler calculation](valves/barrel26.js) reuses [the forward duty equations](valves/duty.js). The [Python cross-check](valves/barrel26_check.py) imports the original sizing module and checks 576 cases across bore, rod, duties, routes, delivery and gap combinations. It compares stroke and the geometric minimum with the original Python model, then checks reserve and centring independently. The test exercises the rod-first route only as a conditional volume calculation. These are numerical checks.

```sh
node valves/barrel26.test.cjs
python3 valves/barrel26_check.py
python3 valves/build.py --check
```

## Adjustable flow and heart rate · Study 25

**Vary heart rate and mean flow independently within a reported range.** A request for 7 L/min at 40 bpm remains an optional travel comparison. A design that cannot reach that point can still cover the rest of the agreed duties. Retain 7 L/min at 180 bpm as a separate acceleration and loaded stress check. This clarification supersedes treating every exploratory row as compulsory for bore selection.

Open **Valves → Port duty → Study 29** and expand **Study 25** for the supplied-length comparison. Choose **Try worked example** to explore trial bores without changing saved inputs. Set the flow, pulse rate, operating mode and move fraction. The two control inputs in Study 25 are independent of the viewer cards. They are stored with the current build and viewer case for custom trials. The table answers three questions for each ID.

- Which flow settings are within the entered limits at this rate?
- Which whole rates permit the requested flow, and which permit every flow from 2 to 7 L/min?
- If the requested point falls outside a limit, which check should be revisited first?

The move fractions are 40%, 50% and 60%. **All three** takes the intersection across the respective choices. Both faceplate layouts remain in place in the single-mode views. Study 24 is now nested below the map for testing several specifically required duties together. Its input rows have no effect on the map. **Existing cylinder · CSV** retains assumptions, limits, requested-pair sweeps and a row for every whole rate and ID. Missing values remain open. The control increments are the existing viewer settings in PEAR_GUI_Review.html, not measured accuracy. The 7,191 pairs are a descriptive count of 141 whole rates times 51 flow settings. The count carries no physiological weighting, probability, acceptance or design-matrix score.

### Analytical construction

At fixed working bore, rod OD, mode, movement fraction and delivery ratios, let Q denote net mean L/min and H denote beats/min. Period is 60/H seconds and mean net volume is 1000Q/H mL per beat. Changing H at fixed Q requires changing the commanded sweep, including the two-beat volume balance in parallel operation. See [the existing duty model](valves/duty.js) and Study 24 for the displacement equations.

[The range solver](valves/combinations25.js) evaluates the forward model once at Q = 1 L/min and H = 60 bpm for normalisation only. For that reference let S₁ be the one-way travel in mm, v₁ and a₁ the peak speed and acceleration in mm/s and mm/s², and pᵢ the peak flow in L/min at active port i. At any rate the demand per unit of mean flow is S₁ × 60/H for travel, v₁ for speed, a₁ × H/60 for acceleration and pᵢ for port flow. This scaling assumes the same quintic shape and timing fractions and constant delivery ratios. It makes the rate dependence explicit.

- The lower edge is the greater of 2 L/min and the smallest controllable sweep divided by the travel per unit flow.
- The upper edge is the least of 7 L/min and each available ceiling divided by the corresponding demand per unit flow. Port capacities must be supported across the entire installed pulse, flow and rate region. A conflict in fixed geometry removes every pair.
- Invert those inequalities to give an interval of rates at a specified flow. For a full 2–7 L/min band, evaluate the control floor at 2 and the upper constraints at 7. Round inwards to 0.1 L/min and 1 bpm only after intersection. Unrounded flow bounds remain in the CSV.

### What matters for CAD

The Study 14 illustration keeps the 8 mm rod, 29.655 mm of usable stroke, ideal delivery and hypothetical cap/rod bounds of 33/32.7 L/min. The table gives maximum flow commands under those limits. Each lower edge is 2 L/min because minimum controllable travel is unknown. Speed, acceleration and matched pressure capability also remain open.

| Actual ID | At 40 bpm | At 45 bpm | At 50 bpm | Full range of 2–7 L/min | Settings inside entered limits |
|---|---:|---:|---:|---|---:|
| 76 mm | 5.3 | 6.0 | 6.6 | 53–180 bpm | 7,074 |
| 80 mm | 5.9 | 6.6 | 7.0 | 48–180 bpm | 7,143 |
| 84 mm | 6.5 | 7.0 | 7.0 | 43–180 bpm | 7,181 |
| 87 mm | 7.0 | 7.0 | 7.0 | 40–180 bpm | 7,191 |

Holding the other example parameters fixed, changing both delivery ratios to 0.99 limits the 80 mm example to 6.9 L/min at 70 bpm. A separate 3 mm minimum controllable sweep changes its lowest setting at 180 bpm to 2.8 L/min. Those are sensitivity trials. A smaller bore can ease fine stroke control while reducing low-rate, high-flow capability.

For a candidate full range starting at 50 bpm, 7 L/min demands 140 mL/beat. At 180 bpm, 2 L/min demands 11.11 mL/beat. With ideal delivery the 80 mm example needs 2.21–27.99 mm usable sweeps across those duties. The 50 bpm threshold is an illustrative design choice. Carry the measured delivery, valve bounds, commanded stroke and period into matched circuit tests. Pressure, signed waveforms, reversal, make-up in III and beat alternation in II remain independent checks. See PDS_Pump.pdf pp. 1 and 5, [Decision 18](../derivation/extremes-check.md) and Study 24.

Run the commands below from this folder to verify both lookup directions against all 7,191 commands for ten combinations of limits and to recreate the Matplotlib plot and source table.

```sh
node valves/combinations25.test.cjs
python3 valves/combinations_report.py /tmp/pear-combinations
python3 valves/build.py --check
```

## Physiological duty and inverse sizing · Study 24

**Choose the required flow–rate pairs before freezing the working bore.** Under **Valves → Port duty → Study 29 → Study 25 → Study 24**, enter rows of mean flow Q in L/min, heart rate H in beats/min and movement fraction s. Include each required timing. Use **Try worked example** to change assumptions in isolation. Return to your inputs to save a custom case with **Download study**. **Envelope · CSV** includes source notes, openings, shared bounds and unrounded trial values. The top cards still describe the current single duty.

### What to agree

1. Specify each compatible flow, rate, timing, duration and matched load. The pump PDS, pp. 1 and 5, defines mean delivery from 2 to 7 L/min and 40 to 180 beats/min. Its accuracy test includes uncertainty. Pair the required 2, 5 and 7 L/min checks with appropriate loads and keep 100 and 120 beats/min in the elevated programme. The four probes below do not replace that programme.
2. Name each target plane. Match signed flow, pressure, phase and reversal at the pulmonary and systemic planes and at the phantom inlet as applicable. Record the blood analogue, temperature, tubing, compliance, resistance and suction conditions. Do not equate displaced flow with the phantom trace or combine unrelated pressure extremes into a chamber differential.
3. Narrow the common working bore using the installed valve envelopes, actual rod OD and usable stroke. Iterate these with delivery measurements and drive capability. Resolve hydraulic and geometric conflicts before assigning component ratings. Nominal manufacturing limits, force under load and joint work come later.

See [the design docket](../DOCKET.md), [Decision 18 and the two extremes](../derivation/extremes-check.md) and the Study 14 dimensional example. Screening all three modes on a common build keeps the options open. Mode-specific intervals below still include both face layouts for that build. A dedicated single-chamber build needs its own packaging inputs.

### Mathematical basis

Use D for actual operating ID and d for fixed rod OD, both in mm with D > d > 0. Let r = 1 − (d/D)². Delivery ratios c and e refer to the cap and rod ends. V = 1000Q/H is net mL per beat. With one common stroke, cap displacement W is V/c for I and III or 2V/(c + e r) for II. Rear displacement is rW on a wet rear. Travel S = 4000W/(πD²) mm. Both strokes occur within one beat in I and III. In II each move delivers on a separate beat followed by a hold. A complete mechanical cycle takes two beats. Inspect the fractional departure of each delivered beat from the pair mean, |c − er|/(c + er). The mean-flow accuracy requirement does not constrain that alternation by itself. For III arrange a make-up path for the geometric shortfall W(1 − r). Check branch routing separately.

For a quintic move of T seconds, peak port demand is 0.1125 times the port displacement in mL divided by T, in L/min. Peak speed is 1.875 S/T in mm/s and peak absolute acceleration is 10 S/(√3 T²) in mm/s². Advance lasts 60s/H seconds, where s is the timing fraction. Return lasts 60(1 − s)/H seconds in I and III or 60s/H seconds in II. At fixed timing, geometry and efficiency, the critical quantities scale as Q/H for travel, Q for speed and peak port flow, and QH for acceleration. Cap pressure sensitivity is πD²/4000 N/kPa. Solve net force using time-aligned pressures on both actual areas.

The solver in [envelope24.js](valves/envelope24.js) performs two constrained optimisations.

- **Find the smallest and largest compatible D.** Convert speed and acceleration limits to allowed travel at the shortest move. For each travel ceiling U, put K = 4,000,000 Q/(πHU). Require D² ≥ K/c for I and III or D² ≥ (2K + e d²)/(c + e) for II. Reverse the inequality for a smallest controllable sweep. Each port bound becomes linear in r after multiplying by the positive delivery denominator. Intersect the resulting limits with [the face and axial checks](valves/fit.js). Blank limits stay open. A missing real limit can eliminate the entire interval. Boundary contact gives no tolerance allowance.
- **Maximise the common fractional increase in upper demands.** Scale Q uniformly at fixed H, splits and delivery ratios. Keep the smallest commanded sweep at the original low duty. Intersect all upper constraints by bisection on the scale factor, with 54 refinements after bracketing. This is a sensitivity measure under fixed capacities. Its limiting ID has no spare margin to the active constraint at that increased demand. Larger D lowers required speed and raises pressure sensitivity. No preference weight is implied.

### What changes the answer

| Conditional experiment | Working ID in mm | Interpretation |
|---|---:|---|
| 5/70, 7/180 and 2/180, each at 40%, 50%, 60% | 75.047–96.775 | Mode II pulse bounds limit both ends |
| Also retain the 7/40 travel probe | 86.866–96.775 | 175 mL/beat drives the lower edge |
| Increase inside length from 60 to 62.61 mm with 32 mm drive | 83.636–96.775 | The drive then limits stroke |
| Both delivery ratios 0.999, original 60 mm length and all probes | Empty | Required ID ≥ 86.909 mm, rear pulse requires ID ≤ 85.226 mm |
| Both ratios 0.99, same probes | Empty | Even the Mode I cap peak of 33.144 L/min exceeds 33 L/min |

These are synthetic sensitivities. The example reuses the Study 14 8 mm rod, inside length 60 mm, plunger 16.05 mm, end allowances 5 and 6 mm, 90% utilisation and 32 mm drive, giving 29.655 mm usable. It assumes fixed whole-pulse bounds of 33 L/min per cap port and 32.7 L/min per rod port across all duties and diameters. This extension is unverified. The real-data view deliberately leaves multi-duty bounds blank until supplied. The 2/180 row probes short travel only. Neither 7/40 nor 7/180 is an approved paired load. The 44 mm outer service radius used for ports cannot establish plate coverage, barrel fit or room for ties.

At ideal delivery the largest simultaneous increase under these constraints is about 0.083% near 86.90 mm, where available travel and the rear port bind. This is too sensitive to support stock selection. For a 76 mm build, travel alone permits 133.78 mL/beat or 7 L/min from 52.32 beats/min. Keeping 7/40 at that ID needs at least 38.7913 mm usable drive and 70.1514 mm inside length under the same end allowances. Check the new geometry again. For actual equipment obtain installed pulse bounds spanning each proposed case and measured delivery ranges. Use separate runs for different evidence sets. Link signed traces and uncertainty to Studies 11–13 before judging performance. No seal, valve, actuator or torque setting is selected.

### Reproduction

Run from the design folder. Tests compare the inverse conditions with 2,856 forward checks plus analytical endpoints. The plots use Python and Matplotlib. No pressure simulation, physical validation or FEA has been performed in this study.

```sh
node valves/envelope24.test.cjs
python3 valves/envelope_report.py /tmp/pear-envelope
python3 valves/build.py --check
```

## Materials and thickness · Study 23

**Choose a grade, condition and machined section together.** Open **Valves → Port duty → Joint → Materials and thickness**. Reuse the drawing and factored pressure rows, supporting washer geometry, fastener and seal records. Carry each material option under a separate design revision into the [FEA comparison](valves/FEA22.md). The outputs are search criteria and necessary checks. They do not qualify a grade or create a score.

| Part or interface | Properties to obtain for the actual condition | Decision affected |
|---|---|---|
| Machined faceplate | Grade, temper or conditioning, stock form, E and ν, permissible principal bending stress, expansion coefficient and minimum remaining section with tolerances | Net section for stiffness and strength. Recheck the Study 17 strips, interrupted lands and local contact in 3D. |
| Cylinder | Stock form, bore and ovality tolerances, elastic and time-dependent properties, temperature expansion, fluid and cleaner compatibility | Bore and alignment, land support, barrel strain and retention after heating, dwell and cooling. A transparent tube can be paired with independently selected end plates. |
| Purchased screw, washer and mate | Grade, effective axial rigidity, expansion, proof and thread data, supported contact area, permitted bearing pressure, surface treatment and torque–clamp evidence | Ceiling, thread engagement, settlement, preload scatter and retention. Verify corrosion compatibility of the complete wet assembly. |
| Seal and fluid | Compound, hardness, squeeze and force curve, swell, time, temperature, blood analogue and cleaning exposure | Gland and land reserves, seal reaction and retained clamp. Keep the gasket route separate. |

### Properties from geometry and geometry from properties

For the homogeneous, linear, isotropic solid-disc approximation, bending rigidity D = E t³ / [12(1 − ν²)] in N·mm, with E in MPa and net thickness t in mm. See [MIT 2.080J Recitation 5, p. 1](https://ocw.mit.edu/courses/2-080j-structural-mechanics-fall-2013/de27f1d8f647ff995771d4b8d48d34bc_MIT2_080JF13_Recitation5.pdf#page=1). Reuse the [Study 15 solution](valves/plate.js) for the greatest absolute pressure differential on this face. The clamped and simply supported results are separate idealisations. They need not bound the machined plate.

* At fixed span, pressure, support, ν and net thickness, E × centre deflection is constant. Required E = (E × predicted deflection) / allowable centre deflection. Evaluate the coefficient at unit modulus when a supplier modulus is unknown. The corresponding principal bending stress is the demand to compare with a separately justified allowance. The centre deflection limit is independent of the local gland limit.
* At a candidate E and bending allowance, calculate both the thickness required by centre motion and that required by stress. The larger controls that idealisation. An unknown limit leaves the combined thickness open. A 10% reduction in net thickness requires 1/0.9³ = 1.372 times the modulus to maintain deflection at fixed ν. At that thickness the pressure-only stress increases by 1/0.9² = 1.235 independently of E. Neither ratio refers to a chosen material.
* Reuse the Study 20 bearing annulus. Area in mm² = π (OD² − effective ID²)/4. Mean pressure in MPa = per-bolt design ceiling in N / area. The corresponding force bound is the justified mean bearing allowance times area. Reaching this limit flags a conflict under tightening torque. It never replaces the existing joint ceiling. Inspect edge loading, washer flexure, plate indentation and time-dependent settlement independently.
* Distinguish the pressure reference's net thickness, machined stock, local grip through each head, and total fastener grip. Do not infer any from another. A thicker part can require a different screw length and a new torque calibration.

### Common tension under a uniform temperature rise

A single cylinder and shared through-ties use common properties from **Cylinder & FEA**. Enter a common value once or give matching values. Resolve conflicting records before combining. Study 18 retains its independent symmetric trial. For Study 23 the two faceplates can differ, so supply each coefficient and actual length in the grip. Independent fasteners require their own load paths.

Let L be tube length, h₁ and h₂ the lengths through the two heads and G = L + h₁ + h₂, in mm. Let α₀, α₁, α₂ and αᵦ be tube, cap, rod plate and tie expansion in µm/(m·K). With common rise ΔT in K, the differential free expansion in µm is

**δ = ΔT [(α₀ − αᵦ)L + (α₁ − αᵦ)h₁ + (α₂ − αᵦ)h₂] / 1,000.**

For n equal ties and a seated, concentric elastic stack, total series compliance in mm/N = L/(E₀ A₀) + G/(n Eᵦ Aᵦ) + 0.000001 × extra. Use tube annular area A₀, effective tie area Aᵦ in mm², moduli in MPa and the Study 18 aggregate extra compliance in µm/kN. Thermal tension change per tie in N = δ / (1,000 × n × compliance). A positive value raises tension on heating. Matching all expansion coefficients gives zero. For equal plate properties the result reduces to the hot-minus-cold increment in Study 18. See the thermal compatibility treatment in [NASA/TM-20250005284, Appendix E](https://ntrs.nasa.gov/api/citations/20250005284/downloads/TM-20250005284_final_06042025.pdf?attachment=true#page=68).

The reference neglects axial compression of the heads and assumes other grip components have negligible differential expansion. It excludes pressure, temperature gradients, settlement, seal nonlinearity, loss of contact and support reactions. Review these on the actual load path. Account for thermal gain or loss only once in the joint envelope. Do not copy the thermal increment automatically into service tensions.

### Evidence for a wet polymer component

The [PERSPEX Design Guide, Table 1, p. 5](https://www.perspex.co.uk/Perspex/media/General/technical-library/PDFs/Perspex-Design-Guide.pdf#page=5) separates six-hour intermittent and ten-year continuous data for cast sheet at 20 °C. [Materials Today Communications, DOI 10.1016/j.mtcomm.2019.100710](https://doi.org/10.1016/j.mtcomm.2019.100710), abstract, reports stress-dependent tensile creep experiments on a commercial PMMA grade at 26 °C. Neither supplies a warm wetted tube rating or a compression relaxation law. Request grade- and process-specific data for the actual fluid, temperature range, dwell, cycle count and cleaner. Separate acute loading, sustained assembly clamp and reassembly cases. Use conditioned specimens to establish material behaviour and separate assemblies to validate retained load and leakage.

**Evidence handover.** [Study 23 code](valves/material23.js) attaches the component records, pressure limits, material gaps and thermal diagnostic to each Study 22 plan. Use the comparison table for design-level evidence. S10 stays open pending material qualification. Revisit S08, S09 and S11 when geometry, fasteners, seal, finish or service conditions change. No material, limit, supplier or torque has been selected.

## Local faceplate forces and FEA comparison · Study 22

**Use the same free body for the analytical model and the FE check.** Go to **Valves → Port duty → Seal uniformity**. The new table divides both solid lands into sectors centred on the existing bolt axes. Section 3 exports the two faces together. [FEA guide and comparison commands](valves/FEA22.md) · [Sector model](valves/land22.js) · [Plan export](valves/plan22.js) · [Abaqus reference](valves/fea22_benchmark.py) · [Assembly comparison](valves/fea22.py).

**What changes a decision.** At fixed geometry, changing net tension or the first moments changes the pressure plane. Re-spacing equal tensions at fixed total leaves that plane unchanged. A smaller sector then carries less force simply because its area is smaller. Compare mean pressure, local opening reserve and coverage. A boss, plate thickness and the detailed valve recess affect flexibility outside this model. Study 17 provides a separate bending approximation. The full joint FE model and independent tests must resolve those effects before a design claim.

### Derivation from Study 16

Use the same additional ring reaction, physical loaded tensions and outward differential loads. Assume a rigid plane, full contact on two complete annuli and equal normal stiffness per unit area. The Study 16 pressure in MPa is p = m + (X x + Y y)/I, with mean m, first moments X and Y in N·mm and second moment I in mm⁴. Let e point outward along a bolt radius and t point anticlockwise. Resolve the pressure gradient (X/I, Y/I) along e and t as gₛ and gₜ. Sector edges are the pitch midpoints. For n bolts, half-pitch h = π/n radians. For band radii a and b in mm, integration of 1, s, s² and t² with area element r dr dθ gives

* A = h(b² − a²), in mm².
* Q = 2 sin(h)(b³ − a³)/3, in mm³.
* Jₛ = [h + sin(h) cos(h)](b⁴ − a⁴)/4 and Jₜ = [h − sin(h) cos(h)](b⁴ − a⁴)/4, in mm⁴. The mixed term vanishes by symmetry.
* Normal force R = mA + gₛQ in N. The local first moments are mQ + gₛJₛ and gₜJₜ. Rotate them back to the face axes. Summing all sectors and bands must recover the Study 16 resultant and both first moments. These are integral identities, independent of the FE solver.

For the independent absolute service-tension bound ±U in N on each bolt, sensitivity to station i is A/A_total + Q(e · rᵢ)/I, where rᵢ is its in-plane position in mm. The lowest possible sector force is R − U times the sum of absolute sensitivities. Combine both lands' sensitivities **before** taking absolute values for the combined sector. Different sectors can reach their minima at different tension patterns. Do not sum their lower limits. The minimum pressure also checks both angular edges, the direction opposing the gradient if inside the sector, and both radial limits. Non-positive minimum pressure invalidates full contact. The signed continuation is diagnostic.

**Milestones.** Verify the rigid full-contact calculation using the independent numerical reference. For assembly FE work use the real CAD and retain paired chamber loads, measured supports, thermal history and the physical tie identities. Review convergence and unscored S09 evidence using the [comparison guide](valves/FEA22.md). Retain S08 assembly clearance, S10 materials and S11 leakage as separate gates. Nothing in this study updates valve ratings, chooses a screw pattern or authorises tightening.

## Tightening torque · Study 21

**Decision.** Can one setting keep every fastener in its permitted initial tension range? Open **Valves → Port duty → Joint → Tightening torque**. Section 6 now combines Studies 15, 19 and 20. The screen identifies the controlling end and stage, and the uncertainty at which the interval vanishes. It never selects a setting. A negative width rules out the stated combination of bounds for this method. A positive width still leaves the joint to verify.

### Use the existing records

| Input | Enter once for this case | What changes |
|---|---|---|
| Load path and geometry | Sections 1–3. Use the current valve envelopes, bearing faces and both free bodies. For shared ties match the same part, pitch circle, count, mirrored axes and simultaneous case names. | Independent groups are evaluated separately. One shared tie has one initial tension. The ends can have different pressures and limits. |
| Seal and stops | Sections 4–5. Use a conditioned ring curve in N/mm and the groove dimensions. In section 6 give the justified minimum per bolt to reach the stops at assembly, plus the residual clamp needed in service. Cite the allocation and ceiling. | A larger closure force changes the lower bound only when closure governs. Local lift or overload can still rule the joint out. Flat gaskets stay open pending an area/contact and relaxation model. |
| Joint limits | Section 6. Use the weakest justified per-bolt ceiling across assembly and operation. Include installation torsion, thread and support limits, as applicable. Retain the existing loss, gain and load shares. | A larger proof load helps only if it raises the controlling allowable. A higher loss raises the service floor. A higher gain reduces the upper limit. |
| Torque calibration | Give the same effective K bounds on both shared records. Record the method on either face. If entered twice it must agree. Give a bounded fractional error for the chosen torque quantity. | K and running torque change the width and position of the interval. The inverse check reports the error boundary even before the uncertainty is entered. |

**Load envelope.** Assume a single common target for equal fasteners in a group, closed contacts, zero differential at assembly and load cases already including design allowances. For a given end, n × closure floor must cover the Study 19 ring force π × (groove OD − groove width) × assembly line force. This is only a consistency check. Derive a local floor separately, including the worst gap between bolts. The hard stops can carry excess clamp. The Study 16 line reaction describes a service event. Never substitute either whole-face force directly for residual clamp per bolt.

For each end, take the intersection of the assembly interval and every local service interval from [Study 15](valves/joint.js). The service floor in N is loss + max(residual clamp + (1 − lower C) × peak separation, upper C × peak compression). The service ceiling is axial limit − gain − upper C × peak separation. C is the effective fraction of axial loading transferred to the bolt. Both peak demands are non-negative sector magnitudes in N. For common ties take the largest lower bound L and smallest upper bound H over both ends. Do not sum end thrusts or add assembly and service demands. Require 0 < L < H. This is a necessary screen. It cannot reconcile unequal end loads, support reactions and common service tension.

**Torque inversion.** For a nominal diameter d in mm and dimensionless nut factor K, use effective torque = K × (d/1000) × tension in N. Apply this linear envelope only within the evidenced range of the assembled stack. If using compensated effective torque, include compensation uncertainty in the fractional error u and omit running torque here. If using total wrench torque, use its own u and defensible lower and upper bounds Rlo and Rhi in N·m for the non-clamping component. Neither the torque to break a fastener loose nor a single nominal locking value establishes both limits. Exclude running torque from K. Require 0 ≤ u < 1.

* A = Kmax × (d/1000) × L + Rhi and B = Kmin × (d/1000) × H + Rlo, both in N·m. For compensated torque the R terms are absent.
* For a setting T, the least available effective torque is (1 − u) × T − Rhi. The most is (1 + u) × T − Rlo. Therefore A/(1 − u) < T < B/(1 + u). The signed width is upper minus lower. All endpoints give zero reserve on at least one limit.
* Positive width requires B > A and u < (B − A)/(B + A). If B ≤ A, tool accuracy alone cannot recover the interval. This bounds model combines adverse extremes. Verify that the calibration covers them and avoid counting uncertainty twice. A fixed absolute tool tolerance requires conversion to a justified bound across the entire proposed range or a separate calculation.

**Numerical check using Study 15.** The provisional cap case at 300 mmHg and 1.2 N·m bending moment gives 528.7064–845.3881 N per fastener before any new constraints. For d = 5 mm, K = 0.15–0.22 and effective error ±5%, the lower bound is 0.61219 N·m and the upper is 0.60385 N·m. Width is −8.34 mN·m. The error boundary is about 4.316%, with zero reserve at equality. This reproduces the Study 20 exclusion. Tighter limits on the other face or during closure can only narrow this example. No current V2 part, tool specification or operating pressure follows from it.

**FEA preparation.** Save each tolerance case via **Download study**. **Both faces · CSV** keeps three decisions. **Results · CSV** includes the underlying stages and the selected calibration. Plan lower and upper pretension cases and adverse bolt-to-bolt scatter, including opposite sides of the valve cut-outs. Start with assembly, lock the achieved extension, then apply the matching end pressures, hose reactions, supports and thermal cases. Check equilibrium, common tie forces, bearing pressure, barrel ovality and the smallest local squeeze reserve at each end. Compare both sides of a valve recess and each mid-span against the Study 19 limits. Converge the local displacement and contact measures before interpreting them. Keep the symmetric Study 18 reference separate. Include settling and thermal effects once. Calibration of torque versus tension and independent retained-load and leakage checks on the rig remain outstanding.

**Method sources.** [NASA-STD-5020B, torque specification](https://standards.nasa.gov/system/files/tmp/2025%20-01-05%20NASA-STD-5020B%20Final%20-Revalidated.pdf#page=43) and [Appendix A.2, Eqs. 27–30](https://standards.nasa.gov/system/files/tmp/2025%20-01-05%20NASA-STD-5020B%20Final%20-Revalidated.pdf#page=47) explain effective torque and running-torque extremes. [NASA Lewis, Fastener Torque, p. 159](https://ntrs.nasa.gov/api/citations/20110016427/downloads/20110016427.pdf#page=159) gives the K relation. The [ISO 16047 scope](https://www.iso.org/standard/27788.html) excludes additional self-locking features. The inverse limit and load intersection are PEAR calculations. These references supply methods only. See [code](valves/torque21.js) and [numerical checks](valves/torque21.test.cjs).

## Purchased fasteners · Study 20

**24 December 2026 · S09 preparation.** Choose **Valves → Port duty → Joint → Fasteners**. Start with the interfering dimensions and the mating part. The controls in 3 use the layout in 2 and the load information in 1 and 6. Keep the same identifier on both ends for a shared through-bolt. The comparison flags inconsistent shared entries. It does not make two physical bolts out of one tie or reconcile the two end loads. With independent screws, justify each anchor separately. **Both faces · CSV** retains three decisions. **Results · CSV** includes the current end's diagnostics. Save each tolerance case in a separate study before changing the inputs.

### What to request first

| Decision | Search or request | When the value changes |
|---|---|---|
| Physical fit | Standard, SKU and revision for bolt, nut or insert, washers and locking device. Match thread form, diameter, pitch and tolerances. Obtain the actual head, washer, drive and socket envelopes. | Recheck the two plate layouts, valve and tool clearances, grip and thread engagement. The thread size alone cannot set the hole pattern. |
| Limiting load | Obtain the applicable material and property class, proof load, tensile stress area and proof stress, mating strength, washer hardness and supported footprint. | Reopen the bolt, nut or insert, thread stripping and local bearing checks. The project allowable remains separate. |
| Tightening repeatability | Request torque–clamp data for the actual turned part, finish, lubricant, mating threads, bearing face, temperature and reuse condition. Include test scatter and running torque. | Reopen the conversion between effective torque and initial tension. Recheck the common range against both seal requirements. |
| Retained clamp | Record modulus, expansion coefficient, loaded lengths and cross-sections, corrosion compatibility and cyclic evidence where applicable. | Revisit Study 18 stiffness and thermal inputs, settlement and fatigue. Proof stress alone says nothing about the change in tension on heating. |

**Fit from one drawing.** All lengths are mm along the bolt axis. The reference is a headed bolt with a flat bearing datum. L measures from that datum to the tip, c is the excluded tip length, b is the contiguous fully formed external thread span, and G is the assembled grip including washers up to mating entry. The internal thread begins a distance a into that entry and has full span m. The required engagement e comes from the mating strength and retention design. Confirm all dimensions from the same drawing case. Convert other head datums first.

* Full threads occupy [L − c − b, L − c] and [G + a, G + a + m]. The overlap is the positive part of the smaller end less the larger start. Compare that overlap with e. Keep the external run-out ahead of the first internal thread. Projection L − G alone cannot establish engagement.
* For b and m at least e, the reference search bounds are max(G + a + e, b) + c ≤ L ≤ G + a + b + c. These follow from reach, a non-negative external start and the run-out constraint. When the first obstruction is at depth H from mating entry, also require L < G + H. Leave practical clearance. Re-evaluate if b changes with the catalogue length. Verify nut projection, locking feature, chamfers, fillets, actual start of interference and tolerance extremes separately. An equality is a geometric limit. See [NASA-STD-5020B, §§4.7.4–5](https://standards.nasa.gov/system/files/tmp/2025%20-01-05%20NASA-STD-5020B%20Final%20-Revalidated.pdf#page=42) for complete engagement, run-out and blind holes. This is a design reference for PEAR.
* At the applicable fit extremes the coaxial radial clearance is half the hole diameter minus half the maximum passing diameter. Subtract the radial error budget separately. For a supported annulus with effective outer and inner diameters D and I, area is π(D² − I²)/4 in mm². The mean pressure per kN is 1,000 divided by that area in MPa/kN. Use the section 2 bearing diameter only if it represents actual support. Interrupted, flexible or overhanging seats require a separate footprint check.
* Proof reference in N = tensile stress area in mm² × applicable proof stress in MPa. Keep supplier proof and nominal calculation separate. Resolve differences against the actual standard and certificate. [Bossard, proof loads, p. 3](https://www.bossard.com/global-en/-/media/bossard-group/website/documents/technical-resources/en/f-004-en.pdf#page=3) illustrates the ISO 898-1 relation for the stated classes. Check the applicable evidence separately for stainless or reduced-loadability parts.

**Procurement limit for torque scatter.** With nominal diameter d in mm and stack nut factor K, effective torque per kN = Kd in N·m/kN. K incorporates the assembly condition and is not a thread friction coefficient. Study 15 already supplies the permitted positive initial preload interval Fmin to Fmax. For fractional tool error u, positive torque width requires Kmax/Kmin < (Fmax/Fmin)(1 − u)/(1 + u). This is the direct rearrangement of the two torque bounds. A ratio alone cannot set torque. Use a consistent effective-torque basis after accounting for any running component and its uncertainty once. Check both ends and all simultaneous loads. Keep the flat gasket torque analysis deferred as in Study 19.

[NASA Lewis, Fastener Torque, p. 159](https://ntrs.nasa.gov/api/citations/20110016427/downloads/20110016427.pdf#page=159) gives the K relation. [ISO 16047 scope](https://www.iso.org/standard/27788.html) describes torque/clamp testing and excludes additional self-locking features. [Complex tribology of bolted assembly, Tribology International 194 (2024), 109382](https://doi.org/10.1016/j.triboint.2024.109382), abstract, reports an effect of lubrication on clamping force under the study conditions. No coefficients have been transferred to PEAR.

**For later FEA.** Map each physical fastener once. Carry the bearing annulus, effective axial compliance, preload bounds and loss cases to the assembly model. Compare tension per fastener, contact resultants, local seal opening at both ends and retained force after temperature change. Check tightening repeatability and leakage independently on the bench. This preparation contains no simulation, hardware selection or installation setting.

## Static seal specification · Study 19

In **Valves → Port duty → Joint → Static seal**, select the cap or rod end. This is the stationary cylinder-to-faceplate interface. The rod gland, moving plunger seals and valve fittings have separate load paths. Record one construction per end for the active build. **Both faces · CSV** includes the active inputs and per-face force references in the existing seal row. **Download study** retains both sets of inputs for later changes. Blank values mean unknown. No project dimensions, service stresses or ratings have been adopted here.

* **Axial O-ring against stops.** Match the compound, hardness and section to compression data at the assembly squeeze, temperature and tolerance in question. In mm, the reference length is π × (groove OD − groove width), reusing Study 16's rectangular concentric groove centreline. Section 5 supplies the entered OD and maximum width. One dimensional case cannot establish a worst case. Enter an assembly line force in N/mm. Its product with that length is the estimated ring force at closure in N. Use the same length basis as the source or adjust the source first. Check squeeze, fill, pressure direction and local movement separately. The seal force does not cap the load carried by the stops. [Parker O-Ring Handbook, §3.8](https://www.parker.com/literature/O-Ring%20Division%20Literature/ORD%205700%20Parker_O-Ring_Handbook.pdf#page=55) describes compression force per length and its dependence on compound, section and squeeze.
* **In service.** Seal uniformity supplies the named event and its net additional ring reaction in N/mm. Use the measured or justified reaction at that event, excluding pressure already applied. Its product with the reference length gives one reaction in the face balance. It is neither a minimum sealing force nor a second load to apply. Preserve the source and any uncertainty. Use separate records for separate events.
* **Flat gasket.** Supply one effective loaded area in mm² and manufacturer stresses in MPa on that same area basis. Multiply each by that area to obtain the minimum seating force, maximum assembly force and minimum retained service force in N. See [Teadit, Industrial Gaskets, chapter 2, p. 23](https://teadit.com/wp-content/uploads/2021/08/Livro-Industrial-Gaskets-5.pdf#page=23) for the three distinct limits. Match thickness, loading history, temperature and leakage criterion. If the effective area changes or there are parallel stops, model the contact separately. The assembly ceiling applies to gasket load only. The ring contact, ring-based bending and held-stack comparisons are excluded on this route.

**Fastener handover.** Reconcile both faces with the same physical tie tensions for shared hardware. Include pressure, valve reactions, local reserve, hardware and plate limits, load changes and uncertainty once. Establish the governing residual clamp per bolt for section 6 independently. No automatic division by the bolt count or transfer of whole-face forces into torque. Retain the existing fastener and valve records unless their interfaces change. Gasket torque needs an appropriate load-sharing model. The seal choice remains open until the assembly is checked.

**Future check.** At both ends record the local gap or contact stress at each bolt, between bolts and beside valve recesses. Compare to the matching seal limits in the relevant state. Keep the bench leakage criterion, detection floor and observation duration together. No solver or bench results are included.

## Faceplate joint · preparation for Studies 18–19

Open **Valves → Port duty → Joint**. Keep the existing port geometry and the drawing/load record in section 1. Record the same hardware reference on both faces for a through-tie. Six and eight are open layouts. No component, torque or layout has been selected.

| Decision | Use the current model | Carry forward |
|---|---|---|
| Fasteners | Sections 2–3. Record the part number, grade, finish, diameter, length, mating stack and ratings. Check count, grip, pitch circle and valve access. | An orderable stack, hole pattern and allowable load per bolt in N. |
| Static seal | Section 4 records the part and evidence for each construction. For an O-ring use the gland in section 5 and the compression curve. For a gasket use the effective area and three applicable stresses in section 4. | A sealing face, permissible compression and retained clamp demand for each end. |
| Tightening torque | For the ring route, section 6 reuses Study 15. Establish the supported lower and upper preload for each bolt, including both faces and the joint limits. Allow for friction, tool variation and preload change. | A common effective range in N·m for shared hardware, if it exists. The eventual setting needs confirmation on the actual stack. |

The face worksheet does not automatically reconcile the two ends or convert a gasket stress into a torque. Never enter a whole seal reaction as a per-bolt requirement. **Both faces · CSV** exports one three-row brief with the references entered for this build. The final decision is left open. Retain the complete model with **Download study**. The first column links in the viewer open the existing fields. A change to the seal reopens the gland or seating face and clamp demand. A fastener change reopens the fit and torque conversion. Either can affect the permitted range. Preserve unaffected inputs.

Reference methods only · [Parker, O-Ring Handbook §3.8](https://www.parker.com/literature/O-Ring%20Division%20Literature/ORD%205700%20Parker_O-Ring_Handbook.pdf#page=55), [Garlock, non-metallic gasket assembly stress](https://www.garlock.com/sites/default/files/documents/en/Gasket%20Assembly%20Stress%20Non-metallic%20-%20Jan%202017.pdf), [NASA RP-1228, fastener torque](https://ntrs.nasa.gov/api/citations/19900009424/downloads/19900009424.pdf#page=21). No catalogue limits have been adopted.

## Cylinder, seal alignment and FEA · Study 18 reference for later use

**23 December 2026 · S09 and S10 remain open.** The existing free-tube and stack examples are retained for later verification. The tension, contact and drag comparisons below are proposed work. Collect the inputs above first.

Use **Valves → Port duty → Cylinder & FEA → Worked example**. The chart and held-load table are analytical. The stack uses bore, tube OD, pressure diameter, static groove OD and width, and axial ceiling from Joint. Each face record is a separate symmetric trial. The rod-side record does not introduce differential piston loading. Use separate load balances for the real chambers. The last table always shows the reference open tube, independent of edits. The two-station fields use actual loaded diameters. Save each event separately and preserve raw measurements. The example changes neither eligibility nor CAD.

### 18A · Free tube first

The assembly has enough coupled unknowns that a plausible overall displacement can conceal an incorrect pressure sign. Verify one action at a time. Use the [Abaqus deck generator](valves/fea18.py) with mm, MPa and N. The four linear benchmarks start stress-free at 20 °C. Inner radius a = 38 mm, outer radius b = 48 mm and length L = 100 mm are illustrative. Use a homogeneous isotropic elastic solid, E = 3,000 MPa, Poisson ratio ν = 0.35, expansion α = 70 × 10⁻⁶/K. The reference length is independent of the final stroke. The 76 mm case is not a closed seal selection from Study 14. Replace its steel expansion proxy when assessing acrylic.

For a uniform bore pressure p with zero outside gauge pressure and net compressive end load C, set A = π(b² − a²), K = p a²/(b² − a²), B = Kb². At radius r the stress components in MPa are σr = K − B/r², σθ = K + B/r² and σz = −C/A. Force balance recovers σr(a) = −p, σr(b) = 0 and the net compression C. With temperature change Δθ in K, isotropic elasticity gives

* u(r) = r[(σθ − ν(σr + σz))/E + αΔθ] and ΔID = 2u(a).
* ΔL = L[(σz − 2νK)/E + αΔθ]. Compression expands a radially free bore for positive ν.
* These cases omit pressure end thrust. A uses C = 3,000 N alone. P uses p = 0.040 MPa alone. T uses Δθ = 17 K alone. X combines the three. The bore changes are +9.845, +4.771, +90.440 and +105.056 µm respectively. Check X = A + P + T before using an assembly.

[Elastic cylinder method](https://solidmechanics.org/Text/Chapter4_1/Chapter4_1.php) §4.1.9 permits a prescribed axial force. [Röhm 211-1](https://www.plexiglas.de/files/plexiglas-content/pdf/technische-informationen/211-1-PLEXIGLAS-GS-XT-EN.pdf#page=4), pp. 4–5, gives 3,300 MPa short-term modulus, ν = 0.37 and α = 70 × 10⁻⁶/K over 0–50 °C for listed GS/XT grades. The round benchmark values are assumptions. Measure the conditioned stock at the intended temperature, rate and dwell.

Use CAX4 with 4 × 40, 8 × 80 and 16 × 160 elements. Only axial motion on BASE is fixed. Check bore and outer U1 at mid-length, end U2, sum of ring RF2 once, and S11/S22/S33 at actual Gauss radii. See [Abaqus element conventions](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEELMRefMap/simaelm-r-axisymelem.htm). The [checker](valves/fea18_review.py) reviews signed errors against each mesh's corresponding exact solution. Proposed fine limits are the greater of 1% or 0.005 µm for displacement, 0.1% or 0.1 N for reaction and 3% or 0.0005 MPa for stress. These resolution targets distinguish the small P contribution and zero channels. Require the last residual change within half the limit and no error growth above that band. Check superposition per channel within one tenth of the largest tolerance at each mesh. A numerical check cannot set a physical tolerance. No Abaqus solve, input data check or live ODB extraction has been run here.

### 15B, 16C, 17D and 18E · Couple both heads

Use a separate [held-stack calculation](valves/stack18.js). Its contour of equal pressure extends to effective diameter Dₛ. Use a hypothetical closed uniform chamber without a rod, differentials or external axial reactions. At one end P = pπa² is bore thrust, H = pπDₛ²/4 is the wet head resultant. Let T be total through-tie tension. Mid-wall compression C = T − P. The solid face reaction including the ring is Q = T − H. Fluid on the interface annulus supplies H − P to the barrel. At 40 kPa and Dₛ = 90 mm these resultants are 181.46 and 254.47 N. Cutting the free body at the wrong plane changes the result by 73.01 N. Avoid summing the two opposed ends. Actual pressure penetration and nonuniform loads govern the final free bodies.

From a seated cold preload T₀, assume constant stiffness, thermal expansion of both heads, negligible axial shortening of the heads and equal tie force. Use wall compliance s = L/(EA), effective tie compliance bₜ = (L + h)/(n Eₜ Aₜ) + s_add in mm/N. Here h is the total plate grip, Aₜ per tie, and s_add represents the whole tie group. Multiply µm/kN by 10⁻⁶. Prescribed set d in mm is common shortening outside the elastic calculation. With uniform Δθ the free growth mismatch is g = [αL + αₕ h − αₜ(L + h)]Δθ.

Equate incremental tie extension bₜ(T − T₀) to g − d − s(T − T₀ − P) − 2νsP. The last term accounts for axial Poisson contraction under bore pressure. Hence **T − T₀ = [g − d + (1 − 2ν)sP]/(s + bₜ)**. Do not apply a separate load fraction to the same pressure. Measured in-service bolt forces supersede this compatibility estimate. [NASA/TM-20250005284, Appendix E](https://ntrs.nasa.gov/api/citations/20250005284/downloads/TM-20250005284_final_06042025.pdf?attachment=true#page=65) gives the thermal mismatch principle. The annular pressure and Poisson terms above follow from the stated PEAR free body.

Use the Study 16 land area Aₗ, second moment Iₗ and outer radius R. With resultant moment M in N mm, the model requires T > H + F_ring + Aₗ R |M|/Iₗ and T < n times the assumed per-tie ceiling. For each load state subtract its tension change from both limits. Intersect the resulting intervals for one T₀. These are diagnostic strict inequalities. No load factors, scatter or assembly torque are inferred. Stop using the seated response when contact is lost. Later rows are independent trials, not a post-lift history.

* Sensitivity only. Use T₀ = 3,000 N, ring reaction 2,400 N per end, M = 1.2 N m at every screening row, and ceiling 900 N per tie. The effective pressure diameter, ring and ceiling are carried from Studies 15–16. Grip h = 16 mm represents two 8 mm plates from Study 17. Assume Eₜ = 200 GPa, Aₜ = 14 mm² and αₕ/αₜ = 23/12 µm/(m K). These describe no selected fastener. A 17 K rise gives 101.59 µm mismatch.
* At 40 kPa, before set, the trial warm tensions are 1,386 and 1,105 N per tie for six and eight. Every original preload interval is empty. Cool under pressure with an assumed 10 µm set. For eight ties, the linear land reserve is −247 N, invalidating full contact. This is a sensitivity, not a lifetime prediction.
* With 20 µm/kN of extra aggregate compliance, the eight-tie mean is 716 N warm and the cold land reserve is only 37 N after set. At 3,000 N the model admits this case under ideal equality. A change of 37 N in required ring reaction would exhaust that reserve. A spring element per tie in parallel would each need 160 µm/kN for the same added aggregate compliance with eight. Verify travel, load range, temperature response, fatigue and preload variation before selecting any solution.

In the full 3D analysis include all ties, valve recesses, both lands and seals, hose reactions, rod gland and actual supports. Preserve independent chamber pressures. Use a minimal rigid-body datum before adding the measured mount constraints. [Abaqus bolt load procedure](https://docs.software.vt.edu/abaqusv2026/English/SIMACAECAERefMap/simacae-c-advboltloadsunderstand.htm) allows holding the tightening adjustment after seating. Do this so the force can change. Include pressure only on actual wetted surfaces. Reconcile wall cuts, each end and every support. Do not duplicate a seal or pressure resultant already created by contact or traction.

Revisit Study 16 imbalance at equal total tension, then the Study 17 six/eight, boss and thicker alternatives. Compare pitch means only under the same strip assumptions. In the assembly measure relative gland opening, land area, bore form and local bending. Keep the signed Study 16 limits provisional. Refine three meshes at holes, fillets, glands and contact bands, and independently refine load increments, contact enforcement and angular sampling. Use finite-area reactions and stresses away from singular ideal corners. Only compare options when their separation exceeds combined input and numerical uncertainty.

### 18F–H · Time, alignment and drag

[PMMA creep study](https://doi.org/10.1016/j.polymertesting.2019.01.016), abstract and publisher excerpts, reports nonlinear behaviour at 30, 40 and 50 °C. No transferable wet-compression coefficient was established. Measure creep at constant compressive load and relaxation at held displacement on separate conditioned coupons. Replace prescribed set by a calibrated time law for the same mechanism. Check thermal gradients, return after cooling, bore form, seal force and remaining tension on independent assemblies.

At each stroke endpoint, midstroke and reversal, register both ring planes in the loaded barrel. The handler uses first-order gap bounds h = (D_loaded − D_root)/2 ± (offset + residual radial bound). Effective squeeze is 1 − h/c for conditioned installed section c. Check the independent land gap and extrusion limit. With station offsets in µm and spacing in mm the magnitude of their vector difference divided by spacing approximates relative slope in mrad. This combines plunger attitude and bore centreline change. Measure rod and bore centrelines separately for diagnosis.

For exported FEA rays use [bore18.py](valves/bore18.py). Intersect deformed surfaces from a common plunger centre at each angle. Use separate bore-centred radii for form. The opposed sum can miss odd lobes, so retain the radial span. Do not add translation or free expansion to a measured total. Review 72, 144 and 288 samples and refine near the valves and bolts. Gaps between probes remain unresolved without a bound. The separate [O-ring friction experiment](https://pmc.ncbi.nlm.nih.gov/articles/PMC11123291/) Fig. 7 motivates independent breakaway tests at matched squeeze and dwell. Its rod data do not establish PEAR drag. Subtract signed pressure, inertia and fixture loads from measured axial force. Use steady sliding and incipient motion separately and transfer contact drag to S07 once. Observe leakage directly with a stated detection limit.

The [handover builder](valves/fea18_pack.py) creates the deck set, blank result templates, portable checker, optional ODB extractor, worked stack table and milestone register. Validate the solver separately from the physical rig. Retain raw files, warnings, independent test conditions and measurement uncertainty.


## Plate bending · Study 17

**21 December 2026 · S09 remains open.** Carry the 0° six-bolt layout as a control and the 0° eight-bolt layout as the first alternative to check on the same stock. Study 15 found no common six-bolt tightening setting at its assumed 300 mmHg goal. Study 16 resolved rigid support pressure and signed gland movement. This calculation asks how much the spacing, valve cut and plate section change local flexibility. The equal-load comparison does not approve preload, torque, plate thickness, holes or a pressure rating. Retain §2.53.7 F2.640–642 as the separate load and contact checks. No rolling equation numbers change.

### How to use the comparison

Open **Valves → Port duty → Plate bending → Worked example**. Each end has a separate drawing record. **Return to my data** restores the selected build. Use **Joint inputs** for bore and tube OD, plate OD, bolt hole and pitch circle, starting angle, elastic modulus and Poisson ratio, groove OD and width. Enter the actual valve passage, counterbore, boss and stock dimensions in **Plate bending**. Installed service envelopes cannot establish machined diameters. Angles start on +x, increasing anticlockwise in each exterior view. Reconcile opposite faces in **Seal uniformity**. Each alternative keeps its starting angle when changing count. For a physical tie at cap angle θ the corresponding rod-end angle is 180° − θ. Re-enter the new pitch and both local orientations before using any two-face margin.

**Results · CSV** exports inputs, all pitch results, sections and angular comparisons for this face. **Download study** stores both faces and the selected view. Example values stay separate. Keep raw measurements, uncertainty and the drawing revision externally. The handler compares one pair of identical opposed valves per face. With unequal cuts, different radii, non-opposed ports or a rod gland crossing the strip, replace this geometry before using its results.

### Trial dimensions and model boundary

| Quantity | Value and basis |
| --- | --- |
| Plate, barrel and bolts | Study 16 p. 1, all mm. Ø124 plate, Ø76/96 barrel, Ø110 pitch circle, Ø5.5 holes. Nominal screw start 0°. The plate extends 7 mm outside the bolt axis. |
| Groove and strip | Study 15 and 16 radii 40.25–45 mm. Assume 2.64 mm groove cut independently of the closed height. Straighten each pitch at r = 42.625 mm. Compare an assumed coupled strip r = 12–52 mm with an isolated band at 38–48 mm. |
| Port features | Study 16 axes at radius 26 mm and 30°/210°. Assume Ø16 through and Ø22 recess depth 3 mm. The Ø22 service circle alone gives no machining dimension. Add an optional integral Ø28 ring 2 mm above the dry face and outside the recess. |
| Stock and material | Assume 8 mm gross stock or 10 mm with the same cuts. For the thicker plate the recess floor moves out by 2 mm from the wet datum. The boss keeps the original floor. Study 15 used a separate 4 mm net disc. E = 70,000 MPa and ν = 0.30 are illustrative. No alloy or temper selected. |
| Loading | Uniform transverse q = 1 N/mm at the same radius over all pitches. Its integral around the circle is 267.82 N for both counts. This reference isolates flexibility. It does not represent pressure, loaded bolts, line reaction or their sum. |

[Section calculation](valves/section17.js) · For each ray, let δ be the angular distance to the nearer port centre. For valve centre radius rᵥ and feature radius a, chord width is 2√(a² − rᵥ² sin²δ) when the ray intersects the circle, otherwise zero. The features must fit inside the strip. Partition solid material into rectangles with radial widths bⱼ, thicknesses hⱼ and centroid heights zⱼ from the wet face. The recess annulus excludes the through-hole and the boss excludes the recess. The groove removes material from the opposite surface.

* A = Σ bⱼ hⱼ in mm² and z̄ = Σ bⱼ hⱼ zⱼ / A in mm.
* I = Σ bⱼ hⱼ [hⱼ²/12 + (zⱼ − z̄)²] in mm⁴. Z = I / max(z̄ − z_min, z_max − z̄) in mm³.
* The port section acts as if the separated ligaments share curvature. At a common moment, nominal extreme stress magnitude is |M|/Z. No local stress concentration, fatigue allowance or load redistribution is included.

### Pitch calculation

[Flexibility calculation](valves/flex17.js) · Let n be the hole count and L = 2πr/n in mm. A straight strip between screw angles is an idealisation of load transfer. Its width can be comparable with L and its end conditions are uncertain. It is neither a two-dimensional plate solution nor a bound on the real assembly. Compare free and fully restrained section rotations, with zero end translation in both. Let x run from 0 to L, u = x/L, and a and b be signed end moments in N mm.

1. Equilibrium gives M = qx(L − x)/2 + a(1 − u) + bu and V = q(L/2 − x) + (b − a)/L. The two vertical reactions sum to qL.
2. For isotropic material use G = E/[2(1 + ν)] in MPa. Use shear factor κ = 5/6 as a rectangular-section sensitivity assumption. Integrate twice the complementary energy J = ∫[M²/(EI) + V²/(κGA)] dx in N mm. The factor is uncalibrated for the drilled section.
3. Free rotations give a = b = 0. For restrained rotations solve ∂J/∂a = ∂J/∂b = 0. In a linear elastic strip, twice the stored energy equals q times the integral of transverse movement. Therefore the pitch mean is J/(qL) mm. Compare the largest mean over all pitches separately for each restraint. The mean cannot locate or bound the largest local gap.
4. Split integration at feature tangencies and use a cosine map with Gauss–Legendre quadrature. For uniform A and I, the means reduce to qL⁴/(120EI) or qL⁴/(720EI), respectively, plus qL²/(12κGA) in both. The shear term accounts for about 45% of the example restrained eight-bolt recessed result. A fourth-power spacing rule alone misses this contribution.
5. To match the eight-bolt recessed reference, bisect the six-bolt stock interval from t to 2t. Hold the cut depths, radii and starting angle constant. Each radial section gains material as t increases, hence its area and centroidal I cannot decrease. Minimise over the same end moment fields. The largest mean cannot increase. Report a match only within this interval. It is a model equivalence, with no strength or sealing criterion applied.

### Implications and follow-up

Eight bolts on 8 mm stock reduce this metric by 54.6–66.5% relative to six recessed bolts. Six bolts on 10 mm stock give 40.9–48.2% reduction. The added boss gives 20.8–25.3%. These ranges compare two idealisations, without probabilistic meaning. At the port the boss increases I from 800 to 1,091 mm⁴ while Z falls from 196.5 to 190.7 mm³. Verify the fillet and hose moment before relying on reinforcement. For six bolts, rotating from 0° to 30° changes the free result from 0.541 to 0.365 µm but raises the restrained result from 0.0903 to 0.0930 µm. The Study 16 two-face tool reserve falls from 14.99 to 9.00 mm. Retain 0° pending measured restraint.

The narrow control retains only the groove and excludes all valve features, including any boss material over the band. Its six-bolt means are about 3–4 times the wider recessed strip. The direct groove band is untouched by the assumed recess. Sensitivity to effective width and end rotation prevents an absolute opening prediction. Both models omit radial plate action over the 12.375 mm bolt-to-seal radius offset, the 7 mm overhang, bolt bearing, twist, contact redistribution, actual port fitting loads, barrel creep and the moving rod seal. Do not add the strip mean to the Study 15 disc centre displacement or apply it against the Study 16 signed gap limits.

**Review trigger.** Confirm boss, tool and valve installation depths including thread engagement and the rod gland. Test representative six- and eight-hole plates at matched measured total retained tension, only within an approved common load range. Keep stock, material, ring, barrel, hose support and fluid history fixed. Map relative gland height and outer edge movement at bolt angles, midpoints, both valve axes and recess boundaries. Record bolt tensions and per-face differential pressure synchronously. Repeat after disassembly, soak and cycling. Use a calibration assembly for support identification, then reserve independent plates and loading cases for validation. Revisit width assumptions if the measured order changes or a local opening occurs. A zero visible leak check and quantified detection limit remain separate.

### Evidence and numerical verification

* [Dym, complementary energy, Eqs. 27–29](https://pages.hmc.edu/dym/18-JAM2010CastiglianoExtended.pdf#page=3) supplies the beam equilibrium and shear/bending terms. [Michigan State, p. 5](https://www.egr.msu.edu/classes/me471/thompson/handout/class09_2005S_Castigliano.pdf#page=5) gives the rectangular shear term. These do not determine an effective width for a valve plate.
* [Abid & Nash, §6.2.2, Fig. 6](https://doi.org/10.1016/j.ijpvp.2003.11.012) show reduced bore-edge opening with greater thickness on three metal flange profiles. Axisymmetry excludes discrete bolt effects. [Huang & Liu, Table 2](https://www.yijunliu.com/Publications/2013/Plate_Bending_Fast_Multipole_BEM.pdf#page=9) compare perforated-plate stiffness. Their square plate results supply no PEAR coefficient.
* [Kirstein et al., conclusions](https://nvlpubs.nist.gov/nistpubs/jres/70C/jresv70Cn4p227_A1b.pdf#page=18) found measurable restraint from the material outside a support circle. The point-supported intact discs differ from a clamped barrel joint.
* The independent [Python check](valves/flex_check.py) uses signed area moments and weighted least squares. The handler uses disjoint positive rectangles and two stationary equations. Compare all 70 pitches at both restraints, end moments, shear terms and exact constant-section limits. Doubling integration order from 16 to 32 changed the example means by less than 10⁻⁹ µm. This checks numerical integration only. Generate data and [Matplotlib figures](valves/flex_report.py) with the commands below.


## Seal uniformity · Study 16

**S09 remains open.** Carry six shared through-bolts and an eight-bolt alternative through the valve-led geometry study. No hole pattern, assembly torque, test pressure or product is released. This extends §2.53.7 F2.640–642 and the S08/S09 interface of §2.56.23–24. The trial geometry follows PEAR_Faceplate_Joint_15.pdf pp. 2–4. Keep the rolling equation numbers unchanged.

Open **Valves → Port duty → Seal uniformity → Worked example**. The example runs independently of the inputs at left. Cap and rod examples are separate illustrations. For a real comparison use **Joint** to define the two faces with the same pitch circle diameter (PCD), ports, service clearances and load cases. On **Seal uniformity** choose one loading event for each face and enter measured or explicitly assumed bolt forces and seal movement. Enter the run, stack revision, reference plane and uncertainty basis. Save the study before changing events. **Results · CSV** exports the current end. Preserve original measurements separately.

### The two reaction paths

* Shared external ties use six purchased fasteners through six holes in each face. An annular axial seal at each end sits between two continuous seating lands. Each face encloses its wet passages. Separate seals serve the fittings and removable rod gland. Keep bolt holes dry. Both joints must reach their stops. In a series stack the travel includes both compressions while the common axial force is transmitted through the stack. Do not add opposing thrusts or double the required seating force. Check equilibrium of both plates, barrel, ties and mounts together at each event. Include hose forces, fitting offsets and any parallel reaction paths.
* Releasing the common ties releases clamp at both ends. If independent rod-head removal must leave the cap clamped, study two independently retained flanges with six local screws per end. Demonstrate axial capture, thread strength, bearing, flange flexibility and seal access. For an acrylic option prefer metal load spreaders with a positive retention path. Check barrel end stress, creep and bore distortion. Keep highly loaded threads out of the tube in this concept.

### Shared screw locations

With x right and y up in each exterior view, a physical hole at cap angle θ reappears at 180° − θ measured from rear +x. Number anticlockwise from +x. For the six-hole trial, cap stations 1 to 6 correspond to rear 4, 3, 2, 1, 6, 5. Remap the same tie forces if continuity applies. Transform the moments independently for each face. The viewer checks common geometry and individual load snapshots. It cannot enforce equilibrium of a complete supported stack.

For n stations with pitch 360°/n, vary the start angle over one pitch. [The layout calculation](valves/clock.js) finds the largest minimum centre distance minus service radii and required gap across both exterior views. It splits each envelope at alignment and half-pitch, then checks endpoints and crossings of rising and falling minima. The larger tool diameter is applied on both ends. Recheck any other occupied depth, neighbouring hardware, hole webs and extraction path. Re-enter candidate geometry under **Joint** to check loads. The comparison table leaves the active drawing unchanged.

| Holes per face | Step | Cap and rear starts | Arc at groove centre (mm) | Minimum tool reserve (mm) |
| --- | --- | --- | --- | --- |
| 4 | 90° | 0° | 66.96 | 14.99 |
| 6 | 60° | 0° | 44.64 | 14.99 |
| 8 | 45° | 0° | 33.48 | 10.63 |

Illustrative Ø110 mm PCD, two local valve envelopes Ø22 mm at r = 26 mm and 30°, 210° on each end, Ø16 mm tool and 1 mm required gap. The tool covers radii 47–63 mm at its extremes. It needs 1 mm free overhang on either side of the 48–62 mm annulus at tool depth. The six-hole layout puts a valve at each of two midspans. Target both recesses during local measurements. Four offers the same clearance with a longer arc. Eight reduces the arc by 25% relative to six. Arc is a spacing measure, not the unsupported span of a beam.

### One face at one event

Use N, mm, MPa and external moments in N m. The positive z axis is outward. Assume plane seating on concentric, unbroken annuli of equal normal stiffness per unit area. A uniform axial ring reaction acts at the centre in resultant. Let λ be its additional force per unit length, with hydraulic thrust already counted excluded. Determine λ for the actual section, compound, squeeze, temperature, fluid and dwell. The example transfers the Study 15 placeholder 2,400 N to this role solely for sensitivity. Pressure penetration and non-uniform ring reactions may require a different free body.

For inner and outer radii a, b summed over both bands, area A = π Σ(b² − a²) and diametral second moment I = π Σ(b⁴ − a⁴)/4. Here the bands are 38–40.25 and 45–48 mm. Set R = 48 mm. Approximate ring length by πDₘ for mean groove diameter Dₘ = 90 − 4.75 = 85.25 mm. Use measured loaded tensions Bᵢ and locations xᵢ, yᵢ from this face, outward force F (pressure plus external axial) and right-handed moments Mₓ, Mᵧ.

* Remaining land force N = ΣBᵢ − F − λπDₘ.
* First moments X = ΣxᵢBᵢ + 1000Mᵧ and Y = ΣyᵢBᵢ − 1000Mₓ, both in N mm.
* Integrating a plane pressure over concentric bands gives constant term N/A and gradients X/I and Y/I. At the outer radius p(θ) = N/A + R(X cos θ + Y sin θ)/I. The lowest value across both lands is N/A − R√(X² + Y²)/I.
* Equal tension gives a zero-reserve sum F + λπDₘ + 1000AR√(Mₓ² + Mᵧ²)/I. This is an in-service boundary. Initial preload needs the separate loss and load-sharing assessment in Study 15. Avoid applying those changes twice.

At 300 mmHg local differential, Ø90 mm effective diameter, Mₓ = 1.2 N m and Mᵧ = 0 with no additional axial load, the cap just reaches zero reserve at 2,714.45 N. An extra 1 N/mm in ring demand raises the threshold by 267.82 N. With six bolts at 500 N each, reduce bolts 2 and 3 by d and raise bolts 5 and 6 by d. The minimum reaches zero at 90° when d ≈ 30 N. The rigid reference breaks down below zero. Actual contact then redistributes. Even positive results miss local distortion from bolt spacing, recesses, prying and alternating loads whose first moments cancel.

[The contact model](valves/contact.js) also accepts an independent absolute tension error U per bolt. At each angle subtract U Σ|1/A + R(xᵢ cos θ + yᵢ sin θ)/I| from p(θ). Between coefficient zeros this lower limit is a constant plus one sinusoid. Test arc endpoints and its stationary minimum. At d = 25 N, ±5 N per bolt changes the lower reference from +0.0331 to −0.0072 MPa. This is a worst-case box over tension alone. Vary pressure, line force, dimensions and moments separately. A blank error leaves that bound open.

### Seal motion and validation

Record the signed relative change w in local gland height at the seal radius in µm from the Study 15 seated datum. Positive opens. Use one angle in degrees and w per line. Begin at all bolts and all midpoints, then add readings near valve recesses, bosses and any transition in support. Repeat independently at each end. A strain or displacement proxy needs a calibrated transfer to gland height. Reconstruct local squeeze as 1 − (h + w/1000)/c with reference height h and conditioned section c in mm. Check actual free volume too.

[The motion calculation](valves/sealmap.js) compares sampled bounds with the two signed movement limits. With simultaneous error bound Uₘ in µm, independently justified maximum slope L in µm/degree and largest angular gap g including wraparound, inflate both ends of the observed range by Uₘ + Lg/2. Every point is within g/2 of a station. The separate peak-to-peak limit is a design input. Without L, the spaces between samples stay unresolved. The synthetic readings in the viewer are independent of the tension example.

Verify staged tightening on a representative unpressurised stack, then measure retained loads, bore form, rod alignment, gland movement and leakage at approved conditions. Compare after fluid conditioning, hot dwell, cycling, valve and hose loads and reassembly. Identify each path independently. Preserve detection thresholds, durations, raw traces and uncertainty. The pump PDS p. 3 calls for zero visible leakage. Use independent assemblies for validation. A rigid calculation alone cannot establish leakage, physiological performance or clinical validity.

[Static seal guidance, p. 14-33](https://ntrs.nasa.gov/api/citations/20110016427/downloads/20110016427.pdf#page=226) links groove depth and bolt spacing to sealing. [Trelleborg, Fig. 21](https://www.trelleborg.com/seals/-/media/tss-media-repository/tss_website/pdf-and-other-literature/catalogs/o_ring_gb_en.pdf?rev=a9721f8d62694e7ab15dfdf6e9e80304#page=54) gives compression force per length. [Jaszak et al.](https://doi.org/10.3390/ma15124354) examine bending on a gasketed pipe flange. [Grzejda and Parus](https://doi.org/10.1109/ACCESS.2021.3067956) compare tightening sequences and passes on an asymmetric joint. Their test values and tightening orders do not qualify PEAR hardware.


## Joint integrity · Study 15

**S09 remains open.** Keep six purchased through-bolts as the baseline for comparison. Confirm the seal, supports and actual torque–tension behaviour before fixing the hole pattern. Motor torque stays with S07. The procedure follows the working derivation §2.53.7, F2.640–642, and PEAR_Valve_Duty_and_Bore.pdf §2.56.23–24, p. 262. The equations below extend these checks to one end of the pump. They do not change the rolling equation numbers.

### Use the worksheet

Open **Valves → Port duty → Joint → Worked example**. Switch between the cap and rod faces. The example is separate from the left controls and all saved inputs. Choose **Return to my data** to enter your own case. The data key includes face, build, installed configuration and pump settings. Keep a saved study per drawing revision. Open study restores older files without joint records. **Results · CSV** includes the inputs, signed forces and unresolved checks for this face. **Download study** retains both faces. Neither action changes eligibility.

1. Give every pressure and load case a unique name. Enter e.g. `Load A,40,0,1.2,0` for 40 kPa gauge, zero additional outward axial force in N and simultaneous overturning moments of 1.2 and 0 N m. Positive z is outward on the face being viewed. With x right and y up, use the right-hand rule. Do not sum opposed end thrusts on common ties. Determine the equilibrium of the supports, barrel and both heads at the same instant for coupled stacks.
2. Enter worst-case dimensions. To link the two port centres, set explicit radii in Faceplates, e.g. `30,26,26,180`. Here the inlet is 30° anticlockwise from x, both radii are 26 mm, and the outlet is a further 180° round. In Joint specify the S08 depth name, extra tool gap and minimum actual ID in mm. The worksheet checks both axes against every saved layer and adds the selected layer's envelopes. Supply extra service circles as x, y, diameter, gap in mm. Check each affected depth separately. An assumed opposed layout without fixed centres cannot establish drawing clearance.
3. Enter the clamp and material information. Use zero explicitly for an established zero. Blank data stay open. Keep load and resistance factors, thermal movement, seating losses, uncertainty and tool repeatability in a traceable budget. Count each effect once. Change in pressure or support can change load sharing and seating force. Repeat with new bounds when a single set cannot span every row.

### Pressure thrust and bolt spacing

Let p be the local inside minus outside pressure in kPa, Dₛ the effective pressure diameter, dᵣ the excluded diameter and Fₑ the additional axial load. Dimensions are mm and forces N. The pressure resultant is pπ(Dₛ² − dᵣ²)/4000. This follows from the projected wetted area with reaction paths closed. Use the rod exclusion only when its thrust bypasses the plate. Include fitting reactions and eccentric loads once. Check whether pressure reaches the outboard seal contact. The cylinder ID, pressure diameter and groove OD are distinct inputs.

For n equally spaced stations at (xᵢ,yᵢ) on radius R, assign the rigid seated flange equal local axial stiffness. The signed force at each sector is

**qᵢ = (pressure resultant + Fₑ)/n + 2000(Mₓ yᵢ − Mᵧ xᵢ)/(n R²)**.

The three resultant checks are Σqᵢ = applied force, Σyᵢqᵢ = 1000Mₓ and −Σxᵢqᵢ = 1000Mᵧ for moments in N m. Neither prying nor a partially separated joint is represented. Across every sector and case let q be the largest positive demand and u the largest magnitude of compression, using zero when absent.

For clearance hole diameter h, protected OD I, plate OD O, minimum web w and pitch circle diameter B, direct geometry gives

**max[I + h + 2w, (h + w)/sin(π/n)] ≤ B ≤ O − h − 2w**.

The [pattern model](valves/pattern.js) also checks tool-to-port separation. For service in a confined annulus compare tool radius with both radial clearances. A free overhang is possible at an exposed depth. Inspect counterbores, recessed heads, washers, opposite-end nuts, valve withdrawal and actual tool profiles before deciding.

### Why a preload range can give no torque setting

Take the residual seat demand S, initial preload F, allowable axial load A, maximum load loss L and gain G in N per bolt. The fraction C of an outward sector load added to bolt tension includes the load introduction path and stiffness. Require C between Cₗ and Cₕ. A representative lower bound of zero gives no credit for load sharing when checking loss of clamp. From the still-seated linear model,

- Fmin = L + max[S + (1 − Cₗ)q, Cₕu]. Check for positive bolt tension under compression.
- Fmax = A − G − Cₕq. Check bearing, shear, transverse slip, thread pull-out, torsion at installation, bending and fatigue independently.
- With effective torque T = KFd/1000 in N m, nominal thread diameter d in mm, nut factor K and fractional torque error e, the common setting must be above Kmax d Fmin / [1000(1 − e)] and below Kmin d Fmax / [1000(1 + e)]. Intersect all cases. An equality gives no working margin. Account separately for prevailing torque and its uncertainty.

For the worked example at 300 mmHg the 90 mm pressure diameter gives 254.45 N cap thrust. The signed 1.2 N m moment raises peak demand from 42.41 to 48.71 N. A 528.71–845.39 N initial preload range survives. At K = 0.15–0.22 and ±5% effective torque scatter the lower setting exceeds the upper by 8.34 mN m. The critical Kmax/Kmin ratio is 1.4467 against the assumed 1.4667. Trial the actual stack before changing bolt count. Do not rely on more decimal places on a wrench. See [preload model](valves/clamp.js).

### Plate, tube and static seal

For a solid thin circular disc set P = |p|/1000 in MPa. Let a be continuous support radius, t net thickness, E modulus in MPa and ν Poisson ratio. For uniform differential pressure the small-deflection [disc references](valves/plate.js) give centre motion w₀ = 3Pa⁴ f / (16Et³) and peak absolute principal bending stress σ = 3P(a/t)² g / 8.

| Edge | f | g |
|---|---|---|
| Clamped | 1 − ν² | 2 |
| Simply supported | (1 − ν)(5 + ν) | max(3 + ν, 2 − 2ν) |

For given limits, required net thickness is the larger of t(w₀/wLimit)^(1/3) and t(σ/σLimit)^(1/2). Recheck small t/a and w₀/t. Neither reference establishes local deflection or strength for a drilled, bolted plate. For a long uniform barrel of OD Bₒ and ID D with zero external gauge, Lamé radial equilibrium gives bore hoop stress (p/1000)(Bₒ² + D²)/(Bₒ² − D²) MPa. Check end loads, clamping strain, non-circularity, creep, chemical exposure and suction instability separately.

Use conditioned static ring sections cMin to cMax and closed gland heights hMin to hMax. With fractional squeeze s = 1 − h/c the largest allowed local opening is cMin(1 − sMin) − hMax. Closure by squeeze is hMin − cMax(1 − sMax). For an ideal rectangular groove of minimum width W with equal ring and groove circumferences, subtract πcMax²/(4W × maximum fill fraction) from hMin for a separate closure limit. In the example this reduces the available 59 µm to 36.75 µm. Include stretch, swell, thermal changes, corner radii and tolerances in the actual occupied and available volumes. The static face seal is separate from the moving seal in Study 14.

### Verification, evidence and next decision · 21 December 2026

The [combined worksheet](valves/joint.js) uses the S08 76 mm bore trial and a separate synthetic 96 mm barrel OD, 90 mm effective pressure diameter and 124 mm plate OD. The old six circles on a 38 mm radius were access examples only. All pressure levels are sizing probes from PDS_Pump.pdf, pp. 1, 3, 5. An outlet peak cannot establish the local pressure under blockage or delayed closing. Confirm all component ratings, protection, uncertainty and approved test conditions before pressurisation. No proof pressure or installation torque follows.

Run `python3 valves/joint_report.py /tmp/pear-joint` with NumPy, Matplotlib and Node. The independent SI solution uses least-squares force equilibrium, plate curvatures and all limiting torque corners. The eight face/load comparisons include a zero-pressure check with the applied moment retained. Browser checks include the linked S08 axes, missing data, save, restore, case separation, chart and CSV. Verification is numerical only.

- [MIT 2.080J, lecture 7, equations 7.24–34](https://ocw.mit.edu/courses/2-080j-structural-mechanics-fall-2013/f8fd2ad49d100766335b4e129a8a4791_MIT2_080JF13_Lecture7.pdf#page=3) and [McPherson, Ramberg and Levy, NACA TN 848, p. 1](https://ntrs.nasa.gov/api/citations/19930084884/downloads/19930084884.pdf#page=3) provide the disc model and tests on continuously clamped plates. [Okorn et al., Metals 2021, 11, 449](https://doi.org/10.3390/met11030449) demonstrate why eccentric flange loading requires independent bending and fatigue checks.
- [NASA-STD-5020B, §4.3, §4.4.3 and appendices A.2, A.4, A.11](https://standards.nasa.gov/system/files/tmp/2025%20-01-05%20NASA-STD-5020B%20Final%20-Revalidated.pdf) informs the uncertainty model, including its limitation for sealed joints. [ISO 16047:2005](https://www.iso.org/standard/27788.html) identifies the torque/clamp test scope. Check material applicability before selecting a method. No standards compliance is claimed.
- [Parker ORD 5700, §3.7 and chart 4-3](https://www.parker.com/content/dam/Parker-com/Literature/O-Ring-Division-Literature/ORD-5700.pdf#page=98) provides starting guidance for static glands. The example uses rounded trial dimensions. [Persson, Tribology Letters 2022, 70, 31](https://doi.org/10.1007/s11249-022-01573-8) explains the dependence on contact and surface texture. Retained clamp alone cannot verify leakage.
- **Before narrowing the pattern**, collect supplier drawings, proof ratings, bearing and thread limits, finishes and the complete stack. Compare repeat torque–preload measurements before and after conditioning. Map local face opening between and beside bolts, barrel ID, rod offset, leakage and drag through the duty. Calibrate on separate assemblies from those used for validation. Return distortion to S08, drive demand to S07 and compatibility evidence to S10.


## Faceplates, seal fit and cylinder ID · Study 14

**S08 remains open.** Start at **Valves → Port duty → Faceplates → Worked example**. Switch between the four seal cases and expand the common drawing check. Return to your own data before entering dimensions. **Results · CSV** exports the working values. **Download study** preserves the inputs for the selected build and pump settings. Existing studies without a faceplate record open with empty inputs. The example cannot qualify a mechanism or change CAD. See the [12 mechanism checklists](valves/interfaces.json) alongside the [specifications](valves/specifications.json) for the measurements to collect. Preserve exclusions and keep supplier selection separate.

### Start from installed valves

Use a fixed rod OD d in mm. Work with the cap inlet and outlet (CI, CO) and the rod-side pair (RI, RO). Record the build, drawing revisions, fluid, temperature, flow and pressure test reference. Enter lower bounds for the four verified whole-pulse capacities in L/min over the full trial range. One successful pulse at one diameter is insufficient. Keep unknowns empty. The automatic hydraulic interval applies only to Mode II with unit delivery ratios. For other cases the physical checks remain available and the hydraulic question stays open.

For mean flow Q in L/min, ejection fraction of the beat s, and actual cylinder ID D in mm, let q₀ = (15/8)Q/s and e = d²/(2D² − d²). Cap and rod peak flows are q₀(1 + e) and q₀(1 − e) respectively (F2.685–686). Increasing D at fixed d reduces the cap peak and raises the rear peak. A valve can therefore set an upper ID as well as a lower one. Repeat at all relevant duties and intersect the admissible sets for the same hardware. Verify simultaneous pressure, flow and drive limits separately in S07.

### Find a single centre at every depth

Follow the rolling derivation sections 2.56.16–18, F2.695–698. Use a common datum. Enter one row per depth change in mm. For example, `Wet,bore,16,16,22,3,3,3,3,4` specifies the depth label, usable radius R, inlet and outlet occupied diameters b, central diameter g, respective centre webs w, respective edge allowances a and port-to-port gap u. Use `bore` for R = D/2. Set g and both webs to zero for an unobstructed centre. Use worst occupied diameters and smallest usable radii, counting each allowance once.

* At each port j take Lⱼ = max[(g + bⱼ)/2 + wⱼ] across obstructed depths, or zero for no central obstacle. Take Uⱼ = min[R − aⱼ − bⱼ/2] over all depths. The required pair spacing is P = max[(bᵢ + bₒ)/2 + u].
* Opposed ports fit these concentric limits exactly when each Uⱼ ≥ Lⱼ and Uᵢ + Uₒ ≥ P. Both maximum radii then witness the fit. For each port define mⱼ = max(aⱼ + bⱼ/2) across bore-limited depths and Hⱼ as the minimum upper radius elsewhere, unbounded if absent. A fixed Hⱼ below Lⱼ, or Hᵢ + Hₒ below P, cannot be corrected by increasing D.
* Otherwise D must reach the largest of 2(Lᵢ + mᵢ), 2(Lₒ + mₒ), P + mᵢ + mₒ, 2(P + mᵢ − Hₒ) and 2(P + mₒ − Hᵢ). See [radial.js](valves/radial.js).
* Add round obstacles per affected layer, for example `Site1,Outer,38,0,10,1` for name, depth, x, y, diameter and extra gap in mm. Type `none` only once absence is established. A blank keeps the question open. Enter the inlet angle anticlockwise from +x in degrees, looking at that face. For a fixed pair append inlet radius, outlet radius and included angle.
* Let p and n be the longitudinal and transverse projections of an obstacle centre onto the chosen ray. Let c be the sum of obstacle and port radii plus their gap. If |n| < c remove the open radial interval between p − √(c² − n²) and p + √(c² − n²). Intersect survivors at all depths and recheck pair distance. For opposed ports the largest surviving radii maximise their separation. [obstacles.js](valves/obstacles.js) uses bisection for clearance at the stated orientation. Verify contact, non-circular parts, installation paths, hose bends, gland support, holes and clamp distortion in CAD. Angles are user inputs.

For centred travel (F2.468) let A be minimum inside length, t maximum plunger thickness and c₁, c₂ the two end gaps including inward valve motion once. For usable fraction λ, travel is limited by the least of λ(A − t − c₁ − c₂), A − t − 2 max(c₁,c₂) and drive travel. Check the drained module bounding box including fittings and supports against PDS-PUMP-001, p. 2. A volume check alone cannot establish service access.

### Compare nominal dimensions at 37 °C

The [band data](valves/seal_bands.json) retain 30 ring sizes in four cases from `PEAR_Bore_Screen.zip`, including input hashes. For a nominal bore D₀, actual D = βD₀ ± tD, where β = 1 + 11.9 × 10⁻⁶(T − 37), T is in °C and tD is the effective bore half-tolerance in mm. Convert the actual limits to the largest (lower + tD)/β and smallest (upper − tD)/β across temperatures. Intersect each nominal seal band separately. Leave endpoints for review. Use the custom route for other bore materials, particularly acrylic, and rederive the seal fit. The supplied data assume a PEEK plunger and a 17-4 PH expansion proxy.

The archived example at 7 L/min, 40% ejection, d = 8 mm and artificial cap/rear bounds 33/32.7 L/min gives 75.047–96.775 mm actual. Study 14 adds 70 beats/min, six outer access exclusions per face and trial travel and module dimensions. At 30° the cap minimum is 48 mm and the rod face needs 72 mm. At 0° a fixed exclusion blocks the rear ports at every bore. At 30° the 76 mm trial reaches the warm and lower-offset cases only. A fourth probe at 77.85 mm reaches all four separate bands. Neither has a validated valve, tube, seal or drive.

**One drawing must cover concurrent effects.** For the added bore, an illustrative 77.769 mm land OD and 72.125 mm groove-root OD meet the four original cases at a trial 100 µm radial gap limit. The cold-start case with ±20 µm diameter limits and 15 µm offset originally omitted swell. Adding 0 and +2% free volume at every temperature gives 21.169% maximum squeeze against the trial 21% ceiling. No feasible root was found at 0.1, 0.05 or 0.025 µm grid spacing. With a 72.115 mm root, offset reduced to 10 µm alone restores a conditional interval, as do ±15 µm diameter limits alone or ±0.51 mm ring ID tolerance alone. [Trelleborg tables 34, 36–37](https://www.trelleborg.com/seals/-/media/tss-media-repository/tss_website/pdf-and-other-literature/catalogs/o_ring_gb_en.pdf?openpdf=1&rev=b94317a6373546488a1ce8275f394180%3F) do not establish availability in the required compound. Verify loaded displacement, actual form and size, thermal expansion, conditioned ring dimensions, permissible gap, friction and leakage before choosing a bore. S09 still needs the actual purchased fasteners and joint loads. S10 still needs material and compatibility evidence.

### Reproduce the comparisons

Run from this directory with Python 3.10+, NumPy and Matplotlib. The last two commands require the original extracted `PEAR_Bore_Screen.zip` directory containing `fit.py` and `pear_gland.py`. The scripts verify both source hashes. Numerical grid resolution is independent of machining capability.

    python3 valves/fit_report.py /tmp/pear-fit
    python3 valves/common_fit.py /path/to/extracted/archive
    python3 valves/fit_sensitivity.py /path/to/extracted/archive


## Shared valve load and drive torque · Study 13

**S07 stays open.** Check whether the same installed drive can support each candidate bore across all agreed duties. A larger bore can improve screw speed and increase valve force at the same time. Calculate the complete signed load before narrowing the valve or cylinder choices. Keep tightening torque with the joint verification in S09.

Open **Valves → Port duty → Drive load**. Choose **Worked example** for the independent Mode II benchmark. The left controls continue to show your own case. Return to your data before entering results. The example is never copied to the gate records.

### Two different comparisons

1. **Change bore with rod OD fixed.** With two wet faces, freeze d = bD, fluid density, effective areas, delivery ratios and the command. At the selected duty the study computes peak cap and rear flows from the common stroke. For equal constant effective areas the peak force ratio is the ratio of Ac Qc² + Ar Qr² between trial and reference. This follows from the quasi-steady quadratic loss, with both flows evaluated at the same time. Values outside the plotted ID range remain tabulated. Neither procurement sizes nor seal clearances are implied.
2. **Change the phase at one bore.** Select paired pressure measurements at each instant. Real pressure, lift, drag and electrical limits usually vary over the pulse. The independent example instead holds illustrative phase loads constant to isolate the role of acceleration. The two comparisons are separate experiments. Never scale the entire torque by the force ratio.

For Mode II at 7 L/min, 70 beats/min and 40% ejection on each beat, assume unit delivery ratios, d = 8 mm and a 12 mm/rev screw. Each ejection lasts 342.86 ms. Each hold lasts 514.29 ms. Two moves and two holds complete the mechanical period.

| Cylinder ID (mm) | Peak cap / rear flow (L/min) | Travel (mm) | Peak screw speed (rev/min) | Valve force ratio |
|---|---|---|---|---|
| 60 | 33.107 / 32.518 | 35.685 | 975.8 | 1.000 |
| 80 | 32.977 / 32.648 | 19.994 | 546.7 | 1.784 |

From F2.685–686, e = d²/(2D² − d²) for the unit case and Qc,r = (15/8)(Q/s)(1 ± e). The common factor in F2.694 cancels, leaving 1/e + 3e for each positive rod size. The implementation uses the force sum so that d = 0 is also well defined. The graph is a magnified view of small changes in peak flow. Regenerate the **Matplotlib** figure and the 401-row numeric table with **python3 valves/drive_report.py figures**. The [Python figure definitions](valves/plot_models.py) also create the offline Plotly charts. See Study 12 below for the build steps.

### Use one clock and one pressure reference

Set ID, rod ratio, lead, translating mass and optional end clearances under **Spreadsheet → Inputs**. The optional second ID changes the ratio internally to preserve the rod. Changing the main ID alone keeps the main ratio, so check the displayed rod OD. The direct-drive model assumes a level axis and rigid 1:1 conversion. It leaves other ratios open. Study 13 takes its own simultaneous pressures in kPa and drag components in N. It does not reuse the older constant mmHg pressures or sliding loss.

For travel S in m, direction σ = +1 on advance or −1 on return, duration T in s and moving fraction u, the original quintic gives

- v = σ S 30u²(1 − u)²/T in m/s.
- a = σ S 60u(1 − u)(1 − 2u)/T² in m/s².
- j = σ S 60(1 − 6u + 6u²)/T³ in m/s³.

Check u = (3 ± √3)/6, 1/2 and the actual limiting events. Use custom fractions strictly within a move. Time zero is advance onset. Return starts one beat later in II and immediately after the advance in I and III. F2.212–214 gives identical speed and opposite acceleration at the paired extrema. Pressure extrema can occur elsewhere. The centred travel residual equals inside length minus plunger thickness, twice the larger minimum gap and S, all in mm. Account separately for tolerance and load deflection.

Let Ac = πD²/4 and Ar = π(D² − d²)/4 in mm². The exposed rod sets the gauge datum. Fh = (Ac pc − Ar pr)/1000 N for kPa. Equal pressure p leaves p πd²/4000 N. Mode I sets pr = 0 under the verified vent assumption. Use the measured rear pressure in a separate model if the rear is sealed or restricted. See F2.228–232 and [Jaiswal et al., §2.2.2 Eq. 20](https://doi.org/10.1007/s11071-021-06526-9) for the pressure-area and friction balance.

| State | Hydraulic partition |
|---|---|
| I advance / return | CO / CI. Use the cap term alone. |
| II advance or III advance | CO and RI. Multiply the cap outlet drop by Ac and the rear inlet drop by Ar. |
| II return | CI and RO. Multiply the cap inlet drop by Ac and the rear outlet drop by Ar. |
| III return | The sum of RO and CI differentials is pr − pc − line contribution. Keep the cap pressure fixed for F2.330. Periodic inventory requires a defined make-up path. |
| Genuine rest | No moving-port reconstruction. Check actual isolation and pressure retention. |

The external port partition assumes confirmed forward flow. At the same instant use Fv = (Ac Δpc + Ar Δpr)/1000 N and Fbase = σ Fh − Fv. Measured chamber pressures already include port losses. Fv is reported separately and never added again. For a hydraulic force interval [Flo,Fhi], sort σFlo and σFhi, subtract Fbase and intersect with non-negative resistance. This is the shared allowance from F2.326–328 and F2.692. Each ceiling holds the other loss fixed. For transfer substitute pr = pc + line contribution + sum of drops into Fh, then invert both bounds. Recompute if pressure, acceleration or losses change. A forbidden overlap, unverified flow direction or missing transfer balance precludes a design verdict.

### From the carriage to the motor

Let k = lead/(2π) in m/rad. Moving drag inputs are magnitudes. Use measured plunger, gland and guide drag at matched speed, load, fluid, temperature and conditioning. If wet drag is available as line load λ in N/mm, use πDλ for the complete plunger contribution, with D in mm. Resolve individual rings and inter-ring pressure separately if needed. Count a measured residual or its components once. Distinguish screw, support and motor drag from sliding resistance. The instantaneous calculations follow F2.225–227, F2.510–511, F2.526–527 and F2.552–554.

- Sliding resistance Fs = σ(Fwet + Fgland + Fguide). Screw thrust F = Fh + Fs + ma in N for complete translating mass m in kg.
- Combine Jrot in kg m² with reflected inertia mk². Convert kg mm² by multiplying by 10⁻⁶. Electromagnetic torque M = kF + σMrot + Jrot a/k in N m. The carriage carries translating inertia only. Compare catalogue shaft torque only after removing motor-internal drag and rotor acceleration from electromagnetic torque.
- For positive torque constant Kt, i = M/Kt. Solve both current limits for Fh with other terms frozen. For a smooth interval, let r be the signed derivative of pressure plus mechanical loss torque in N m/s. Then di/dt = [r + (Jrot + mk²) j/k]/Kt. With angular speed ω = v/k, terminal U = Ke ω + R i + L di/dt. Enter L in mH. Omit r only if L is explicitly zero or leave voltage open. Do not differentiate a discontinuity. Preserve winding current through transitions. [Lin et al., Methods, Eqs. 15–18](https://pmc.ncbi.nlm.nih.gov/articles/PMC11532360/) support the motor equations.
- A displayed instantaneous margin is the smaller distance to either signed bound at the stated effort. A negative margin indicates a nominal conflict. Include expanded uncertainty and dynamic limits in the final envelope. Mω < 0 denotes mechanical braking. Ui < 0 denotes net electrical return at the motor terminals.
- During a **true dwell**, use breakaway magnitudes B+ and B− referred to the rod including all static losses. Static balance is possible if −B− ≤ Kt i/k − Fh ≤ B+. Strict excess in the intended direction is required to establish breakaway under this model. A brief velocity zero at reversal needs its own measurement.

### Reproducible electrical example

F2.532 gives a reference 26.68 kg mm² for the rotor, coupling body and screw. Use no extra rotating parts for this illustration. Do not add the screw as a second equivalent translating mass. The M66CE-24 data conflict. [RS 263-5995 V10751 p. 2](https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf#page=2) gives Kt = 0.090 N m/A. [McLennan M66 p. 3](https://www.mclennan.co.uk/datasheet/1455#page=3) gives 0.098 N m/A. Both give 7.8 Ω, 5 mH and 10.3 V per 1,000 rev/min. These are two hypotheses, with no inferred tolerance. Verify the actual winding and current measurement.

For the 60 mm bore, use 0.50 kg translating mass, 5 / 2 / 1 N for plunger, gland and guide drag, 0.003 N m total rotary loss and r = 0. On advance use pc / pr = 13 / 1 kPa with port drops 3 / 1 kPa. On return swap the pressures and drops. Equal external conditions give Fh = +33.979 / −33.276 N. At the early advance extremum M = 0.10933 N m. The two cases require 1.215 / 1.116 A. The main demonstration uses the RS case, illustrative ±1.5 A and ±22 V terminal bounds and 30% custom instants. The rest example takes 10 / 2 kPa, B+ = 8 N, B− = 6 N and 0.45 A. The rail example independently totals 1.1 + 0.6 + 0.5 A at 24 V for bridge, powered valves and other loads. These inputs are constructed arithmetic tests. None are ratings, a control command or evidence of performance.

PDS-PUMP-001 pp. 3, 5 E02–04/F02 and [RS PRO 175-7367](https://uk.rs-online.com/web/p/bench-power-supplies/1757367) specify one 0–30 V, 0–5 A rail, at most 150 W. At 24 V the nominal source ceiling is 120 W. Exclude lithium. Vary pulsation independently. Check the concurrent source-side currents, including valve pickup, start, hold, reversal and faults. [Maxon on PWM conversion](https://support.maxongroup.com/hc/en-us/articles/360016161594-Motor-controllers-Input-current-versus-Motor-current-Power-Conversion) explains why the bridge input can differ from motor current. Log source voltage, limiting and the [braking energy path](https://support.maxongroup.com/hc/en-us/article_attachments/360008418420). No supply absorption capability is assumed.

### Records and next measurements

**Download study** retains one set per build, pump settings and event, with common motor fields and one custom occurrence in each direction. **Events · CSV** exports descriptive outputs and their inputs. The main settings continue to determine the study key. Save before replacing a source, change of conditions or replacing a custom point. Earlier files open without a drive record. Store original traces separately. The [numerical tests](valves/drive.test.cjs) exercise load signs, pressure partition, speed, braking, zero rod, stationary balance, transmission scope and incomplete inputs. The browser tests include chart rendering, record separation and export.

Acquire matched carriage-only, gland and complete wet runs. Reweigh and update inertia between stages. Record pressure on both faces and both sides of each active port, plunger position, current, terminal voltage and rail draw on one clock. Compare first movement, first flow and steady sliding separately. Check start, both strokes, dwell, re-start and stopping, calibrated uncertainty and frequency response. Reserve independent load cases and assemblies for validation. Final S07 evidence still requires complete histories, screw speed, buckling and support limits, available torque by speed and duration, thermal duty, braking and the coupled supply checks. S08 must next intersect valve envelopes, usable seal sizes, rod clearance and tool access before fixing the bore.


## Waveform fidelity and pressure transients · Study 12

**Decision for S06.** Compare the observed waveform with its reference at the same physical plane and time origin. Separate mean, amplitude, shape, phase, peak excursion and intended reversal. A large pressure difference in a short interval may have little influence on the mean. A valve event limit needs a measured link to the affected output.

Open **Valves → Port duty → Waveforms**. The worked example and ideal timing comparison require no rig data. The example is independent of the live settings. The calculations extend F2.478–494 and preserve the Study 11 port balance. No valve is selected, no scores are assigned and the assembly, main derivation and acceptance records are unchanged.

### Record and timing contract

| Plane | Intended comparison | Scalar tracking available |
|---|---|---|
| Pump delivery OUT | External delivery, downstream of the outlet branches | Mean flow within 2% of the selected pump setpoint |
| Pump inlet IN | Declared inlet gauge tap | Non-zero mean pressure within 2% of its target |
| Systemic arterial SYS | Adopted systemic tap with local pressure and signed flow | Systolic, diastolic and time-mean pressure each within 3% of its own reference |
| Pulmonary arterial PUL | Local pressure and signed flow | Local peak and shape criteria remain open |
| Phantom inlet PH | Actual anatomical plane, including intended reversal | Local criteria remain open |
| Valve tap LOCAL | Closure, pressure minima, overshoot and reversal at a specified tap | Diagnostic only. Use Study 11 for the valve volume partition |

The pump outlet is not automatically an arterial or phantom tap. Confirm exact tubing, side branches, compliance, resistance and measuring positions. Where a pressure and flow pair is unavailable, retain the single measured channel. Never combine unrelated taps for phase.

1. Use one period T = 60,000 n/H ms where H is beats/min and n = 1 in Modes I and III, 2 in Mode II. Verify the actual period, trigger and coverage before comparison. Use advance start as zero. Correct independently calibrated instrumentation delays once. Preserve the raw acquisition and never shift each peak to fit.
2. Choose the physical plane. Use a common run ID only for matched records. Specify trace and target revisions, mounting, pressure datum and elevation, fluid, temperature, sensor calibration, timing and load. Retain original data and acquisition scripts. A same-run table displays each local comparison without inferring valve causation or a transfer law.
3. Paste elapsed ms, signed Q in L/min and gauge P in mmHg with the headers **ms,Q,Qref,P,Pref**, **ms,Q,Qref** or **ms,P,Pref**. Use comma or tab separators, decimal points, increasing common timestamps and coverage through both boundaries. Use the union of sample and reference knots if the sources differ. Preserve their time origins and interpolate only within supported ranges. A sparse record cannot exclude unsampled peaks.
4. Leave unresolved amplitude floors blank. For each channel supply a justified common upper bound on the smallest resolvable centred RMS and absolute Fourier coefficient for both traces. Explicit zero is for exact arithmetic. Enter a predeclared event window and an independent contact time in ms. Report onset or exit outside that interval as censored. Use separate records for additional closures.
5. Check validity before adopting targets. Unverified input gives descriptive results. An invalid, saturated or trip-affected trace is withheld from tracking. Keep such traces separately for fault review. Changing the run, reference or trace clears the quality and adoption selections. Recheck other retained inputs. A study keeps one record per plane, configuration and pump setting. Archive before replacing. CSV exports the active plane’s metrics. Download study retains the inputs and other planes. The per-trace limits are 50,000 samples and one million characters. The combined file limit is 8 MB.

### Compute on the original time base

For a measured signal y, target r and signed error e = y − r, denote the time mean by mean(·). On a linear segment of width h the signed area is h(e₀ + e₁)/2. Integrate the square exactly as h(e₀² + e₀e₁ + e₁²)/3. Sum, divide by T and take the square root for total RMS error E. Use each signal’s own mean to centre it. Let b = mean(e), Eac = RMS(e − b), A = RMS(y − mean(y)) and Aref the analogous reference amplitude.

- F2.479–481 give **E² = b² + Eac²**. With resolved reference amplitude, relative pulsatile error **D = Eac/Aref**. Gain g = A/Aref and zero-lag correlation ρ satisfy **D² = (g − 1)² + 2g(1 − ρ)**. Correlation alone can conceal a wrong gain. Report errors in physical units even if a normalised measure is unavailable.
- For two pulses retain both beat windows. At matching local times split their errors into half-sum and half-difference. The sum of their mean squares equals E² over the pair (F2.482). The half-difference exposes alternation lost by averaging. Peak times are from the common trigger. Tied or flat extrema have no unique time. A different peak can become dominant, so a peak-time change alone cannot establish a transit delay. Verify spacing across the next pair on the continuous record.
- F2.483 defines Yk as the average of y(t) exp(−2πikt/T). The implementation integrates the linear interpolant exactly, including non-uniform intervals. Pressure relative to flow is the argument of Pk times the complex conjugate of Qk. Use degrees wrapped into [−180, 180). Show k = n for beat rate and k = 1 separately in Mode II. Missing or unresolved coefficients suppress a phase claim. A common delay can leave this phase unchanged.
- Integrate the magnitude of negative flow, splitting at every zero crossing, using the same window for both traces (F2.484). Report measured minus reference in mL, onset, duration, peak and outside-window volume. Check the sign against uncertainty. Preserve intended reversal at the phantom. Study 11 leakage measurements remain separate.
- For pressure report local extrema and their times, and the maximum and minimum of P(t) − Pref(t) at matching instants. An observed peak already contains captured overshoot. The residual maximum can differ from the difference of two maxima. Keep the native record, signal bandwidth and maximum sample gap. Check pressure and timing convergence on a higher-bandwidth acquisition. The Python-defined Plotly figures use every interval with path simplification disabled.

**Scalar tracking and repeatability.** PDS-PUMP-001 pp. 1 and 5 and F2.478 require |error| + U ≤ L, with U the expanded uncertainty of that difference and L the allowed absolute scalar error. The worksheet reports inside when this upper bound fits, outside when |error| − U > L, otherwise inconclusive. For Mode II compare both beat extrema and the full-period mean. Use a common conservative uncertainty for like peaks or review them separately. The SYS reference extrema must actually be the adopted targets. A trace with arbitrary reference values cannot define compliance.

Enter one prespecified systolic and diastolic estimate per independent matched run. Between-run CV = 100 × sample SD / mean, using the n − 1 divisor. P06 sets 3% for each estimate. The 1.5% within-duty temporal objective is separate. Two runs permit an estimate but do not establish an adequate sample size. Choose repeats and stabilisation before testing. Do not pool adjacent beats as independent installations.

**Pressure protection is separate.** PDS p. 3 S04 and p. 5 require the worst normal and assessed fault pressures, including overshoot and uncertainty, to stay strictly below the weakest connected derated working pressure. The worksheet sets no protective values. An absolute-pressure assessment requires the measured atmospheric datum and local loss history. A normal gauge trace cannot establish a suction floor, fault protection or cavitation margin.

### Before acquiring traces

The ideal shift comparison uses the Mode I quintic delivery of F2.485–489. It is a separate single-chamber comparison at the selected beat rate even when another installed mode is selected. Let s be the fraction spent ejecting, Th = 60,000/H ms and d = |delay|/(s Th). Use the shortest shift, at most half a beat. For 0 ≤ d ≤ 1 put C(d) = (10/7)(1 − d)⁵(1 + 5d + 9d² + 5d³ + d⁴), zero beyond. Then **D² = 2[C(0) − C(d) − C(1/s − d)]/[C(0) − s]**. The second overlap accounts for the neighbouring beat. The conservative shift bound for an allocated Dlim expressed as a fraction is Th Dlim/K, K = √[120/(10 − 7s)]/s. Enter the allocation as a percentage in the viewer. No allocation is assumed.

At 70 beats/min a 5 ms rigid shift produces 5.95%, 5.01% and 4.42% relative pulsatile errors for 40%, 50% and 60% ejection. Increasing the ejection share shortens refill. The shift is an analytical perturbation of the complete delivery pulse. It is not a limit on valve closing time.

### Transfer a calibrated feature to the mechanism matrix

At one fixed event shape, compensated duty and load, let R be local valve reverse volume in mL, R₀ its baseline, a the signed baseline error of an output feature and c its signed sensitivity per mL. For allowed feature error L, expanded uncertainty U and a verified remainder bound B, require **|a + c(R − R₀)| ≤ L − U − B**. The optional calculation inverts both signs and intersects with the tested range containing R₀ (F2.493–494). A zero slope leaves either the full range or no range. Use only matched paired calibration, retain both endpoints, and verify on independent data. Intersect surviving intervals with hydraulic, drive, timing and other waveform constraints. Avoid converting phantom reversal into valve leakage or counting a shared margin twice.

### Arithmetic example and evidence

Use the worked example with 60 beats/min and one 1,000 ms period. The reference flow triangle is delayed by 20 ms, retaining the negative lobe. The independent pressure difference is a triangle of height 36 mmHg over 408–412 ms. The synthetic marker at 410 ms is for calculation only. The window is 400–500 ms. Input and reference share this table.

```csv
ms,Q,Qref,P,Pref
0,0,0,80,80
20,0,2.6,84,84
200,23.4,26,120,120
220,26,23.4,117.333333333,117.333333333
400,2.6,0,93.333333333,93.333333333
408,1.56,-0.64,92.266666667,92.266666667
410,1.3,-0.8,128,92
412,1.04,-0.96,91.733333333,91.733333333
420,0,-1.6,90.666666667,90.666666667
450,-2.4,-4,86.666666667,86.666666667
470,-4,-2.4,84,84
500,-1.6,0,80,80
520,0,0,80,80
1000,0,0,80,80
```

Both means are 5 L/min. Flow D is 20.654%. Both negative lobes contain 3.3333 mL. The window misses 0.2667 mL of the delayed return. Mean pressure error is 36 × 4/(2 × 1,000) = 0.072 mmHg. Total pressure RMS error is 36√[4/(3 × 1,000)] = 1.315 mmHg. Pressure peaks change from 120 to 128 mmHg while the largest same-time difference is 36 mmHg. With an illustrative U = 1 mmHg, the mean is inside the 3% arithmetic and the peak is outside. These synthetic records are neither a patient target nor a predicted response.

- [Alavi et al. (2022), Fig. 9 and discussion](https://doi.org/10.1371/journal.pone.0267765) compare pulse pressure at two aortic locations when the ventricular excitation changes. [Di Micco et al. (2022), §3.1, Fig. 5](https://www.mdpi.com/2306-5354/9/3/94) report delay and amplification at the distal probe of a compliant replica. Use local references and characterise the installed load.
- [Arjunon et al. (2015), Figs. 5–6](https://pmc.ncbi.nlm.nih.gov/articles/PMC4347304/) illustrate both filtered average pressure and cycle-dependent leaflet motion. [Wu et al. (1995), abstract only](https://pubmed.ncbi.nlm.nih.gov/8581200/) report mounting-dependent closure transients. Keep single-event pressure data and mounting details. No physiological or design thresholds are transferred.
- [Waveform checks](valves/fidelity.test.cjs), [pressure checks](valves/pressure.test.cjs), [combined checks](valves/waveform.test.cjs) and [interface tests](valves/smoke.js) verify the calculations and data handling. For calibration record pressure, flow, plunger position and independent valve motion on the same clock. Repeat at matched loads after remounting, then reserve unseen loads and specimens to test the proposed response. Numerical agreement does not demonstrate bench or clinical validity.

### Reproduce the plots

The [report source](valves/wave_report.py) uses Python and Matplotlib for both quantitative figures. The first plots the synthetic pressure and signed-flow samples above on their shared time axis, displaying the first 550 ms of the 1,000 ms record. The second evaluates the closed form at each integer rate from 40 to 180 beats/min for three splits. This is an analytical sensitivity curve.

[Interactive figure definitions](valves/plot_models.py) use Plotly.py for Studies 11 and 12. The standalone HTML includes the licensed Plotly.js basic 2.30.0 runtime and the Python figure specifications. When data change, [the binding](valves/plots.js) supplies the actual times and values to Plotly. Zoom for event detail, double-click to reset and use the toolbar to save a view. No external script, network or Python installation is required for the offline viewer.

For figure regeneration use Python with Matplotlib 3.10.8 and Plotly 5.20.0, the versions used for this review. From this directory run the following.

```sh
python3 valves/wave_report.py figures
python3 valves/plot_models.py
python3 valves/build.py
python3 valves/plot_models.py --check
python3 valves/build.py --check
```

The figure builder reuses the verified runtime already in the viewer. Its digest is pinned in the Python source. For a fresh copy, the distribution is plotly.js-basic-dist-min 2.30.0. Pass the extracted plotly-basic.min.js to --runtime and both its MIT licence and the [dependency notices](https://cdn.plot.ly/plotly-basic-2.30.0.min.js.LICENSE.txt) to --notices. Preserve the Python figures region during merges.

## Reverse flow, seating and stroke recovery · Study 11

**Decision for S03 and S05.** A first-contact deadline from Study 10 leaves the reverse volume unresolved. Recover it from a signed, synchronised trace. Use external outlet branches once when changing the stroke. Keep inlet performance, seating and the waveform at the phantom as separate requirements. A correct mean does not settle S06.

Open **Valves → Port duty → Reverse flow**. The **Worked example** uses an independent set of numbers. Return to the trace to edit your own case. Use **Results · CSV** for a summary and **Download study** for the underlying inputs. There is one trace record per build and pump setting. Save before replacing it. The example never changes that record. The worksheet makes no changes to geometry, net ratios, gate decisions or procurement.

### Measurement and evidence

- Record the build, component orientation, seal and preload, analogue density and temperature, hydraulic load, tap positions, probe direction, timestamps, sampling, bandwidth, delay and zero checks in a trace revision. Keep the original acquisition and processing script. Use a common density basis at every plane. Observe actual travel independently of commanded travel.
- Paste samples as comma- or tab-separated numbers. The first header is **ms** relative to advance start. Subsequent headers are distinct active channels from **CI, CO, RI, RO, OUT**, in any order, signed in L/min. CI and RI are positive into their respective chambers. CO and RO are positive out. OUT is positive into the external circuit. Exclude vented rear channels in Mode I. Keep the phantom measurement independent.
- Start at or before 0 ms and bracket the end of one verified mechanical period. The worksheet clips to T = 60,000 n/H ms with H in beats/min. Use n = 2 in Mode II and n = 1 otherwise. Reject mismatched actual periods or process separately on the measured clock. The worksheet cannot establish periodicity. Numeric fields use a decimal point. No blank samples, quoted cells, duplicate times or extrapolation. The limits are 50,000 samples, 1,000,000 characters per trace and an 8 MB saved study. These are software limits only.
- Identify four times for each local channel on that clock. Use physical closing onset, first contact, stable seating after the last rebound, and next intended opening of the same valve. Record any unintended reopening and re-evaluate the stable marker. If a window crosses T, enter increasing times beyond T and enable wrapping only after confirming a repeating cycle. Otherwise only the complete-period totals survive. Preserve the start-of-closure event within [0,T). If a repeat cannot be justified, re-reference the window or inspect the continuous record separately.
- The opposing path may open at a different time. Its earliest opening minus stable seat minus agreed guard gives the separation margin (F2.441). Use the expanded uncertainty of that difference once. Guard and time uncertainty serve different purposes. Keep the control command and actual isolation measurements. Test stop transients and holds separately.

**Why separate the observations.** [De Gaetano et al., 2015, p. 603, Eqs. 4–5](https://doi.org/10.5301/ijao.5000452) integrate backward flow and define a volume ratio. [Schröter et al., 2022, Table 1](https://www.mdpi.com/1648-9144/58/11/1695) report closing and leakage volumes separately. Their prototypes C2.1 and C5 change in opposite directions on these measures. [Herbertson et al., 2011, Results and Figs. 4 and 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC5413151/) observe rebound after impact. Local velocity cannot be substituted for port flow. [Retta et al., 2017, abstract](https://pubmed.ncbi.nlm.nih.gov/28544834/) report variation across duplicators and recommend a comparable reference valve. These studies inform the measurement method. Their test fluids, acceptance limits and timings are not PEAR inputs.

### Reduce the signed trace

For each pair of samples (t₁,q₁) and (t₂,q₂), interpolate linearly at any event crossing the segment. Split an opposite-sign pair also at t₀ = t₁ + (t₂ − t₁) |q₁|/(|q₁| + |q₂|). Integrate each resulting segment in mL as **(q₁ + q₂)(t₂ − t₁)/120**. The factor 120 combines trapezoidal averaging and the conversion from L/min × ms. Accumulate positive contributions as F and magnitudes of negative contributions as R. Check that N = F − R equals the integral of the original signed segments (F2.442, F2.497). For each window report reverse duration, peak reverse magnitude and the two directional volumes. Sum disjoint windows including all remaining times. A linear −2 to +2 L/min crossing in 60 ms gives 0.5 mL each way, despite zero net.

Use the full confirmed seated dwell for the mean directional rates, 60,000 F_seat/dwell and 60,000 R_seat/dwell in mL/min. A zero-duration observation gives no rate. Establish differential pressure, the measurement plane, storage, member motion and bypass effects before attributing a transfer to a leak. F2.451 permits adding disc-swept volume to gap reflux only with the specified simultaneous signs and storage assumptions. Never add it to an already measured port total.

**Uncertainty.** With a justified continuous flow envelope ±ε in L/min, the reverse volume lies between the integrals of the negative magnitudes of q + ε and q − ε. With only final seat uncertain, integrate from its latest admissible time for the lower bound and earliest for the upper, clipped to first contact and next own opening. The combined version applies both changes. Other times are held fixed. Shared boundaries only redistribute volume, so adding separate upper bounds misstates the period. These deterministic bounds differ from the expanded uncertainties of the mean and timing margin.

A constant zero offset δ changes signed volume by δT/60 mL. A point-sample error specification alone cannot bound missed reversals. Even two exact zeros h ms apart can hide a triangular reversal of S h²/240 mL if the independently established slope ceiling is S (L/min)/ms. This follows by integrating a triangle of height S h/2. Check bandwidth and zero drift, then recompute on refined acquisition and confirm convergence of timing, signs, peaks and volumes against agreed resolution. Plot binning preserves local extremes for display. All raw intervals enter the integrals.

### Resolve the circuit before changing the bore

For periodic inventories, no unmetered net sources or losses and fixed reference density, compare signed totals, including the cap and rear residuals N_CI − N_CO and N_RI − N_RO. Treat each difference as an observation to explain. Gross and reverse volumes need not match across storage, moving interfaces or junctions.

| Mode | External for sizing | Additional check |
|---|---|---|
| I | CO only | CI checks refill separately. Rear is vented. |
| II | CO and RO over both beats | Check each beat, both holds and both face deliveries. Integrate the instantaneous sum separately. Its reverse magnitude can be smaller than R_CO + R_RO. OUT can differ again if the line stores fluid. |
| III | CO, which is O₂ | RO feeds CI. Periodic make-up for the transfer line alone is N_CI − N_RO. For line plus cap use N_CO − N_RO (F2.629). Their difference is the cap residual. A negative input requires a sink. Verify the actual route and timing. |

For a target Q in L/min use V* = 1,000 nQ/H mL per period. At OUT check mean delivery as 60 N_OUT/T in L/min. The PDS P01 arithmetic is |mean − Q| + UQ ≤ 0.02 Q, with expanded uncertainty UQ in L/min (F2.461–462). One record is a diagnostic. Verify repeatability separately. The 2% is neither a per-valve budget nor a limit on physiological reversal.

### Conditional geometry and drive calculation

For actual ID D, rod OD d and one-way travel S in mm use cap area A_c = πD²/4, rear area A_r = π(D² − d²)/4 in mm². The measured swept volume W_i = A_i S/1,000 mL. For external branches compute gross ratio g_i = F_i/W_i and measured net efficiency η_i = (F_i − R_i)/W_i (F2.463). A gross ratio above one is possible. Investigate through-flow and fluid storage. Select one of these local sensitivity assumptions.

1. **Freeze gross ratios and reverse mL per period.** Define K = Σ(g_i A_i)/1,000 in mL/mm and R = ΣR_i at the same branches. From V* = K S_req − R obtain S_req = (V* + R)/K. Relative to zero explicit reversal the travel increment is R/K. Relative to the observed case it is S_req − S (F2.464–465). For a loaded travel ceiling L, the largest branch R recoverable at the exact mean is K L − V*. A negative result is a shortfall even with zero reversal. Also check the minimum attainable travel (F2.471). This single constraint cannot assign an event budget.
2. **Freeze measured net efficiencies.** S_req = 1,000 V*/Σ(η_i A_i). Do not deduct any reverse volume again. Withhold this comparison when any measured face delivery is non-positive.

For fixed rod OD at travel L, rearrange the gross expression to obtain **D² = [4,000(V* + R)/(πL) + g_r d²]/(g_c + g_r)**. For fixed b = d/D instead, **D² = 4,000(V* + R)/{πL[g_c + g_r(1 − b²)]}**. Put g_r = 0 outside Mode II. Enforce D > d and check positive delivery for every face. These are conditional hydraulic dimensions. Recheck valve footprints, rod clearance, seal glands, wall strength, actuator limits and measured g_i and R_i at a new geometry.

At unchanged quintic timing with drive ratio G motor rev per screw rev, lead l mm/rev and move duration t seconds, the change in motor turns is u = ΔS G/l. Changes in peak magnitudes are **112.5 u/t rpm** and **20π u/(√3 t²) rad/s²** (F2.466–467). Multiply the latter by a separately established motor-referred equivalent inertia J in kg·m² for the change in peak inertial torque in N·m. Count translating mass once. Speed and acceleration peaks occur at different times. Re-evaluate friction, pressure load, transmission efficiency, current, hold and braking on the actual cycle.

### Reproducible check

The independent **Worked example** uses synthetic vertices. It is not a measured motion, a predicted trajectory or an assumed valve rating. Set Mode I, 5 L/min, 70 beats/min, 40% ejection, 60 mm ID, rod ratio 0.20, observed travel and ceiling both 25.5 mm, 12 mm/rev lead and direct drive. OUT is deliberately identical to CO.

```csv
ms,CO,OUT
0,0,0
160,27,27
320,0,0
335,-2.6,-2.6
350,0,0
355,-1.8,-1.8
360,0,0
560,-0.06,-0.06
760,0,0
858,0,0
```

Mark 320, 350, 360 and 850 ms. Use conflict 375 ms, guard 5 ms, gap uncertainty 1 ms, seat timing ±1 ms and continuous flow error ±0.01 L/min solely for this check. Reverse volumes are 0.65, 0.15, 0.20 and 0 mL. F = 72 mL, R = 1 mL, N = 71 mL, mean 4.97 L/min. Exact target 71.429 mL. K = 72/25.5 mL/mm. Target travel is 25.652 mm, 0.152 mm beyond the input, or ID 60.178 mm for fixed travel. Holding η fixed gives 25.654 mm. No actual size, inertia or leakage limit is selected.

**Verification and next decision.** [Numerical tests](valves/reversal.test.cjs) exercise exact crossings, time clipping, cyclic splits, signed conservation, constant-offset bounds, paired cancellation, mode mapping, both diameter formulae and drive scaling. [Interface checks](valves/smoke.js) cover save/restore, the independent example, data isolation and export. Next calibrate on a known reference, repeat after remounting at matched working and limiting duties, then reserve independent valve specimens and loads to test the assumed gross ratios and reversal. Keep 7 L/min at 180 beats/min as a separate stress check. No valve has passed a gate on these inputs.

## Force and timing · Study 10

**Question for S04 and S05.** For one installed valve, can the same seat preload allow the required opening by the specified instant and a return to first contact before the opposite path opens? This section extends the reference calculations in F2.429–438, F2.441, F2.444–458 and F2.460. It adds a viscous term at fixed stiffness. The master derivation remains unchanged.

Use **Valves → Port duty → Mechanism opening → Force and timing**. Start with a referenced hydraulic case and a Study 09 inverse. Select a rising checkpoint or the peak. Enter a separate force and timing reference. Zeros are deliberate inputs. The two falling checkpoints retain the independent return calculation. The selector stays excluded. The worksheet cannot qualify an assembly or assign scores.

**Evidence boundary.** The comparison below is a PEAR derivation. [Knutson and Van de Ven (2016), §3](https://doi.org/10.1080/14399776.2016.1160718) separate disc pressure, spring, flow, contact and stiction terms and measure valve position in a hydraulic pump. Their rig supplies a method for checking the force balance. No coefficient or timing has been transferred. For each mechanism the cited evidence motivates the observation to make. The suggested idealisations and decision rules are working assumptions.

### Choose the coordinate and force boundary

Take positive opening from the seat. Use one repeatable physical coordinate, a known closing start from rest and a fixed carrier. Let Δp be the signed uniform differential in kPa acting on a projected area A in mm². The ideal pressure force is Δp A/1000 N. With a perpendicular arm e in mm the ideal moment is Δp A e/1000 N·mm. Integrating pressure over a moving surface generally requires local pressures. For uniform pressure doing virtual work on a single mode x in mm, use Δp (dV/dx)/1000 N for signed swept volume V in mm³. This volume derivative, the flow opening and the coefficient-corrected area have different meanings. A pressure ceiling at the checkpoint cannot supply the full force history.

| ID | How to obtain the loading and timing evidence | Basis or limit |
|---|---|---|
| M01 | At the seat use the projected area inside the contact circle. Include submerged weight with its installed sign and count the entrained fluid only once. Set stiffness and preload to zero. Check cage impacts, roll and off-axis reseating on video. | [Force decomposition only · Knutson & Van de Ven, §3](https://doi.org/10.1080/14399776.2016.1160718) |
| M02 | Use signed axial projected areas, allowing for stem and balancing cavities. Measure guide breakaway after dwell. Bound flow force separately across lift and check the guide for binding. Resolve axial motion along the stem. | [Force decomposition only · Knutson & Van de Ven, §3](https://doi.org/10.1080/14399776.2016.1160718) |
| M03 | Use the pressure footprint at the seat. Across travel, account for the changing jet reaction and fluid inertia. Check wet adhesion at release, then distinguish lift from stop impact and final reseating. | [Knutson & Van de Ven · §§3.1–3.3](https://doi.org/10.1080/14399776.2016.1160718) |
| M04 | For a uniform differential at rest multiply projected area by the perpendicular lever arm. Replace this estimate with a torque envelope during swing. Record hinge drag, orientation, angle and return impact. | [Li & Liou · hydraulic torque, Figs 9–11](https://doi.org/10.1115/1.1625689) |
| M05 | Use the pressure moment of one segment about its own hinge. Repeat with the leaves exchanged. Asynchronous closure was reported in a pipeline model. Check the last stable seat and withhold this bound for unresolved coupled springs. | [Chang & Jiang · numerical closing study](https://www.mdpi.com/2227-9717/10/9/1892) |
| M06 | Use a measured wet bending mode. Project pressure onto that mode and identify effective tip mass and stiffness on the installed clamp. Check root strain and tip rebound. A different bending shape changes both force and opening. | [Woo et al. · reciprocating pump valve stiffness](https://www.mdpi.com/2072-666X/11/10/894) |
| M07 | Use mean separation only for a repeatable deformation mode. Identify pressure work from swept volume. Check both lips after wet dwell and test low reverse head. Vernay’s example requires some reverse pressure to seal. | [Vernay V451310300 · operating principle](https://vernay.com/product/v451310300/) |
| M08 | Use mean rim lift only if it represents the wet deformation. Check mounting thickness at both tolerance limits. Record the last sector to reseat and check support under reverse pressure. If sectors move independently, use the measured traces. | [Minivalve · seat thickness and opening](https://minivalve.com/valve-school/umbrella-valves-how-they-work/) |
| M09 | Map the required projected opening fraction to a measured physical displacement on the rising limb. Check all three leaflets on return. Regurgitant volume alone cannot identify the instant of final coaptation. | [PoliValve study · hydrodynamic tests](https://doi.org/10.5301/ijao.5000452) |
| M10 | Include current, air gap, differential pressure and hot-coil limits. Check the return path on loss of power. Type 6027 reports pressure switching at 20 °C and 6 bar at the outlet. Obtain command-to-lift and final seat times separately. | [Bürkert 6027 · p. 5, note 1](https://www.burkert.com/en/Media/plm/DTS/DS/ds6027-standard-eu-en.pdf#page=5) |
| M11 | Map the required lumen height to jaw travel on release. For the return, include tube resistance and internal pressure once. Use wet, cycled tubing. Time command, travel, useful flow and isolation separately. | [Calò et al. · calibration and position–flow measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC7192551/) |
| M12 | The present routing cannot isolate both branches at a hold. The example drive stays at its last position on power loss. A revised route needs independent isolation, port overlap checks and a separate shaft torque assessment. | [Valworx 5657QC · pp. 1 and 3](https://s3.amazonaws.com/cdn.valworx.com/downloads/datasheets/valworx/5657QC.pdf) |

**Two geometry checks.** For M05 let r be the port radius, a half the rib width and s = √(r² − a²), all in mm. For one closed circular segment of area P = r² acos(a/r) − a s, the first area moment about the rib edge is ∫[a,r] 2(x − a)√(r² − x²) dx = 2s³/3 − aP in mm³. Multiply by Δp/1000 for N·mm. This moment differs from the rim integral in Study 09. For M06, if a rectangular reed of width w and length L is uniformly loaded, an assumed normalised mode φ(u) = u²(6 − 4u + u²)/3 with u = axial distance / L gives a tip force area wL ∫[0,1] φ du = 2wL/5 and modal dry mass fraction ∫[0,1] φ² du = 104/405. The bending energy gives stiffness 16EI/(5L³), where E is Young’s modulus in N/mm² and I is the second moment of area in mm⁴. Verify the shape in the liquid before use. With M11, for positive jaw closure x, a uniform internal gauge pressure p contributes resisting force p(−dV/dx)/1000. Omit this contribution if the measured jaw effort includes it.

### First reach from rest

Use y for directed travel towards the target. For opening, y is lift. For closure, y = d_c − lift, where d_c is independent starting lift. Assume constant wet inertia M > 0, damping b ≥ 0 and linear return stiffness k ≥ 0. Work in seconds. Convert the inputs as follows.

| Quantity | Linear model | Hinge model |
|---|---|---|
| Travel and external effort | mm and N | degrees × π/180 and N·mm |
| Wet inertia M, including added fluid once | mass in g × 10⁻⁶ gives N·s²/mm | inertia in kg·mm² × 10⁻³ gives N·mm·s²/rad |
| Viscous damping b | N·s/m × 10⁻³ gives N·s/mm | N·mm·s/rad |
| Stiffness k | N/mm | N·mm/rad |
| Seat preload P₀ | N | N·mm |

With primes denoting time derivatives, **M y″ + b y′ + k y = P(t)**. Start each comparison at y = y′ = 0. Assume monotone travel up to first reach with no impacts, impulses or advance motion at the chosen origin. Reject that modelling assumption where a lag, overshoot, variable mode, dominant sticking, flow coupling or impact cannot be bounded. Use observed traces in that case.

Let Q_o and Q_c be upper bounds on the respective **signed external efforts for the entire motion**. Positive assists the named direction. Include actuator, pressure, buoyancy, weight, guide friction and residual fluid terms with appropriate signs. Do not count inertia, spring or damping already represented. Opening gives P(t) ≤ Q_o − P₀. Substituting lift = d_c − y for return gives P(t) ≤ Q_c + P₀ + k d_c. The preload is the total installed value P₀ = P_independent + k x₀ for initial compression x₀. Use the corresponding angle for rotation.

For a constant unit input, let J(T) be the largest displacement available up to time T. Write a = b/(2M), u = k/M. For k > 0 use J = (1 − φ)/k.

| Case | First-reach compliance |
|---|---|
| k = b = 0 | J = T²/(2M) |
| k = 0, b > 0 | J = [T − (M/b)(1 − exp(−bT/M))]/b |
| u > a² | w = √(u − a²), t = min(T, π/w), φ = exp(−at)[cos(wt) + (a/w) sin(wt)] |
| u = a² > 0 | φ = exp(−aT)(1 + aT) |
| 0 < u < a² | g = √(a² − u), l = u/(a + g), φ = exp(−lT)[1 + l(1 − exp(−2gT))/(2g)] |

**Why the cap works.** Before the first peak the impulse response is non-negative. Replacing the input by its upper bound can only increase displacement. For real roots this holds at all positive times. For complex roots use the last half-period p = π/w if first reach occurs later. The free response over p is −exp(−ap) y(t − p) with zero coefficient on starting velocity. Since directed travel has stayed non-negative, this term cannot increase the result. The input over the last p therefore contributes at most its upper bound times J(p). Required positive displacement d needs an input ceiling of at least d/J(T). This proves only a necessary condition. No terminal speed, holding force or sustained flow follows.

### One preload for both directions

1. Opening time T_o is the hydraulic checkpoint minus the earliest possible onset after departure. For pre-opening, rebase both times before using the model. Use the Study 09 minimum coordinate d_o or an independently measured map for M09 and M11. A larger required coordinate can occur elsewhere.
2. From the independent closing start, take T_c = time until first conflicting unseating − guard − contact-to-stable-seat allowance − residual timing uncertainty. Count each allowance once. Use a shared clock. A non-positive budget cannot accommodate positive travel. Hold duration and piston reversal alone do not establish seating.
3. **Minimum P₀ = max(0, d_c[1/J(T_c) − k] − Q_c)**. **Maximum P₀ = Q_o − d_o/J(T_o)**. If a seat drive ceiling D and minimum breakaway resistance R are known independently of preload, also require **P₀ < D − R**. For a free ball set k = P₀ = 0. For static holding at d_o under a separate drive ceiling H require P₀ ≤ H − k d_o. The worksheet reports first reach, with static holding left as a separate check where the duty needs it.
4. Intersect intervals manually across all relevant checkpoints, ports sharing hardware and tolerance conditions. Use the largest lower bound and the smallest upper bound and retain strict limits. Check the entire installed preload range, recalculating it for each k and compression. Equality gives no allowance for error. A conflict rejects only the stated comparison. A surviving interval leaves actual motion unproved.
5. For M10 and M11 also check command timing on an unwrapped clock. Let s be the earliest safe unseating time with guard, l the minimum command-to-unseat lag, L the maximum command-to-target delay, j the symmetric command jitter bound and t the target time, all in ms. A nominal command must fall in **[s − l + j, t − L − j]** to guarantee these two limits using the stated bounds. An empty interval means these bounds cannot guarantee timing. Use the measured delays once. Verify de-energisation and final seating independently.

### Reproduce the sensitivity example

Use the Study 09 Mode I cap outlet, 5 L/min, 70 beats/min, ejection fraction 0.40, screening density 1,051 kg/m³ at 37 °C, prescribed gap flow, 1 kPa whole-move ceiling, 24 mm seat, C = 0.80 and fixed area 400 mm². Assume separately that the *force* diameter is also 24 mm and uniform loading at 1 kPa bounds opening throughout. Then Q_o = 0.144π N. Choose a wet mass of 10 g, k = 0.07 N/mm and critical damping b = √2.8 N·s/m. Allow motion from 0 ms. All mechanical inputs, timing allowances and pressure loads are illustrative.

| Rising checkpoint | Time (ms) | Target (mm) | Maximum preload (N) |
|---|---:|---:|---:|
| Marker | 72.45 | 2.086 | 0.304 |
| One third | 114.29 | 3.709 | 0.193 |
| Peak | 171.43 | 4.695 | 0.124 |

Assume separate return travel of 4.6945643 mm from rest with Q_c = 0. Contact in 35 ms needs at least 0.0874 N. Reserving 5 ms leaves 30 ms and raises this to 0.1312 N. Solving the critical expression for the peak upper bound gives a crossing at about **30.7 ms**. A fixed 0.100 N preload would need **33.3 ms**. These times depend on the chosen wet dynamics and available drive. An actual pressure-lift trace is still needed.

**Records and verification.** Compare 12 exports Study 10 inputs and results alongside each opening record. Download study preserves them per build, port, hydraulic basis, mechanism and instant. Save a copy before revising a geometry. Changing its basis removes the effort reference, mapped travel and maximum delay. Remaining trial inputs are retained for sensitivity work. The separate example never populates a record. [Analytical tests](valves/dynamics.test.cjs) check the undamped and damped limits, first peak, small-time evaluation, torque conversion, sign, timing and routing guards. [Interface checks](valves/smoke.js) cover input, export and restore.

**Next measurement.** On a representative carrier synchronise both valve motions, chamber and line pressures, signed flow, drive current where applicable and plunger position. Log release, useful opening, initial contact, last rebound, stable isolation and opposite opening. Integrate reverse volume before and after stable seating separately. Keep the sensor delay and uncertainty budget with the raw traces. Fit using calibration runs, then check withheld loads and repeat installations including the shortest available interval. Repeat for the specified duty envelope and label the 180 beats/min stress case separately. This step has no rig data or independent validation.

## Mechanism opening · Study 09

Open **Valves → Port duty → Mechanism opening**, or use **Opening model** in a mechanism source sheet. Compare the 12 physical principles at a common port and instant. The choices in this worksheet never select a product, change the assembly, or score a gate. Routing and mounting exclusions still apply. The worked disc example uses the active kinematics and separate illustrative inputs. **Compare 12 · CSV** exports one row per mechanism, including blank or excluded rows, for the selected instant. Keep the input JSON with the export.

### From hydraulic demand to a dimension

Use the same pressure planes throughout. The current port and timing select one of the five Study 08 landmarks. Use the smaller of the local and whole-move ceilings when both are supplied. The independent local check can use a local ceiling alone. The hydraulic inputs are shared with Study 08. Avoid copying one pressure budget to two simultaneous valves (F2.424–425). In Mode III, the return path remains unresolved pending the make-up split.

At positive gap flow q in L/min, allowable head B in kPa and density ρ in kg/m³, the Study 08 target effective area is E = q / [0.06 √(2000 B/ρ)] in mm². Given state x, the geometric reference area is the smaller of the opening G(x) and other fixed free section F, both in mm². F is the limiting available cross-section outside the moving restriction. Include the seat, net guide annulus, feed holes, cage windows and adaptors where applicable. Sum only truly parallel open areas at the same section. If the seat is the only fixed restriction, enter its free area. Do not ignore an unmeasured restriction.

Use the positive ratio C = effective area / reference area calibrated for this convention and installation. For a local constant-C hypothesis the required reference area is H = E/C. Reject the geometry in this scenario if H exceeds F, the model ceiling or a known stop. Otherwise invert G(x) ≥ H. The residual is C min(G(x), F) − E in mm². A positive result addresses one instant and one upper pressure constraint. A mechanism with several restrictions may need separate pressure–flow relationships, particularly when C changes with travel. Re-evaluate at the inferred position. Never sum losses already included in the calibrated ratio. Published steady coefficients or a nominal orifice do not establish C.

### Geometry and inverse checks

All lengths below use mm, areas use mm². Interface angles are in degrees. Each formula is conditional on the stated reference geometry. Equations for other seat profiles, exposed edges or openings must be derived from the actual drawing or measured section. The supporting sources and their roles are linked below each model in the handler.

**M01 · Caged ball.** G = πr h(2z + h) / √[r² + (z + h)²]. For a centred ball of radius b on a sharp lip of radius r, b > r and z = √(b² − r²). Limit the gap by the seat area πr². Set y = H/(πr) and L = (y + √(y² + 4b²))/2. Solving the frustum relation L² − yL − b² = 0 gives h = yL / [√(z² + yL) + z]. A rounded or chamfered seat needs its own model. Check ball offset and rebound at the intended orientation. Measure cage windows and the ball-to-body annulus through the travel. [Rabie · Appendix 5A, Eqs 5A.12–15](https://razak.utm.my/shamsul/wp-content/uploads/sites/189/2015/12/Fluid-Power.pdf#page=214).

**M02 · Guided poppet.** G = πx(d − x cos α),  x = h sin α. Use the cone half-angle to the axis, between 0° and 90°. A sharp circular lip must project onto the cone. Use 2x cos α ≤ d and cap at πd²/4. The rising root gives h = 2H / {π sin α [d + √(d² − 4H cos α/π)]}. Verify the projected foot lies on the cone. Check the section drawing. A broad chamfer or flat plug changes the law. Include the guide throat, spring and lift stop. [Rabie · Appendix 5A, Eq. 5A.4](https://razak.utm.my/shamsul/wp-content/uploads/sites/189/2015/12/Fluid-Power.pdf#page=214).

**M03 · Spring disc.** G = min(πd h, πd²/4). For an axial flat disc the curtain reaches the seat area at h = d/4. Further travel gives no extra area under this convention. The axial curtain requires h ≥ H/(πd). If C stays constant before the cap, the Study 08 cumulative lift requirement is the required effective area growth divided by Cπd. Check retainer windows, pocket depth, spring compression and guide drag. Measure lift and differential together. Correct for displaced liquid. [Knutson & Van de Ven · §§3.2–3.3](https://doi.org/10.1080/14399776.2016.1160718).

**M04 · Hinged flap.** G = min(πd e sin θ, πd²/4). Proposed rim-height approximation for a thin circular flap. The hinge is e ≥ d/2 from the centre. Use 0–90° and calibrate before interpreting large angles. The height around the rim at azimuth φ is (e + d cos φ/2) sin θ. The cosine integrates to zero. The proxy gives θ ≥ asin[H/(πd e)]. The extreme axial sweep of the reference edge is (e + d/2) sin θ. Use the actual plate OD for clearance. Check the full swept envelope against the carrier. Measure the installed flow coefficient versus angle on both limbs. The cited experiment supports calibration only. [Li & Liou · Fig. 9](https://doi.org/10.1115/1.1625689).

**M05 · Twin plates.** G = min(P, M sin θ₁) + min(P, M sin θ₂). Proposed rim proxy. Hinges follow the rib edges. For β = acos(w/2r) in radians, P = r²(β − sin β cos β) and M = 2r²(sin β − β cos β). Both leaf angles run from 0° to 90°. Integrating distance from the hinge over the curved free edge gives M. P caps the open segment. Let Y = max(0, H − min(P, M sin θ₂)). Require Y ≤ min(P,M), then θ₁ ≥ asin(Y/M). Even when θ₁ = 0 suffices geometrically, both closing events need verification. Measure both leaves at the same time. Hold the second angle fixed when solving for the first. Check both spring stops and both seats independently. [Chang & Jiang · Fig. 10 and closing analysis](https://www.mdpi.com/2227-9717/10/9/1892).

**M06 · Flexible reed.** G = h(w + 2κL). For a rectangular tongue with an exposed tip, κ measures mean side gap divided by tip lift, counting blocked lengths as zero. Use 0–1. Uniform small-deflection cantilever loading gives κ = 0.4 with both sides free. The tip contributes wh and the sides contribute twice the integral of the local height. For a uniform load and s = distance / L, normalised height s²(6 − 4s + s²)/3 integrates to 2/5. For measured κ use h ≥ H/(w + 2κL). Measure the wet edge profile, port obstruction, stop contact and root strain. Check the phase lag between piston and reed. Refit κ if the shape changes. [Woo et al. · Fig. 10](https://www.mdpi.com/2072-666X/11/10/894).

**M07 · Duckbill.** G = L g. Integrate the positive clear gap across one projected slit section. Divide by its full span, including closed segments. A single centre measurement cannot recover the mean. The required mean gap is H/L. Use a measured section rather than the undeformed flange OD. Resolve a separate internal throat if it is smaller. Check flange compression, reopening after dwell, lateral bulge and inversion. Record the actual slit contour on both limbs under load. [Lee et al. · abstract, large outfall valve](https://hub.hku.hk/handle/10722/150439).

**M08 · Umbrella.** G = min(πd h, nπa²/4). For identical circular feed holes, compare their combined opening with the rim curtain. Average axial lift over the full circumference, including seated sectors. Require h ≥ H/(πd) and H ≤ nπa²/4. The parallel hole cap assumes unobstructed, distinct holes. Verify the narrowest radial gap. Check support lands, shortest radial path and stem retention. Maximum local lift controls cover clearance. Seat thickness changes preload. [Minivalve · umbrella seating guidance](https://minivalve.com/valve-school/umbrella-valves-how-they-work/).

**M09 · Flexible trileaflet.** G = P f / 100. Segment the clear projected aperture of all three leaflets in a calibrated axial image. Divide by the unobstructed reference ring area. Use 0–100%. Require f ≥ 100H/P. If a pixel corresponds to s mm in the aperture plane, at least ceil(H/s²) clear pixels are needed before uncertainty. Do not substitute the flow-derived cycle EOA in [De Gaetano et al., Eq. 2](https://doi.org/10.5301/ijao.5000452) for this projection. Check ring ovality, commissure supports, cusp travel and contact. Projected area and a cycle-derived effective orifice area are different measurements. [Pulse duplicator · Methods and Fig. 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC7154025/).

**M10 · Direct solenoid.** G = min(πd h, πb²/4). Only for a verified flat-seat plunger. A solenoid supplies motion. Its catalogue orifice cannot establish the sealing perimeter or the stroke. For the specified seat require h ≥ H/(πd) and H ≤ πb²/4. From measured command-to-required-lift delays τᵢ the latest opening command is min(tᵢ − τᵢ) over relevant rising instants. Check the earliest unseat against the previous isolation event. A pre-opened path invalidates the Study 08 zero-start assumption. Check coil and cable access. Measure command to required area, unseat and reseat at load. A catalogue pressure response cannot establish time to lift. [Bürkert 6027 · pp. 4–5, switching convention](https://www.burkert.com/en/Media/plm/DTS/DS/ds6027-standard-eu-en.pdf#page=5).

**M11 · Tube pinch.** G = πh(2d − h)/4. Proposed stadium section with constant inner perimeter πd. Two straight lengths join semicircular ends. Use 0 ≤ h ≤ d. This coordinate measures the lumen, not jaw travel. The length of each straight side is π(d − h)/2. The two ends form a circle of diameter h. Inverting gives h ≥ 4H / {π[d + √(d² − 4H/π)]}. Internal width is h + π(d − h)/2. Check wall thickness separately. Check lateral bulge, wall contact, pressure recovery and permanent set. Replace this formula with measured contour area when lobes form. Test both flow directions. [Juel & Heap · Fig. 4, compression only](https://eprints.maths.manchester.ac.uk/719/1/download3.pdf#page=8).

**M12 · Rotary selector.** G = min(common overlap, selected overlap). At each angle from 0° to 90° use actual registered areas from a section or measurement. The inverse returns a required overlap. A valid angle also requires the opposing route to be isolated. Both common and selected path openings must reach H. Use the intersection of those measured angle sets with the angles maintaining opposite isolation. No angular interpolation is assumed. The current L-port remains a routing exclusion, including when the branch-area condition is met. The registered two-position L-port lacks a commanded closed hold. Check all paths through changeover. Keep it excluded from this routing even if a flow calculation looks adequate. [Valworx · L-port flow paths, p. 1](https://s3.amazonaws.com/cdn.valworx.com/downloads/datasheets/valworx/5657QC.pdf).

### What the opening calculation can settle

In the Study 08 Mode I example, Qmean = 5 L/min, 70 bpm and 40% ejection. At one-third of the advance, q = 18.519 L/min. With the screening density of 1,051 kg/m³ at 37 °C (F2.106) and **illustrative** B = 1 kPa, E = 223.739 mm². Try a 24 mm flat disc with C = 0.80, F = 400 mm² and 3.50 mm lift. The geometric requirement is 279.674 mm², hence minimum lift 3.709 mm. Effective area is 211.115 mm², leaving a shortfall of 12.624 mm². At the peak the required lift rises to 4.695 mm. These are hypothetical inputs. The mechanism has no measured score.

Under the Study 08 zero-start assumption, T/3 maximises required **effective area divided by time** for uniform B. A nonlinear inverse can move the most demanding stroke-per-time point. Even without saturation, a varying C changes area growth through both C times the rate of change of G and G times the rate of change of C. A few checkpoints cannot establish the whole trace. A mechanism's inherent force or torque law, the opening state reached by the deadline, and the clearance to the plunger must still be determined.

**Measure before narrowing the matrix.** Use the actual carrier and matched fluid, pressure planes, temperature and operating case. Calibrate geometry from a drawing or known optical scale. Where possible set known openings, measure pressure and signed flow and determine C locally. Synchronise actual motion and both flow limbs in separate pulsatile trials. Correct for swept volume, line storage and unsteadiness (F2.440). Compare the predicted area and required travel against independently measured cases including remounts. Check stop clearances, opposite-path isolation, sealing, uncertainty and the complete pulse before using F2.688–698 to test the bore and plate. No coefficient, safe pressure or capacity has been inferred from catalogue means.

**Retention.** The local study file stores independent inputs for each build, pump setting, port, event, hydraulic reference, density, whole and local ceilings and mechanism. Changing the shared hydraulic controls can hide earlier geometry inputs. Restore the original values to recall them. Changing a geometry reference within a row edits that row. Save a copy first. Blank fields are unknown. Earlier studies remain readable. Use this version when saving to retain the new worksheet.

[Reference laws](valves/motion.js) · [Geometry checks](valves/motion.test.cjs) · [Model register](valves/motion.json).

## Pressure and opening · Study 08

Use **Valves → Port duty → Pressure & opening**. Select the physical port. The worked example recalculates for the current move without editing any case data. This is an analytical test of a stated ideal flow demand. It cannot release a mechanism, fix a pressure budget, or set the cylinder ID. PDS-PUMP-001 Rev 0.13 P05 assesses the installed circuit. Study 07 pp. 1–2 keeps the local floor, opening criterion and branch references open.

### Which input supports which result?

- Enter a calculation or test reference, fluid density ρ (kg/m³) and an upper bound B (kPa) on the allowable positive valve differential for the whole move. B must cover all instants as an upper bound, after allocating simultaneous loads. If the true available head varies, a uniform maximum yields an optimistic exclusion test. A chosen scenario tests only that scenario. Instantaneous Study 07 results belong at the matching instants. Never equate the inlet mean or peak-flow loss with a whole-move allowance.
- The area ceiling A (mm²) and cumulative growth ceiling R (mm²/ms) are independent **upper bounds** under the same load, fluid and configuration. From zero conducting area, require effective area at elapsed time t to be no greater than min(A, R t). A measured full-stroke time cannot establish this inequality. If the path is already open at departure, this model is inapplicable. Label trial inputs explicitly and preserve their provenance.
- The five optional local pressure ceilings use the smaller of B and the entered value. A zero ceiling cannot support positive flow under this law. Blank leaves the local limit unknown. Positive local inputs without B can size individual points. They cannot establish a continuous bound. The minimum uniform head result uses A and R independently of the proposed B. The graph shows only the uniform bound. Local restrictions enter the tables.
- Use the physical common passage in Dimensions to see the required effective area ratio. Area equivalent diameter is √(4 × area / π). A carrier, thread, disc, measured throat and cylinder ID are distinct dimensions. Retain positive and strict lower pressure restrictions, verified lift and paired-port force checks separately (F2.413, F2.416–417, F2.423, F2.692). Account for cracking and adaptor effects once.
- The worksheet uses the existing geometric port pulse, including each swept volume. Equality to required gap flow assumes no storage, swept valve displacement, leakage or other parallel path, with the selected delivery ratios treated as stroke settings. Resolve these terms for real measurements (F2.440). In Mode III only advance is shown. Return requires the transfer and make-up split.
- **Download study** preserves inputs under each build and duty. The density and reference apply to all ports in that case. Save a separate file before changing a reference or fluid. Changing a label alone keeps the existing data. New fields are optional in `PEAR-valves-3`. Use this version for subsequent saves to avoid older viewers dropping the fields. Installed evidence and eligibility entries are separate.

### Analytical extension to F2.688

Let Q be the peak reference gap flow in L/min, T the move time in ms and u = t/T. The prescribed unsplit quintic gives q = Q f(u), where f(u) = 16u²(1 − u)². The pressure and opening laws in F2.414–415, F2.433 and F2.687 give

- k = 0.06 √(2000 B/ρ) in L/min per mm². One mm² at 1 m/s transmits 0.06 L/min.
- q ≤ k min(A, R t). Meeting the full target requires both Q ≤ k A and Q f(u)/u ≤ k R T.
- The derivative of f(u)/u is 16(1 − u)(1 − 3u), so its maximum is 64/27 at u = 1/3. At this instant the required flow is 64/81 of peak. The earlier Study 07 marker at 21.13% maximises the instantaneous rate of change of flow. These are different questions.
- Least possible ceilings under uniform head are A ≥ Q/k and R ≥ 64 Q/(27 T k). The resulting upper bound on peak is min(k A, 27 k R T/64). Conversely the least uniform head is (ρ/2000) [max(Q/A, 64 Q/(27 T R))/0.06]². These are exact for the two upper inequalities alone. A passive valve can fall well below them, especially on release (F2.438–439).
- At a local upper head Bᵢ use kᵢ and tighten the peak bound with kᵢ min(A, R tᵢ)/fᵢ. Tighten the area and growth requirements with qᵢ/kᵢ and qᵢ/(kᵢ tᵢ). The controlling instant can move between recorded points. For full pressure and lift histories use F2.688 over the entire pulse. Include measurement uncertainty and timing alignment.

**Analytical check.** Set k A = Q and A/R = 0.45 T. Both the rising 4/9 marker and the peak fit. At T/3 the upper flow is 20/27 of peak against a required 64/81. The ratio is 15/16. At unchanged B the growth ceiling would have to rise by at least 6.67%. At unchanged opening the minimum head rises by 13.78%. Neither extra head nor faster motion is assumed available. Increasing A alone leaves the growth constraint intact. At constant mean flow, timing fraction and head, doubling heart rate doubles required R without changing required A. Moving from 60% to 40% of the beat multiplies A by 1.5 and R by 2.25.

**Volume check.** For a gross forward volume V mL after release, let C = k A and S = k R. Integrating min(C, S t) over usable time D ms and dividing by 60 gives at most S D²/120 mL up to C/S and C(D − C/(2S))/60 mL thereafter. The two expressions meet at V = C²/(120 S). The minimum usable time is √(120 V/S) below this volume and 60 V/C + C/(2S) above it. Subtract from T for the upper delay bound. This uses the ideal V = (8/15) Q T/60, no pre-opening and only the uniform pressure ceiling. Any positive closed delay conflicts with the exact ideal shape near departure. A positive volume margin cannot settle waveform acceptance.

**Geometry.** Mode II uses the four exploratory peak bounds and existing F2.689–691 for a conditional ID interval at unit delivery. Freeze the rod OD and input bounds only for this inversion. Recompute them together with F2.692 and the installation diameters at each plate depth, F2.695–698, for any proposed ID. A common controller can limit both paths simultaneously. Increasing fluid loads feeds back into motion and recovery.

### Evidence and next measurement

[Hatoum et al., Figs. 3–4 and 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC6650367/) measured differing pressure gradients on rising and falling flow even for a fixed orifice. The pressure loop alone cannot identify delayed opening. [Knutson and Van de Ven, §3.3](https://doi.org/10.1080/14399776.2016.1160718) used shims to limit disc motion during coefficient measurement and observed disc position optically in a single-cylinder piston pump. [Wang et al., §4.5 and Fig. 17](https://doi.org/10.1371/journal.pone.0140396) found reduced lift and later opening with a stiffer spring for their plunger pump. These support the measurement method. No coefficients or performance ratings transfer to PEAR.

Use an installed carrier with known pressure planes. Measure both pressure limbs, local absolute inlet pressure, signed branch flow, piston and valve motion on one clock. Independently characterise area against lift or opening state under controlled flow, using the same fluid, temperature and installation. Bound storage, inertial and tap effects before interpreting loss. Use direct signed traces where the quasi-steady law is inadequate. Report uncertainties and reserve independent specimens and loads for validation. Keep selection and procurement on hold until the applicable evidence gates are met.

Reproduce with [opening.js](valves/opening.js), [analytical checks](valves/opening.test.cjs) and the viewer tests below. No time-marching simulation or hydraulic measurements are included.

## Five open limits · Study 07

Use **Valves → Eligibility → Hydraulic acceptance → Five open limits**. Each worksheet addresses one unresolved quantity in Study 06. These are proposed analytical extensions. The PDS still leaves the instantaneous inlet minimum and OI-06 waveform limits open. No limit, gate, mechanism score or supplier decision is set by these calculations.

Choose a build and enter a reference identifying the method, case, fluid, load, unit, direction, plane and revision. Use separate study files for hypothetical calculations and recorded cases. Save a copy before replacing a reference, which does not clear existing fields. New inputs are optional within `PEAR-valves-3`. Study 06 files open without them. Use this viewer for subsequent saves because older viewers omit the new fields. Preserve signed raw traces with their own timebase separately. The acceptance CSV is a blank decision form. Input checks and calculations are in [limits.js](valves/limits.js) and [limits.test.cjs](valves/limits.test.cjs).

### S04 · Pressure at operating flow

At one instant, use kPa for all pressures. Inlet entrance pressure I and the other chamber floor L are gauge. The minimum required local pressure Pmin and atmosphere Patm are absolute. Bound chamber pressure above the moving local minimum by R ≥ 0. From the signed drop x = I − chamber pressure, x ≤ I − max(L, Pmin − Patm + R). A negative result cannot support a positive passive drop. Include upstream line losses once. Evaluate the entire required pulse, including falling flow. Check upper chamber limits, opposite-seat isolation, drive and pressure recovery separately (F2.339–341, F2.413). For air-equilibrated liquid at matching temperature and atmosphere, the proposed gas criterion leaves the 4 mmHg inlet mean equivalent to only 0.533 kPa before ripple, branch drop, margin and recovery. A mean cannot bound an instantaneous minimum.

In Mode II and Mode III advance, let y be the outlet differential and use areas AF (filling) and AE (ejecting) in mm². For bounds RL and RH in N on residual drive after base load (F2.326–328), require 1000 RL ≤ AF x + AE y ≤ 1000 RH. If the plunger differential permits a sum x + y between SL and SH in kPa after subtracting the outlet-to-inlet external pressure difference, the outlet window is

- Lower end = max(physical lower bound, SL − x, (1000 RL − AF x)/AE).
- Upper end = min(physical upper bound, SH − x, (1000 RH − AF x)/AE).

The handler shows advance sensitivity at fixed motion with rear filling, cap ejecting. On Mode II return swap the areas. For Mode III return use the transfer line and make-up balance in F2.329–330. Simultaneous measurements must refer to one state. Record the smallest uncertainty-adjusted margin, time and governing constraint. [Iannetti et al., Fig. 2 and Table 1](https://strathprints.strath.ac.uk/54597/19/Iannetti_etal_EACFM_2015_a_CFD_and_experimental_study_cavitation_positive_displacement_pump_benefits.pdf#page=5) used separate seat and chamber pressure channels. Bound the local minimum relative to each tap on PEAR.

### S04 · Useful opening

Let u be elapsed time divided by move duration T in ms. For move-average A in L/min the ideal unsplit Mode I quintic gives q = 30 A u²(1 − u)² (F2.419). Its steepest rising point satisfies 1 − 6u + 6u² = 0, so u = (3 − √3)/6, q = 4/9 of reference peak and the swept fraction 10u³ − 15u⁴ + 6u⁵ is 6.70%. Under constant absolute standard flow uncertainty, the first-order timing contribution is smallest there because it scales as 1/|dq/dt|. See [NIST TN 1297, Appendix A](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty). This reference requires 100% cap delivery, rigid liquid volume, complete filling and no bypass. Never normalise by a candidate's own peak.

With a validated confirmation time h, find the largest minimum of the approved lower branch envelope over permitted windows of length h starting on its rise. Set one timing marker strictly below this ceiling and above the worst validated quantification floor across builds. If no interval exists, revise the measurement method. Compare the first sustained crossing with the lower envelope using time-difference uncertainty. For a gross target V mL credit actual pre-marker forward volume Vpre. With t ms elapsed and t < T, remaining mean demand is 60(V − Vpre)/(T − t) L/min. Include reverse flow, storage and bypass once. A marker by itself cannot establish sufficient filling or timing.

### S05 · Opposing events

Use the first physical loss of isolation of the conflicting path and the last stable seat of its partner after rebound on one unwrapped clock. Check both directions, cycle boundaries and connected paths (F2.441). For gap G in ms, subtract expanded uncertainty U of that difference. The smallest G − U across required transitions is the demonstrated lower bound on separation at the stated coverage. A negative result cannot establish isolation. Confirmed forbidden overlap remains a separate breach. For active valves G equals measured command spacing plus opening delay minus closing delay. Include command jitter once. [Wang et al., Fig. 15](https://doi.org/10.1371/journal.pone.0140396.g015) found that in a different pump increasing spring stiffness reduced closing lag while increasing opening resistance.

A positive required gap needs its own settling evidence. The lower bound is the time from seating until all physical prerequisites are met and remain satisfied during the transition. Preserve disjoint safe intervals. With W ms from final seating to window end, V mL left to pass after unseating and installed ceiling B L/min, G ≤ W − 60V/B. This assumes immediate full flow. Intersect with pressure, partial-lift and useful-flow deadlines. For V = 71.43 mL and W = 342.86 ms (5 L/min, 70 bpm, 40% ejection, Mode I, no losses and seating at move start), the exact break-even B is 12.5 L/min. This has no allowance for a gap or ramp-up.

### S05 · Internal transfer

For each prohibited direction at a declared head, let A be assigned transfer and Vtr the transient already used, both in mL. Over the remaining T ms the mean seated ceiling is 60000(A − Vtr)/T mL/min before uncertainty. A negative remainder is already exhausted. Use T only to verified isolation in a stop. Separate valve leakage, plunger bypass, intended make-up and external containment. Never deduct leakage twice from a measured delivery ratio or assign the full net tolerance to every valve.

For maintained head collect mass over time with a blank and measured density. See the [NIST gravimetric measurement example](https://www.nist.gov/laboratories/tools-instruments/gravimetric-standard-liquid-micro-flow). For isolated volumes with constant calibrated compliances C1 and C2 (mL/kPa), transfer V lowers the differential by V/C1 + V/C2. Thus V = C1 C2/(C1 + C2) times the corrected pressure decay in kPa. This requires fixed position, one path, one direction and control of temperature, trapped gas, drift and fixture leakage. With two regulated pressures use collection. Validate the detection limit.

### S06 · Signed waveform and phase

Use an agreed trigger and plane. A relative lag magnitude t ms at H bpm introduces an unwrapped beat phase magnitude 0.006 H t degrees. Equal delays hide in relative phase so check trigger-to-peak timing too. Use mechanical harmonic 2 for the Mode II beat and retain harmonic 1 and both individual pulses to detect alternation. In a common W ms window, the difference in reverse volumes is bounded in magnitude by W × flow RMSE / 60 mL, using signed flow in L/min. Clipping the negative part cannot enlarge a pointwise error and mean absolute error cannot exceed root-mean-square error. Check onset, sign, duration and extra reversals separately (F2.478–484).

[Les et al., Fig. 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC3855240/) show different reversal behaviour at supraceliac and infrarenal planes using peak-aligned averages. Their traces cannot define the trigger delay. [Chong et al., abstract](https://pubmed.ncbi.nlm.nih.gov/12932151/) link sac pulse pressure to both inlet and outlet conditions under net type II endoleak flow in a separate model. Preserve physical propagation delays. Characterise both load boundaries.

**Joint allocation for review.** For each chosen EVAR output with agreed limit L, signed baseline error a, signed measured sensitivities cᵢ per unit change Δxᵢ, expanded uncertainty U and bounded interaction residual B, require |a + Σ cᵢ Δxᵢ| + U + B ≤ L over the supported range (extension to F2.493–494). Include waveform changes and directional transfers together. Vary controlled disturbances on calibration loads, then check combined changes on independent loads and remounts. No sensitivity is assumed. For a resolved harmonic the relative complex error squared is (g − 1)² + 4g sin²(δ/2), where g is amplitude ratio and δ is wrapped phase error in radians. Gain and phase consume one harmonic allowance. An unresolved harmonic supplies no reliable phase.

## Hydraulic acceptance · Study 06

Open **Valves → Eligibility → Hydraulic acceptance**. Expand each check for the measurement, proposed rule, open inputs and source. The seven checks cover the three valve questions, useful opening, seated isolation, waveform fidelity and external net delivery. The controlled S01–S16 workbook and C1–C10 hierarchy remain unchanged. The S numbers used here are matrix rows. The pump PDS uses its own identifiers.

**Decision record, 20 December 2026.** Keep acceptance provisional. PDS-PUMP-001 Rev 0.13, Table 1.1 P04, P05, OI-06 and Table 15.1 give no general pressure-drop allowance, valve backflow percentage or fixed closure delay. Treat pump backflow as a minimisation objective. A separately justified isolation or output constraint can still exclude an implementation. No valve, procurement route, limit allocation or score has been approved.

- **S04 forward differential.** Use installed, synchronised upstream minus downstream pressure in kPa for the required flow. During positive quasi-steady passive conduction after the opposite valve seats, test measured minus lower and upper minus measured inclusively. Also test measured minus the greater of zero and the separation threshold strictly (F2.413). Use the local absolute floor, drive bounds and shared branch balances. Preserve adverse transient gradients. An instantaneous differential alone does not quantify dissipation.
- **S04 onset.** Record first motion, detectable flow and sustained useful flow separately. Define a measurable threshold and persistence relative to an approved rising envelope. For a powered valve also record command time. Check filling over the complete pulse, including partial lift (F2.438, F2.684–688).
- **S05 closure.** With a common clock, subtract final stable seating time and the agreed physical guard from the earliest conflicting opening. Use actual conflicting paths for the selected mode. Check for reopening even after a positive event margin. A missing event or guard leaves the timing check unresolved. Confirmed forbidden overlap is a separate failure. Decision 26 and F2.441 apply directly to Mode I. The extension to other routes is proposed.
- **S05 reverse and isolation.** Integrate positive and negative magnitudes separately at each declared plane (F2.442–443). Keep closing, bounce, seated and other time windows disjoint. Record peak unintended reverse flow and duration. Check positive as well as negative transfer during hold and stop. Avoid counting the same leakage twice. ViVitro [PD-002, pp. 101, 103 and 111](https://vivitrolabs.com/wp-content/uploads/2014/03/Pulse-Duplicator-Manual.pdf#page=101) provides a measurement precedent. Its conventions do not supply an acceptance limit.
- **S03 and S06.** Confirm the selected rate and stable period before using the volume screen. Enter average gross forward and reverse mL per complete mechanical period at the external plane and expanded uncertainty of mean error in L/min. One beat applies in I and III, two in II. The allowance covers net tracking error and uncertainty together (F2.461–462). Retain both Mode II pulses. Check output pressure features separately and assess the unshifted signed waveform against the approved target at each arterial plane and the phantom inlet (F2.478–484).

**How to use the three calculations.** Choose a build slot and enter a trace reference naming the port, phase, test conditions and method revision. The view checks a single pressure residual, a timing residual and net delivery. It never writes a gate result. The signed margins should be positive in the permissible direction. For margin M and expanded uncertainty U at declared coverage, require M − U ≥ 0 for an inclusive limit or M − U > 0 for a strict one. A complete interval outside the permitted side is a breach. A straddling interval, missing limit or inadequate instrument is inconclusive. Account for covariance and time alignment in U. This is a proposed implementation of the [JCGM 106 §8.3 guard-band approach](https://www.bipm.org/documents/20126/2071204/JCGM_106_2012_E.pdf/fe9537d2-e7d7-e146-5abb-2649c3450b25#page=30). Review all instants independently of any recorded limiting value. A complete test protocol must address simultaneous coverage and extrema between samples.

**Export and retention.** Download study saves one working set of arithmetic inputs per build and case. Archive the JSON before changing events or replacing a trace. The export of the acceptance basis gives a blank review record with the selected case scales. It contains no invented observations. Use the formal eligibility workbook for disposition. The next decision is to agree the waveform references, guard, absolute floor, prohibited transfer states, uncertainty and independent validation cases before testing. Reopen if loading, valve orientation, assist, wet materials or hardware changes.

## Hydraulic review · Study 05

Use **Valves → Mechanisms → Hydraulics** for the four questions. Select a mechanism to see the observations, source location, test conditions, limitations and next liquid measurement. **Hydraulic means** opens the matched groups. Clicking the record IDs opens the supporting mechanism. The CSV exports preserve the identifiers in [hydraulics.json](valves/hydraulics.json) and the three new sheets of PEAR_Valve_Matrices_05.xlsx. The study file stores editable work locally. The workbook is a separate snapshot.

**Evidence boundary.** The 93 records include operating restrictions, timings, observations and catalogue values. Only 29 records contribute to 14 means across ten mechanisms. For each explicitly reviewed group, [hydraulics.js](valves/hydraulics.js) checks the mechanism, measurement, unit and distinct design keys. A published cohort mean counts once. Each group gets an arithmetic mean and observed range. Groups G04, G05, G11 and G12 repeat existing evidence in the general matrix. Never sum the counts from the two views. Keep analogue data at their original scale. An unknown test condition limits interpretation. Source ranges and pressure limits do not supply representative point values.

| Design question | Evidence | Consequence |
| --- | --- | --- |
| Does initial motion establish capacity? | H09–H11 give the two vertical lift settings and a separate full-stroke point. H12–H14 disagree over the catalogue coefficient. | Record both the return element and the opening state. Resolve the catalogue revision before estimating a pressure curve. |
| Can the valve sit on a plate? | H24–H25 apply the installation limits to both ½ in spring-disc records. H30 and H37 cover the hinged and twin-disc examples. | Keep incompatible layouts outside selection. A different carrier or line needs its own installation review and loss curve. |
| What does seat geometry change? | H42–H48 concern microscale reeds. H59–H60 give disjoint nominal 16 mm umbrella opening ranges. | Keep the ranges separate. Vary one carrier feature at a time and compare pressure, movement and return in the actual fluid. |
| Is faster closing enough? | H70–H73 report closing durations and leakage volumes for separate central-support designs. The faster closing one leaked more. | Measure timing, reverse volume during closing and leakage after seating independently. Do not treat these as timings for the 21 mm pair. |
| What remains open for powered valves? | H74–H81 distinguish the water rating from family response and conflicting screen units. H86–H87 report flow drift on small tubes. H90–H93 cover a two-position selector. | Confirm the inlet screen before introducing tracers. Check command-to-flow and loss after conditioning. Keep the selector excluded where both routes must close. |

**Proposed next comparison.** Fix one port, interface revision and upstream/downstream pressure planes. Record head, fluid batch, temperature, density, viscosity, tracer use, orientation and reversal rate. Calibrate and synchronise inlet and outlet pressure, signed flow, lift or position and command. Check timing error and resolution against the shortest event. Use a steady ramp, then repeat the intended rising and falling pulses. Record the full pressure–flow loop and the pressure at a predeclared, measurable flow onset. Repeat after remounting and on independent specimens. Reserve separate specimens or duties for independent validation.

Use the last seating event confirmed by motion or an independently established marker. With positive flow defined in the intended direction, integrate the magnitude of negative flow before and after that event separately. For L/min integrated over ms divide the numerical area by 60 for mL. Report total reverse volume and flag the split as unresolved if the seat marker cannot be supported. Check offset drift and flow uncertainty before labelling a small integral as leakage. Compare with signed net volume per cycle. The distinction follows the [ViVitro PD-002 manual, closing and leakage volume](https://vivitrolabs.com/wp-content/uploads/2014/03/Pulse-Duplicator-Manual.pdf#page=101). The proposed PEAR event markers require their own validation.

**Conditional bore interval.** Open **Port duty** in parallel Mode II at unit delivery. Set the current ID and rod ratio. The calculation fixes the rod OD from that case. Supply the trace and four independent whole-pulse bounds from F2.688 at the selected installation. Changing the case invalidates that link. The preview never substitutes group means or labelled valve sizes. Use only the matched measurement revision.

- The equal-volume reference peak in L/min is 15/8 times mean flow in L/min divided by the advance fraction. Each face is limited by the smaller of its inlet and outlet pulse bounds.
- For a positive rod OD the allowable imbalance lies between one minus rear capacity divided by the reference peak and cap capacity divided by the reference peak minus one. Intersect with the open interval from zero to one. Invert the limits using F2.691. A rear constraint may impose a maximum ID, while the cap may impose a minimum.
- The §2.56.12 arithmetic check uses hypothetical capacities of 33.00 and 32.70 L/min with an 8 mm rod, 7 L/min mean and 40% advance. It reproduces approximately 75.05–96.77 mm. These inputs are absent from the production viewer and are not PEAR design limits.
- The interval holds capacities fixed and omits an as-yet unagreed pulse imbalance tolerance. Recheck the pressure histories, absolute inlet floor, annular clearance, mechanical travel, faceplate seats, seal lands, fastener clearance and drive loads at every real candidate. Remain at the evidence stage until all applicable requirements have a reviewed basis.

## From mechanism to installed assembly

1. **Mechanisms** compares the 12 mechanisms with no scores. Select a row to see its supporting designs and study groups. **Source sheets** preserves the 102 original observations and provides the records used for the new means. Read the reported conditions and numbered references. Sources were reviewed on 20 December 2026. Catalogue values are indicative until the purchased variant, current drawing and conditions are confirmed. The drawings in the viewer are original schematics. The rotary selector is a two-position counterexample. A closed command in the assembly drawing does not prove physical seating.
2. **Morphology** covers the fixed cap inlet, cap outlet, rear inlet and rear outlet. Choose any of A17–A20. Try a pattern on a blank row or assign each element, interface and location independently. The “named example” applies only to the primary reference shown under the port. Alternate products in the data tables have separate records. Select “own design” to investigate a different part. Give each change of plumbing, carrier, variant, orientation, tolerances or control a fresh build revision.
3. **Port duty** uses the operating point at left and the delivery ratios in Spreadsheet. Capacity means the complete pulse bound in §2.56 for review. Observations are associated with one build and duty. Return to the same settings to see the earlier record. The cursor is exempt. Download each revision before changing the reference, fluid or trial. Blank evidence never establishes a margin.
4. **Eligibility** mirrors the 16 gates and 10 decision criteria in the team's PEAR_Valve_Eligibility.xlsx. See [review.json](valves/review.json) for the workbook fingerprint. For a complete build without a known contradiction, export a ten-cell CSV from Morphology and paste as values into Assembly C:L, rows 24–27 respectively. Keep the JSON for locations, forms, controls and evidence. Confirm the common passage by drawing and establish the case pack revision before entering Evidence. Eligibility is adjudicated in the workbook. A successful row export is only a transfer of inputs. Never infer a pass from the catalogue or a score from a missing reading.
5. **Project** provides an editable local work plan with separate zone, status, owner, date and evidence fields. Use the CSV for review. No remote task service is updated. Owners and review dates await assignment. The four phases adapt the [Design Council Double Diamond](https://www.designcouncil.org.uk/resources/the-double-diamond/) (CC BY 4.0). Return to requirements when a build reveals a missing limit.

6. **Procurement** separates the manufacturer variant from each supplier and seller SKU. Use **Exact products** to start a new offer for an existing design. Under **Supplier matrix** select **Edit** to record the terms or add a separate offer for the same product. Confirm the seller, unit of sale, lead time, dated quotation, delivery and UCL approval evidence. Listings alone establish none of these. The 17 commercial designs available for enquiry exclude three research records and the unsuitable two-position routing. No order is sent.

## Two decisions and their evidence

One mechanism can have multiple physical designs. Each design can have multiple quotations. The common key is the design ID. Keep supplier and quote details out of the engineering sample.

- **Mechanism data** come from [catalogue.json](valves/catalogue.json). The 26 selected observations cover 21 designs or study groups. [means.js](valves/means.js) forms 17 groups by mechanism, measure with units, declared conditions and evidence type. To extend the data, resolve aliases for identical designs before assigning an ID. Review matching conditions, units, source locations and configuration differences with the raw data. Repeated reports of one design count once. Conflicting values withhold the entire group until reviewed.
- **Statistics** use the sum of distinct design values divided by the number of designs, with the observed minimum and maximum. Nine groups have two designs each. The remaining eight have one observation each and no mean. M09 uses the two reported group means for each test, with equal weight per group. These are small descriptive samples. Ranges cannot substitute for manufacturing tolerances or uncertainty. Compare spring disc and hinged flap catalogue Kv only at their stated nominal size and water reference. Packages differ. Keep each umbrella size and retention method separate.
- **Design decisions** use the S01–S16 evidence for the intended configuration. Require at least two distinct eligible mechanisms for the same function before a mechanism scoring discussion. Two sellers of one product do not create competing mechanisms. For the bore and plate layout, carry forward a verified physical passage, full seat envelope and tolerance limits on a real implementation. Keep the measured pulse loss and reverse volume tied to its installation.
- **Procurement** starts with three [supplier listings](valves/leads.json) checked on 20 December 2026. Confirm both ½ in matches and resolve the ball versus guided-cone wording before relying on the third listing. Prices, stock, pack sizes and purchasing approval are unconfirmed. Divide units needed by units per pack and round up. Multiply packs by pack price and add delivery once per independent quotation, using the same VAT basis. Enter zero only for confirmed free delivery. Reconcile shared delivery when combining lines. Record fittings and fabrication separately.
- **Saving** uses `PEAR-valves-3`. Study 04 and 05 files remain readable with blank acceptance checks. Study 03 imports preserve previous pump settings, configurations, evidence and tasks, and start with the three unverified supplier leads. Save as a new study. Use **Export means** for the design data and **Export offers** for procurement. The separate PEAR_Valve_Matrices_05.xlsx workbook is a companion snapshot with editable offer lines. When transferring quotes use its input columns only. The workbook and viewer do not synchronise automatically.

## Morphological study

The four examples are hypotheses for comparison. All leave dimensions and the source of transfer make-up open. They supply no team choice. For specific restrictions consult the linked M-records in the viewer.

| Pattern | Inlet / outlet on each face | Question and decisive evidence |
|---|---|---|
| Flexible inserts | M07 / M08 | Does the duckbill supply the complete refill pulse after soak? Compare inlet pressure, lip recovery and reverse volume at matched installation and temperature. |
| Interchanged inserts | M08 / M07 | Keep the external case fixed. Measure the change in inlet margin and closure at both faces. Record the new mounting geometry and seal tolerance. |
| Commanded outlets | M07 / M10 | Keep inlet duty fixed. Evaluate whether independent outlet timing warrants its power, wiring, adaptors, delay and fault exposure. Check the common passage before testing. |
| Direct mounting conflict | M02 / M03 | The named GF 562 requires straight sections and Genebre 2415 excludes pump adjacency. Reject this installation. A separate line needs renewed inertance, bleed, load and service checks. |

The analysis follows [Ritchey, 2015](https://www.swemorph.com/amg/pdf/amg-4-2-2015.pdf), especially the pairwise exclusions. The implemented checks cover selected incompatibilities only. Additional examples are the Genebre 2430 and 2401 installation restrictions, passive-only control of a powered shut-off, the terminal positions of M12 and a direct hose at positive rod diameter. A change from a named example to an unspecified mechanism never confers eligibility.

## Calculation scope and merge routine

The branch `prototype/2-v2-pump-handler` is retained for repeated integrations from `research/2-v2-piston-pump`. Keep both after merges. Commit reviewed calculation changes with their checks first. Update the viewer in a following commit. No changes to the formal derivation, hardware dimensions, approved catalogue, weights or team decisions are implied here. The equations reference the separate review extract PEAR_Valve_Duty_and_Bore.pdf, pp. 255–262. The checked-in research note still ends at §2.55 on this base.

- F2.682–686 use the fixed stroke and the no-cruise quintic. Peak equals 15/8 times the move mean. The two deliveries in parallel share one sweep length over two beats. The calculated windows refer to commanded motion.
- F2.688 requires pressure and opening over the entire pulse. Use synchronous losses at the common speed peak for F2.692. Forces here are additional resistance magnitudes. The actual maximum may occur elsewhere. Do not add those losses again to measured chamber loads.
- F2.699–700 require the missing rod volume every return. Moving the replenishment junction changes branch duties. Recirculation can change measured delivery. The transfer rows remain geometric until the team documents this junction.
- The 16 gates and C1–C10 measures are held apart. Catalogue water, air and test-loop evidence does not establish BMF durability, safety, physiological fidelity or clinical validity. No dynamic simulation, hardware test or weighting exercise is part of this revision.

Edit the small sources in [valves/](valves/). Regenerate the marked viewer regions after each merge. The ordinary bundle step uses Python's standard library. See Studies 12 and 13 for figure regeneration. The arithmetic tests use Node. From this directory run

```sh
node valves/duty.test.cjs
node valves/means.test.cjs
node valves/hydraulics.test.cjs
node valves/acceptance.test.cjs
node valves/limits.test.cjs
node valves/opening.test.cjs
node valves/motion.test.cjs
node valves/dynamics.test.cjs
node valves/reversal.test.cjs
node valves/fidelity.test.cjs
node valves/pressure.test.cjs
node valves/waveform.test.cjs
node valves/drive.test.cjs
node valves/radial.test.cjs
node valves/obstacles.test.cjs
node valves/fit.test.cjs
node valves/pattern.test.cjs
node valves/plate.test.cjs
node valves/clamp.test.cjs
node valves/joint.test.cjs
node valves/clock.test.cjs
node valves/contact.test.cjs
node valves/sealmap.test.cjs
node valves/section17.test.cjs
python3 valves/flex_check.py /tmp/pear-flex
node valves/flex17.test.cjs /tmp/pear-flex/flex.csv
python3 valves/flex_report.py /tmp/pear-flex
node valves/stack18.test.cjs
python3 -B -m unittest discover -s valves -p '*18*_test.py'
python3 valves/fea18_pack.py /tmp/pear-fea-new
python3 valves/stack_report.py /tmp/pear-thermal
python3 valves/clock_report.py /tmp/pear-seat
python3 valves/contact_report.py /tmp/pear-seat
python3 valves/build.py
python3 valves/build.py --check --smoke
```

Open the temporary smoke-test HTML printed by the last command. It uses artificial records, intercepts downloads and reports pass or failure. It checks the hydraulic records, conditional ID and missing inputs, separation of offers from means, pack costs, legacy imports, profile navigation, images, case changes, assembly exclusions, the workbook row, signed margins, task data and JSON round trips. Keep it outside Git. For a release also review the live HTML visually and check the notebook on the target machine. If the catalogue or data contract changes, increment the study revision and plan how to migrate prior evidence.

---

## Study 02 · original viewer and calculation sheet


**19 December 2026 · Study 02**  
[Design docket](../DOCKET.md) · [Calculation note](../derivation/pump.pdf) · [Research notebook](../review.ipynb) · [Interactive HTML](PEAR_GUI_Review.html) · [Jupyter viewer](PEAR_GUI_Review.ipynb)

Download the HTML and open it locally, or keep the HTML and viewer notebook side by side and run both notebook cells. Use the blue Spreadsheet cells to edit the operating point. The live assembly shares a clock with the cycle plot. Press Play or drag the time cursor. The original research notebook remains separate.

![Parallel delivery on the moving 3D cutaway](PEAR_GUI_Preview.png)

| Selector | View | Controls |
| --- | --- | --- |
| A | Longitudinal section | Read valve direction and chamber activity |
| B | Orbit 3D | Set barrel opacity, rotate and zoom |
| C | Cutaway | Select assembled, transparent or sectioned geometry |
| D | Dual | Compare the orthographic section with the orbiting model at the same instant |

The opening view is C. Drag to orbit, shift-drag to pan and scroll to zoom. Double-click to reset. WebGL 2 renders the assembly. The section remains available without WebGL. The geometry is schematic, rod thickness is visually limited for port clearance and the external rod is cropped. Use the numerical table for dimensions.

## Editable calculation sheet

The MAN live piston and lead-screw calculator informed the blue input and linked results layout, pressure conversion and lead comparisons. The viewer adds V2 routing, parallel holds, chamber delivery ratios and transfer accounting. No MAN example bore, working pressure or load is preset. Default lead is 12 mm per revolution with direct coupling.

Select any cycle row to move the time cursor. Use Lead sweep to apply a different lead and Position to RPM to compare opposing sweeps at the same position. Copy table transfers a snapshot. Save case and Load case store input settings in JSON without writing into the Python kernel. Keep the original measurements separate from any saved scenario.

The Inputs sheet uses prescribed face pressures on each moving sweep. It adds translating inertia and signed sliding resistance to the hydraulic load. The displayed ideal motor torque omits rotating inertia, losses, stiction and hold forces. The 401 time samples show geometric demand. The two delivery ratios apply to the volume accounting.

## Checks and open questions

The mesh and shaders ran on Mesa OpenGL ES 3.2. The 2D fallback and controls were exercised with a simulated document. A further 162 combinations checked the sheets, load signs, phase mapping and saved-case round trips. Playback in the target notebook browser and physical behaviour still need testing.

The screenshot is an illustrative case at 5 L/min and 70 beats/min with a 40% systolic fraction and a rod-to-cylinder diameter ratio of 0.20. It sets no dimensions or duty requirement. The viewer is a design prototype. This branch retains the existing research notebook and calculation modules.

## Workspace

| View | User action | What to inspect |
| --- | --- | --- |
| Cycle | Play, pause, step between phases or drag either time cursor | Which valve is conducting, the plunger position and the instantaneous flow at that same time |
| Compare | Select a timing split or supply a physical bore | Largest demand at any port, travel, and loss scale per unit coefficient |
| Assembly | Inspect the rod gland, piston seals and six-bolt endplates | Possible mounting conflicts for a future dimensioned assembly |
| Model review | Check the assumptions behind an output | Which quantities come from ideal motion and which require measurements |

Keep mean external flow, target heart rate, systolic fraction, plumbing and rod ratio visible. Both bores start unset. A physical valve passage may be entered in mm or inches. Cylinder ID sets travel for the selected ratio. A larger port reduces the reference loss scale. It cannot demonstrate that a check valve opens fully. A common flowmeter reading belongs at its own measurement plane. Velocity is derived if required.

## What is already established

- [Sections 1.8 and 2.1–2.5](../derivation/pump.pdf) define stroke, beat accounting, chamber areas and the external volume target. The preview defaults to unit delivery ratios. Change them independently in the sheet.
- [Section 2.14](../derivation/parallel-duty.tex) gives two deliveries over two beats. The after-delivery holds occur at TDC and BDC. The current notebook motion helper has no dwell. The preview applies the quintic separately on each moving interval. Transfer uses the rod as stage 1. The positive deficit is the magnitude of the negative signed balance in the docket. It is displayed separately from conditional gross delivery.
- [Section 2.32](../derivation/common-bore.tex) relates flow to common physical bore. The coefficient scale uses the density reference in [Section 2.11.7](../derivation/filling.tex). Retain a blank result until a passage is supplied. No supplier, loss coefficient or pressure allowance is assumed.
- [Sections 2.17–2.31](../derivation/pump.pdf), [Section 2.33](../derivation/port-pressure.tex) and [Section 2.34](../derivation/fill-floor.tex) motivate future pressure and drive views. Keep piston alone, inlet assist and outlet assist as separate cases. Use synchronised inlet, outlet and chamber pressures, motor limits, actual port characteristics and conditioned fluid data before reporting margins. A pressure threshold, valve movement and detectable flow are three separate events.

## Verification and decision boundary

The offline preview was checked over 243 combinations of three modes, three timing splits, three rod ratios, three flows and three rates. Each had 401 sample times including reversals. The reference used the branch's Python motion and routing helpers, with separate intervals for the parallel holds. Integrated demands, timing, signed direction, binary routes and the transfer shortfall were checked. The numerical agreement concerns the chosen ideal equations. The animation makes no claim about real valve lift, loop pressure or clinical outcomes.

The opening screen uses parallel mode to expose both pulses and both holds. The rod slider range is a display choice. Assess the design by finding the limiting port, seeing the refill deficit and distinguishing requested and measured waveforms.

## Next research integration

Use one Python calculation path to produce a time-indexed cycle, events and case metadata. Pass the arrays to the notebook view when inputs change. Use a single playback clock to update the piston, valve state and chart without requesting a new solve for every frame. Preserve all event times and test the interpolation around closure and dwell boundaries. Keep input values, units, source, model revision and solver settings with each saved case.

Evaluate [Jupyter Widgets](https://ipywidgets.readthedocs.io/en/stable/examples/Widget%20List.html) for numerical input, [anywidget](https://anywidget.dev/en/getting-started/) for the linked viewer and [WebGL 2](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API) for an optional interactive 3D section. These are candidate interfaces. Measure solve time, transfer cost, frame time and interaction latency on the target machine before deciding on C++ or a native OpenGL window. Profile each cost independently. The engineering review still needs bench measurements and separate validation cases.
