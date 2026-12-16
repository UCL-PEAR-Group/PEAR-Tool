# V2 valve mechanism matrix

16 December 2026 · [Decision 10](DOCKET.md) · [Pressure and bore derivation](derivation/pump.pdf), pp. 34–40

**Decision in progress.** All three modes must cover 2–7 L/min net external flow at compatible loads. The same test conditions apply to every mechanism. The inlet and outlet can have different solutions. No bore, trial pressure allocation, pulse shape or valve has been adopted.

## What each port has to do

| Mode | Advance | Return | What can rule a solution out |
|---|---|---|---|
| I · Single | Cap ejects | Cap fills | The two ports cannot pass the required cycle volume in the time available. Include both directions, even with unequal phase lengths. |
| II · Parallel | Cap ejects while rear fills, then hold at TDC | Rear ejects while cap fills, then hold at BDC | The two simultaneously open ports exceed the available drive force together, or the alternating waveform misses its target. |
| III · Rod to cap | Rear fills while cap ejects | Rear outlet feeds cap inlet | Both transfer valves and the line must work in series. First establish where the rod-volume deficit goes in a periodic solution. |

## Timing comparison at fixed mean delivery

[Decision 13](DOCKET.md) compares all three rows at each compatible rate. Ratios list systole first. These Mode I peak lower bounds use 7 L/min net mean, a periodic cycle with no bypass or external leakage, and positive flow confined to the assigned phase. The [timing table](derivation/phase-cases.csv) gives the multipliers for other mean flows.

| Systole to diastole | Inlet lower bound (L/min) | Outlet lower bound (L/min) | Shorter window |
|---|---:|---:|---|
| 40:60 | 11.67 | 17.50 | Ejection |
| 50:50 | 14.00 | 14.00 | Equal |
| 60:40 | 17.50 | 11.67 | Filling |

Record the measured forward interval and signed volume for each port. These values are rounded arithmetic bounds with no reserve. The installed port may need greater capacity. In Mode II the valve on the larger displacement side can exceed the Mode I bound when each sweep occupies only the systolic interval. In Mode III use the actual volume through each port. See [Section 2.13](derivation/phase-cases.tex) before selecting a common bore.

## Parallel delivery with a dwell after each sweep

Apply [Decision 14](DOCKET.md) and [Section 2.14](derivation/parallel-duty.tex). Each chamber has one filling move and one delivery move per two beats. Compare the individual ports with their own available pressure. The table identifies the pair to check simultaneously on each move.

| Move | Outlet | Inlet | Following hold |
|---|---|---|---|
| Advance | Cap O₁ | Rear I₂ | TDC |
| Return | Rear O₂ | Cap I₁ | BDC |

At 40:60 and 7 L/min mean, the cap-port peak lower bound is $17.5 b_c$ L/min and the rear-port bound is $17.5 b_r$ L/min when positive flow stays within each move and both chambers balance separately. Each factor is the chamber's net delivery per cycle divided by the mean volume per beat. Calculate the factors from individual branch measurements or (F2.133). Equal efficiency is a comparison case only.

Record onset delay at both outlets and any flow during dwell. With flow outside a move, use the actual forward duration and net volume per port. Check each candidate against both simultaneous pressure loads and the waveform at the phantom before ranking.

## Inlet checks before ranking

Use [Section 2.11](derivation/filling.tex) of the [calculation note, pp. 46–49](derivation/pump.pdf) for the single wet chamber. Keep a separate result for each inlet and duty. Missing evidence remains unknown.

| Check | Inputs to retain | Decision |
|---|---|---|
| Pressure threshold | Outlet sealing, local pressure difference, first lift where observable, first sustained forward flow and plunger position | Can the passive inlet reach its opening threshold before the chamber reaches its limit? For an actuated valve measure the commanded opening and its delay. |
| Pressure during filling | Chamber floor including return force, local pressure minimum inside the port, absolute datum and uncertainty | Record the smaller pressure margin and when it occurs. A downstream measurement alone cannot resolve pressure recovery. |
| Volume and timing | Advance and return times, holds, forward-flow intervals, signed inlet flow, delivered volume and pressure history | Check that both sweeps fit the cycle under the drive and hydraulic limits in [Section 2.12](derivation/cycle-limits.tex). Apply the quasi-steady capacity bound only if justified, then verify the transient trace. |
| Suction at the selected duty | Barrel and cap geometry, inward leakage, plunger differential, rear pressure, fluid limit and available drive force | Record the controlling pressure limit and its margin. Check the local passage separately. Compare alternative materials at the same duty and reassess friction and compliance. |
| Bore and fit | Installed flow curve, known opening state, measured bore and mounting drawing | Compare hydraulic capacity at the same duty. Use the measured dimensions for the CAD envelope. |

## First comparison

