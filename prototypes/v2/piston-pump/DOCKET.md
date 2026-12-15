# V2 pump design docket

[Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2) · 15 December 2026 · Design discussion in progress

## Decision 01 · Manually reconfigurable cylinder

**Agreed on 15 December 2026.** Use two perpendicular endplates, at least one inlet and one outlet on each, a moving rod through the rear plate, and manual hose and blanking-cap changes. Two wet modes use the same piston. A single stroke is one sweep. A full stroke or cycle comprises both sweeps. The cardiac names describe flow functions only.

**Working conventions.** BDC is maximum cap volume. TDC is minimum cap volume. The physical datum stays fixed if the hoses are swapped. In direct transfer, number by stage, with O₁ feeding I₂ on the same cylinder. For the other modes, stage 1 is the cap. In single action the two rear liquid interfaces are inactive and the rear gas space can breathe through a vented blank. The rod remains free to move. A sealed gas volume needs its own pressure model.

| Configuration | BDC to TDC | TDC to BDC | Circuit delivery |
| --- | --- | --- | --- |
| Single, dry rear | 0010 | 1000 | O₁ |
| Direct, cap supplies rod | 0110 | 1001 | O₂ on return |
| Direct, rod supplies cap | 1001 | 0110 | O₂ on advance |
| Parallel, shared inlet and outlet | 0110 | 1001 | O₁ and O₂ alternately |

The ordered vector is (I₁, I₂, O₁, O₂). At most two liquid valves may be open. The ideal model opens only one per moving wet chamber and selects 0000 at rest. Actual check-valve motion needs testing. See [working note, pp. 5–8](derivation/pump.pdf).

**Direct transfer is a design case under review.** No reservoir branch or bleed is assumed. Let D, d and S denote bore, rod diameter and one-way travel in a common unit. The cap demands πD²S/4 when the rod end supplies π(D²−d²)S/4. The shortfall relative to cap demand is (d/D)². Reversing the transfer changes the sign of the absolute residual. The receiving annulus then sees a relative surplus d²/(D²−d²). Changing timing alone cannot restore the missing volume. The geometric fraction is independent of stroke. The pressure response depends on the absolute volume and the connected compliance. A rigid, fully flooded, leak-free connection is incompatible with unequal moving areas. Keep the PDS mean flow allowance separate.

**Modelling choice.** No dimensional example or acceptance threshold sets the design. Use the [symbolic derivation](derivation/pump.pdf) and [normalised notebook](review.ipynb) to investigate the geometric bound and the pressure and periodicity conditions. Hardware sizes in unit tests only serve arithmetic checks.

**Open decisions.** Determine the allowable pressure range at each port and the flow error allocation. Measure the transfer line pressure–volume relation and establish how balance is restored over a full cycle. Compare equal-area or replenished arrangements only if needed. Confirm the requested cycle rate, external pulse rate and waveform for each configuration.

## What the V2 brief fixes

| Starting point | What remains to prove |
| --- | --- |
| Lead screw and variable stroke | Confirm actual lead, mechanical travel, motor curve, gearbox, driver limits, backlash and moving inertia. |
| Double-acting capability with faceplate valves | Start with two ports per face. Compare direct threads, recessed seats and replaceable cartridges against one common pressure-loss and service envelope. |
| Six-bolt clamping baseline | Check preload retention, plate bending between bolts, seal compression, port ligaments, tool access and fluid compatibility. V1 leakage alone does not establish the mechanism or the adequacy of six bolts. |
| Model before Fusion | Preserve V1 as a comparison. No V1 bore, ring, safety allowance, duty corner or purchasing line is adopted automatically. |

## First experiments and design consequences

| Question | Inputs to vary or measure | Decision and observable |
| --- | --- | --- |
| Can the loaded circuit deliver the intended trace? | Paired mean flow, rate, phase durations, target plane, inlet head, line losses, fluid density and viscosity at temperature, trapped air, phantom and downstream compliance, resistance and branch split | Record synchronised position, both chamber pressures, signed flow and pressure at the phantom. Compare volume, shape, timing and intended reversal. |
| Which port limits filling or delivery? | Flow in all four ports by phase, opening pressure, pressure drop at partial and full opening, closure delay, orientation, reverse volume, residual cavities | Identify inlet and outlet limits separately. Compare direct-mounted valve candidates and fittings at the same duty. |
| Why did the V1 assembly resist motion? | Compare drive only, guided rod, rod with gland, and wetted piston assembly at controlled alignment, temperature, differential pressure, direction, speed and dwell | Record breakaway and running force, external leakage and inter-chamber bypass separately. Compare matched conditions before attributing a difference to a seal. |
| Can each interface be made repeatedly? | Measure bore taper, ovality and finish along travel, rod runout, coaxiality, groove root and width, edge finish and actual ring section | Compare turned piston, guided replaceable rod gland and factory-matched cylinder set. Keep static face sealing distinct. |
| Can the joint remain sealed? | Measure flatness and face separation around the bolt circle, actual compression and leak location before and after cycling | Compare plate thickness, stiffening, bolt circle and static gland geometry. Establish approved test and pressure limits before pressure testing. |
| Where is drive margin smallest? | Signed chamber force, friction envelope, mass, rotation, speed–torque curve, RMS duty, screw support, rod buckling and end margins | Assess peak travel, high-speed reversal, loaded thermal operation and abnormal stop as separate cases. Compare measured force, position and current with predicted intervals. |

