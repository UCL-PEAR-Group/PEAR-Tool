# V2 pump design docket

[Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2) · 15 December 2026 · Design discussion in progress

## Start with one complete cycle

Draw the circuit with the piston moving towards the cap. Then reverse the motion. Mark which fluid goes to the phantom, which returns to the reservoir and where any displaced volume can accumulate. Give every target a measurement location and a sign. These are the open alternatives in the [working note](derivation/pump.pdf), pp. 1–2.

| Case | Advance | Return | Question that could rule it out |
| --- | --- | --- | --- |
| Single action | Cap delivers | Cap fills | Can the other chamber breathe or recirculate throughout travel? |
| Separate paths | Cap delivers, annulus fills | Annulus delivers, cap fills | Can both paths accept the imposed timing and unequal volumes without cumulative drift? |
| Joined outlets | Cap feeds common line | Annulus feeds common line | Can the loop produce the desired pulse shape with two ejections per cycle? |

For switchable hardware, document which ports change between modes, the state of residual liquid or air and how the unit is primed. An inactive connection needs a defined boundary. A plugged liquid-filled chamber is incompatible with the rigid, incompressible baseline. A stored fluid volume can absorb a transient difference but needs a long-term balance.

**Decision 01 is open.** Record the intended routing, required operating modes, any manual changeover, full mechanical cycles/min, target pulses/min and whether flow refers to each line or their sum. Check phasing between pulmonary and systemic paths. Revisit if averaging conceals unequal alternate pulses or changing reservoir levels.

## What the V2 brief fixes

| Starting point | What remains to prove |
| --- | --- |
| Lead screw and variable stroke | Confirm actual lead, mechanical travel, motor curve, gearbox, driver limits, backlash and moving inertia. The historical 8 mm/rev calculation is an example. |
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