The entries below describe effects to investigate. Use the [test criteria](#test-criteria) for pass, fail or unknown. The numerical scores in previous workbooks are outside this decision.

| Mechanism | Main comparison | Inlet evidence | Outlet evidence | Fit and manufacture | Status |
|---|---|---|---|---|---|
| Guided poppet | Short guided travel | Opening head after dwell, guide friction | Annular gap and guide restriction, rebound | Centre the seat and guide, verify removable seal access | Unknown |
| Flat axial disc | Lift-limited flow | Preload and wet seat adhesion | Actual lift, cage restriction and return volume | Flat seat finish and positive lift stop | Unknown |
| Flexible duckbill | Variable-area opening | Lip separation at low differential | Slit area under pulse load, resealing after cycling | Depth, clamping distortion and replaceable elastomer | Unknown |
| Flexible umbrella | Shallow seat and multiple passages | Installed preload and skirt adhesion | Total hole area and lifting skirt tested together | Repeatable mounting and cleanable seat holes | Unknown |
| Single hinged flap | Potential clear path after rotation | Gravity and hinge orientation | Closing angle, reverse volume and surge | Disc swing envelope and pin supports | Unknown |
| Twin hinged plates | Two shorter moving leaves | Symmetry of opening in installed orientation | Centre post restriction, closure timing of both leaves | Hinge, spring and tool clearances at small scale | Unknown |
| Free ball check | Orientation-dependent reseating | Buoyancy, gravity and sticking | Cage clearance, travel and bounce | Space for a cage and an accessible seat | Unknown |
| Commanded shut-off | Alternative with externally timed motion | Opening delay and direction under actual load | Signed flow, synchronisation and closing delay | Wiring, power, heat and safe state on loss of control | Separate control option |

For the first round, compare passive mechanisms under passive routing. If a controlled option is needed, apply the same hydraulic requirements and include the electrical load and fault tests. A wafer, threaded body or cartridge describes the mounting arrangement. Record it separately from the mechanism.

## Test criteria

| Evidence | Rule for comparison | Current gap |
|---|---|---|
| P01, P03, P09, P10 · Throughput | Each mode covers 2–7 L/min. Verify signed mean at 2, 5 and 7 L/min and the declared rate cases. Include expanded uncertainty when checking the 2% tracking tolerance. | Pair the loads, rate and phasing for each mode. No forced combination of all maxima. |
| P02, P05–P08 · Pressure and trace | Apply the bounds on pp. 34–35 at each instant. Compare response at the declared pump and phantom planes. Separate stored energy from dissipation. | Obtain the inlet and outlet histories, chamber limits, usable drive force and other path differentials. |
| P04 · Unintended backflow | Integrate negative branch flow per closure. Report reverse volume, delay and seated leakage separately. Preserve intended downstream reversal. | Establish acceptable errors against the waveform. P04 is an objective. |
| G03, G05, T01–T03, T06 · Interfaces | Compare installed passages at matched test planes with adapters. Check both plates, blanking, bleed access, the rod gland, seal lands, six bolts, service tools and tubing. | Measured bore and tolerances, drawing and installed test. |
| E01, M01–M03, F01–F03 · Manufacture and service | Check the actual blood-mimicking fluid at its test temperature and the intended cleaner, leakage after reassembly and repeatability of fabricated features. | Material data, production method and refitting trials. |
| S01, S04, S06–S08, E02–E04 · Containment and drive | Confirm pressure and vacuum ratings, peak loads, drive and supply limits, safe stopping and fault response. | Component limits, protected pressure envelope and tests. |

A mandatory failure excludes that configuration. Unknowns stay visible. Only compare preferences among evidenced feasible configurations. Report the smallest passing physical assembly and its margins for each mechanism. Where paired inlet and outlet choices differ, verify the pair in the same run.

## Evidence record

Copy one row per mechanism, measured bore, port, mode and operating point. Retain the original drawing and traces, including failures. Record who performed the test and when. Use a separate test case for independent validation.

| Case | Mechanism and port | Bore in mm and in | Nominal interface and tolerance | Mean, rate, load and fluid | Forward curve, onset and return volume | Drawing and raw trace | Result and reason |
|---|---|---|---|---|---|---|---|
| Open | To establish | Measured ID required | Record separately | Pair by mode | Record units, tap locations and uncertainty | Link dated evidence | Unknown |

### Measurement conventions

- Use a common reference density for flow balance. Record actual sample temperature, density and viscosity. Keep the nominal thread or tube OD in its own field. Use the actual ID for velocity.
- Identify the fixed reference section and record additional restrictions, including any moving gap. For a non-circular opening, report its area and pressure–flow curve. Never enter an equivalent flow diameter as a machining dimension.
- Use synchronised inlet, outlet and chamber pressure, signed branch flow and plunger position. Record orientation, ramp direction, sampling frequency, sensor lag, uncertainty and repeat results. Assess first sustained flow, peak demand and closure independently.
- Check each installed port at matched operating conditions before comparing minimum sizes. Repeat with the valve installed in the intended circuit.

**Basis.** PEAR pump PDS, hydraulic requirements and interfaces, pp. 1–3 and 5, plus P05 and G03 in Rev. 0.13/L10. Earlier PEAR valve type matrix supplies the passive families only. [Section 2.9.16](derivation/valve-bore.tex) gives technical references and study limits. Mechanism-level entries are proposals for testing.