The project reference is 5 L/min at 70 beats/min. The historical notebook uses 75 ejections/min per path. Preserve that example for regression only. The PDS covers compatible points over 2–7 L/min and 40–180 beats/min. Establish a table of paired cases with inlet and outlet loading, temperature, waveform and tolerance before sizing. Do not implicitly require every combination. See P1–P4 in the derivation.

## How a valve sets the bore

1. Screen each active port for mean and instantaneous demand. Compare measured total pressure loss, reverse volume and timing under stated fluid and orientation conditions. A hydraulic equivalent diameter alone cannot locate a drill centre.
2. Extract the physical flow opening, thread and counterbore diameters, insertion depth, body envelope, wrench sweep, hose bend and removal path from a dated drawing. Check the cap and rod plates separately. Equation (4.1) is the simplest rod-end layout.
3. Check both faces against the bore projection, gland, static seal, bolt heads, nuts, washers, required material between holes and CNC tool access. Recesses affect dead volume and end travel. A larger plate can free external space while the internal ports still interfere.
4. Use the largest applicable minimum as the lower bound. Enumerate stocked tubes and matched sets above it, including dimensional tolerances. Recompute travel, chamber volume, screw limits, force and fit for each candidate.

The valve matrix should separate mandatory constraints from preferences. Use **pass / fail / unknown** with a reason, source, drawing revision, test conditions and units per constraint. Only rank evidenced feasible combinations by agreed preferences such as cost, lead time, cleanability, replaceability and machining effort. Vary the weights before selecting a winner. Leave weights and stock availability open until reviewed.

## Manufacture and procurement

| Route | Engineering opportunity | Evidence that could change the choice |
| --- | --- | --- |
| Stock barrel, turned plunger and rod, milled plates | Control lands, grooves and shoulders from a common turning datum. Machine ports and bolt circle from the bore datum. | Can the workshop achieve and measure bore finish, groove corners, thread runout, alignment, flatness and available depth without distorting the tube? |
| Matched cylinder, piston and gland | Retain a known mating pair if the native seals and end fittings work in this circuit. | Obtain drawings, material and lubrication data, allowable fluids, breakaway in liquid, usable stroke and service instructions. Confirm faceplate adaptation preserves guidance and seal travel. |
| Matched tube and piston with custom end units | Retain the sliding interface while providing four accessible ports. | Check tolerance data at the new ends, replacement seal access, usable travel, external load path and the cost of adaptation. |

A nominal bore request is a preference. Try both fixed-stock and fixed-ring searches [S1]. Pair stock ID/OD with a piston seal and groove, a rod and rod gland, and a static end seal. For each interface check tolerance extremes, swelling, clearance, fill, squeeze, extrusion gap and achievable finish. Apply wall strength, stiffness, end support and machining constraints independently of ring size. A face seal may set a minimum support width. It cannot determine wall strength.

Return the nearest feasible assembly, the deviation from the request, the nearest rejected option with its reason and the evidence still missing. Report **no verified match** if required data are absent. Preserve the selected supplier, part number, material, drawing revision, stock date, currency and lead time. Do not alter a committed part silently when the catalogue changes.

## Model and CAD boundary

- **User controls** include duty case, routing, waveform family and timing, manufacturing route, preferred bore or fixed stock reference, and selected hardware. Keep optional locks explicit.
- **Catalogue and measurements** include tolerances, seal sections, process limits, fluid properties, motor curves and actual clearances. Record units, source, date and uncertainty. A missing value is not zero.
- **Derived outputs** include required travel, minimum inside length, cut length, groove profiles, component interfaces, feasibility margins and rejection reasons. A changed input invalidates dependent results.
- **Fusion handover** should contain only stable interface dimensions and named profile data. For turned parts export ordered axial and radial coordinates relative to a shared datum with fillets and a centreline. For plates export datum-centred hole/seat tables with angular references and side of machining. Generate sketches from these data. Keep performance calculations in Python.

## Verification and handover

The next implementation should attach an equation reference, units, source and limiting test to each function. Preserve raw test traces separately from fitted parameters. Check timing convergence, periodic state, integrated port volumes, force signs, energy and uncertainty before trusting dynamic predictions. Reserve new load and speed combinations for independent bench validation. Agreement at the pump outlet does not demonstrate an accurate phantom waveform or a clinical outcome.

Use [the source register](derivation/pump.pdf) for P1–P5, E1–E2 and S1–S2. The three V1 problem reports and preferred architecture are project observations from the V2 briefing. Specific suppliers, available machine capability, acceptable leakage, proof limits and supplier tolerances remain unverified.
