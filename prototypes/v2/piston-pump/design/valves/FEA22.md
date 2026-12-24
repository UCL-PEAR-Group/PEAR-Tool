# Study 22 · Faceplate comparison guide

**Purpose.** Compare installed faceplates for a specified pump duty and produce evidence for the integrity review. The [analytical model](../GUI_REVIEW.md#local-faceplate-forces-and-fea-comparison--study-22) and the assembly use matching sector boundaries. There are two distinct FE tasks. The rigid benchmark tests the force calculation. The physical assembly investigates flexibility, local loss of contact and seal motion. The tools never start a solver. The prototype has no qualified pressure, preload or leakage prediction.

Use Python 3.9+ and Node.js 18+ in the design directory alongside [the HTML viewer](../PEAR_GUI_Review.html). No third-party Python packages are needed. The optional ODB reader requires Abaqus Python 3. Keep one folder per simultaneous event and comparison basis. Use new output names. Archive the raw study, input decks, logs, material data, meshes, load histories and unedited result files externally.

## 1 · Choose the comparison before looking at results

| Proposed contrast | Change | Hold constant | Inspect |
|---|---|---|---|
| Six versus eight fasteners | Count and resulting pitch | Common geometry, clock datum, duties and total service tension at each end | Mean land pressures, worst opening between bolts, valve access and hole webs |
| Six versus six rotated | Clocking only | Per-bolt pattern in a declared physical frame, pressure, hose loads and stack | Valve-side gaps and removal access |
| Uniform versus thicker plate | Net stock and resulting grip | Count, clocking, material, fluid boundaries and applied load policy | Opening, grip, joint stiffness, mass and thread engagement |
| Uniform versus local bosses | Boss geometry | Same plate stock away from bosses and same protocol | Deflection either side of recesses, bearing support and machining access |

These are candidate contrasts from Studies 16–18. No sample dimensions are defaults. If a change requires a new thread length, carrier or bore, record a coupled redesign. Recalculate Studies 14–21 before attributing a difference to an individual factor.

1. Under **Joint**, enter both drawings and simultaneous load rows with matching case labels. Local angles are viewed from outside. For shared ties use the same pitch circle and count, with rod angle = 180° − cap angle modulo one pitch. Keep the same physical tension on both ends in mirrored order. Keep independent sets separate.
2. Specify the retention type, O-ring with hard stops, bore, barrel OD, groove geometry and real exclusions. Retain the selected valve envelopes and supporting lands. Record thickness and modulus for comparison. Gaskets, interrupted supports and interfaces with different foundation stiffness need a different reference.
3. Under **Seal uniformity**, select the event and enter its source on each end. Use the service bolt tensions and additional ring reaction in N/mm that excludes thrust already counted. Provide uncertainty separately. Missing values can leave the analytical prediction blank for an installed-policy plan. Zero is an explicit observation or assumption. Torque bounds alone do not specify the tension at a later event.
4. Expand **Compare faceplates with FEA**. Use extra probe angles for the edges of recesses, bosses or support changes. A service-envelope direction only suggests a ray. Check actual CAD geometry. On **Cap face** enter a unique design ID, common protocol and comparison basis. Use **Both faces · FEA plan** and separately **Download study** before modifying the design. Record the protocol revision, temperature history, material conditioning, supports, datum and tightening sequence outside the ID.
5. For **Same total service tension**, supply all planned tensions on both ends. The comparison checks equal totals across designs. To isolate count, use a consistent distribution and declare any deliberate imbalance. For **Installed preload policy**, use the intended tightening sequence and admissible preload range of each assembly. Record the resulting service tensions. Never prescribe both adjustment and force in the same degree of freedom.

Prepare all variants for the one event together. Replace the filenames below with the downloads.

    python3 valves/fea22.py prepare comparison_A baseline.json revision_B.json

This creates an initial, unweighted comparison.csv, a criteria.csv and numbered variant folders. Each folder has an archived plan, the physical bolt map, hard-land predictions, probe coordinates and three sets of result templates. The index checks for changed or lost variants. Protocol, event, end pressures, axial loads, moments and load policy must match. Confirm mounting, phase, chamber routing, temperature and the meaning of the datum manually. Same names alone cannot establish equivalence.

### Material substitutions · Study 23

Use **Joint → Materials and thickness** before exporting. For a controlled comparison, specify which plate, cylinder, fastener or seal material changes. Keep the fluid, conditioning, temperature history, design limits and duty comparable. Run separate protocols for short-term and sustained behaviour. Treat changes of section, surface finish, grip and washer support as recorded design changes.

The plan retains material sources and inputs by end. The per-design material_limits.csv gives the modulus and bending demand at the chosen net thickness and the thickness needed under each ideal support. Its load case is the largest absolute pressure across the design rows. The selected FE event can differ. Check that the full pressure envelope is consistent between designs. Missing inputs stay blank. Older plans have no material record.

The comparison reports rigidity, ideal thickness thresholds, mean bearing limit, thermal change per tie and review flags. **S10 remains open.** Provide material and contact definitions in the 3D assembly from verified data, including creep or relaxation where relevant. Compare a controlled material substitution at fixed geometry first, then a resized combination. Do not use the arbitrary spring stiffness in the following benchmark as a material property.

## 2 · Verify the analytical reference first

The benchmark uses a local rigid plane per face. Only translation along local Z and rotations about X and Y are free. Pin nodes have bilateral axial springs with stiffness equal to a common foundation modulus times the represented land area. The resultant compression R and pressure first moments X and Y correspond to applied loads −R, −Y and +X on reference degrees 3, 4 and 5. This applies the free body once. The pressure field is checked indirectly using the discrete reactions.

Choose a positive **numerical** foundation modulus in N/mm³ to keep displacements and rotations small and resolvable. Substitute it for K below. It is independent of the fastener nut factor. Each face needs a complete positive full-contact prediction. Confirm bilateral contact and review the separate uncertainty bound.

    python3 valves/fea22_benchmark.py baseline.json benchmark_A --stiffness K

Six independent Abaqus/Standard inputs result for two faces, with 2, 4 and 8 radial cells per land and 4, 8 and 16 angular cells per sector. Use copy directories for data checks and solve only when authorised. Record the Abaqus release, input identity, warnings, convergence, final frame and output precision. Transfer signed U3 in mm from every pin in each completed CHECK step to a copy of observed.csv. Preserve all generated files.

    python3 valves/fea22_benchmark.py benchmark_A residuals.csv --review filled.csv

Inspect signed force residuals by sector and land plus whole-face force and first moments. Set tolerances before the solve and examine convergence across all meshes. An unloaded or tensile spring violates the full-contact premise. The numerical displacement scale says nothing about physical gland motion. These decks cannot distinguish bosses or predict leakage.

## 3 · Prepare a separate, physical assembly model

Build the full circumference from the current CAD with plates, valve recesses, fittings, actual grip, bearing footprints, tube, rod support, both seals and each physical fastener once. Use measured or independently justified elastic, thermal, time-dependent and seal behaviour. Partition both solid lands at each sector boundary. Define local axes and create matching material probes on the groove floor and facing surface. The probe radius is half the groove mean diameter. Use the undeformed transverse centre as origin, global +Z outward at the cap and +Y up on both ends. Rear local x reverses. Ensure the probe pairs really measure the selected gland height.

| Stage | Action | Retain |
|---|---|---|
| Datum | Seat with the assembly sequence. Vary low, high and uneven initial pretension within the proposed cases. | Actual gland height relative to Study 19 and per-bolt forces. Use a consistent seated datum for motion. |
| Lock | Hold the tightening adjustment and permit the tension to respond to service loads. | Changes in clamp, support reaction and barrel strain. |
| Service | Apply actual wetted tractions, paired chamber pressures, hose reactions, moments, temperatures and supports. | Both face balances, wall cut, bolt forces, land reactions and areas, relative gland motion, ovality and alignment. |
| Return | Retain the unloaded, cooled and dwell states as separate matching cases. | Residual load, opening, settlement and relevant cyclic extremes. |

Keep every pressure action, support load, seal force and thermal change in the free body exactly once. If contact generates the ring force, extract it afterwards. Never add a duplicate line load. The current comparator assumes an additional centred ring reaction and concentric complete lands. Extra support moments, eccentric seal resultants, shear moments or substantial rotation require a reconciled free body. Investigate residuals before using model discrepancies. Use the earlier Study 18 tools for barrel deformation and bore form.

## 4 · Return matched data

Fill criteria.csv **before** analysing results. The first two tolerances cover the axial force residual in N and each first-moment residual in N·mm. The next two are medium-to-fine maximum changes in N and µm. The fifth bounds the deviation from the controlled service total in N for the equal-total comparison. Record the source. These are numerical review criteria, separate from physical seal limits. Keep a positive tolerance for each quantity. Use consistent units and decimal points.

For each variant and each mesh, preserve all design, case, face, sector and probe identifiers. Use the same job for both ends and distinct jobs for the three meshes. Return compression and bolt tension as positive magnitudes.

| File | Data to transfer |
|---|---|
| faces.csv | Job, representative local mesh dimension in mm, additional ring force in N and two first moments of the **solid land** pressure in N·mm. Use X = integral of x times compression and Y = integral of y times compression. Supply a justified simultaneous opening uncertainty in µm, independent full-circle slope bound in µm/degree and evidence reference. Missing bounds leave coverage open. |
| sectors.csv | Loaded tension at the chosen bolt section, integrated inner and outer normal reactions in N and their respective contacting projected areas in mm². Integrate one side once. Use the same physical section tension for a shared tie on both records. Partition boundaries exactly once, excluding fluid and ring. Check the raw contact maps for small unloaded patches. |
| openings.csv | One signed relative gland movement in µm for every probe. Positive opens. For matched material points take 1,000 × outward Z sign × change in (plate U3 − barrel U3) from the seated datum in mm. Preserve the same reference as the Study 15 movement limits. Correct any datum offset before comparison. |
| map.csv | Optional per-mesh mapping of probe IDs to plate and barrel instance names and node labels. Check transverse coordinates against probes.csv. An independent solver can supply the same signed movements directly. |

For an Abaqus job with general static steps, complete the map, keep the matching completed .sta with its .odb and substitute the actual step names and justified transverse tolerance in mm.

    abaqus python valves/fea22_extract.py job.odb map.csv SEATED DUTY measured.csv --xy-mm TOL

Check the output against the correct design, case and mesh. Pair separation alone does not verify the target position. Put a checked copy of measured.csv in the corresponding openings.csv. For significant sliding, finite rotation, a changing axis, remeshing or nonmatching points use a validated mapping method instead. Extract bolt and contact fields from the physical model separately. Contact area conventions are solver-dependent.

    python3 valves/fea22.py review comparison_A review_A

* **sector_check.csv** separates planned force from a recalculation using actual FE tensions and ring force. Discrepancy is FE minus matched prediction, in N. A nominal non-positive analytical pressure suppresses that discrepancy. Inspect area fractions and any redistribution separately. Nominal mean pressure divides the force by the full geometric area, including unloaded regions.
* **mesh_check.csv** records per-face force and moment residuals, maximum changes over all matched forces and probes, extreme opening locations and peak bolt reserve. The checker requires decreasing mesh size and checks convergence against the stated limits. Mesh checks alone cannot establish convergence of contact, step size, time, angular sampling or stress concentrations. Refine those separately and preserve the results.
* **comparison.csv** gives one row per face and design. It carries the torque screen and joint flags separately from numerical checks. Whole-circle margins reuse Study 16 by adding station uncertainty plus slope × half the maximum unsampled angular gap to each observed extreme. A missing bound stays open. Review the worst face, location and duty across all case folders. Retain sign and uncertainty. Overlapping uncertainty intervals leave an ordering unresolved.

The review exits with code 2 for incomplete data or flagged numerical conditions. A zero code records the checks only. Review design flags, loading assumptions, contact area differences, local strain, opening, proof, fatigue and physical limits independently. Numerical data alone cannot close S09. Check fit and tool access under S08, material compatibility under S10 and liquid loss and air ingress separately under S11. Reserve independent assembled specimens and duty states for validation. Keep evidence at the installed-design level. No physical measure here supplies a valve-mechanism score, a cost or a demonstrated life. The controlled eligibility workbook remains authoritative.

## Method references and scope

* Abaqus documents [pin-node rigid bodies](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-rigidbody.htm), [spring definitions](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-spring.htm) and [SPRING1](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEELMRefMap/simaelm-r-springlibrary.htm). The benchmark is a project verification model.
* Abaqus describes [bolt loading and holding the adjustment](https://docs.software.vt.edu/abaqusv2026/English/SIMACAECAERefMap/simacae-c-advboltloadsunderstand.htm), [nodal output directions](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEOUTRefMap/simaout-c-dboutput-nodaloutput.htm) and [field values](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKERRefMap/simaker-c-fieldvaluepyc.htm). Validate extraction on the chosen release before interpreting any result.
* [Jaszak et al., Materials 15, 4354 (2022)](https://doi.org/10.3390/ma15124354), abstract, motivates checking bending and circumferential nonuniformity. This is a gasketed pipeline, with no transferable PEAR leakage threshold. [Materials 14, 2353 (2021)](https://doi.org/10.3390/ma14092353), abstract, illustrates separate bolt calibration and measurement. No material or loading values were taken from either study.
