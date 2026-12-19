# V2 pump design docket

[Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2) · 19 December 2026 · Design discussion in progress

## Decision 01 · Manually reconfigurable cylinder

**Agreed on 15 December 2026.** Use two parallel endplates normal to the cylinder axis, at least one inlet and one outlet on each, a moving rod through the rear plate, and manual hose and blanking-cap changes. Two wet modes use the same piston. A single stroke is one sweep. A full stroke or cycle comprises both sweeps. The cardiac names describe flow functions only.

**Working conventions.** BDC is maximum cap volume. TDC is minimum cap volume. The physical datum stays fixed if the hoses are swapped. In direct transfer, number by stage, with O₁ feeding I₂ on the same cylinder. For the other modes, stage 1 is the cap. In single action the two rear liquid interfaces are inactive and the rear gas space can breathe through a vented blank. The rod remains free to move. A sealed gas volume needs its own pressure model.

| Configuration | BDC to TDC | TDC to BDC | Circuit delivery |
| --- | --- | --- | --- |
| Single, dry rear | 0010 | 1000 | O₁ |
| Direct, rod supplies cap (selected) | 1001 | 0110 | $O_2$ on advance, conditional on filling |
| Direct, cap supplies rod (comparison) | 0110 | 1001 | $O_2$ on return, conditional on balance |
| Parallel, shared inlet and outlet | 0110 | 1001 | O₁ and O₂ alternately |

The ordered vector is $\mathbf V=(V_{I1},V_{I2},V_{O1},V_{O2})$. At most two liquid valves may be open. The ideal model opens only one per moving wet chamber and selects 0000 at rest. Actual check-valve motion needs testing. See [working note, Section 1.8 and earlier models on pp. R5–R8](derivation/pump.pdf).

## Decision 02 · Pseudo-pulmonary transfer from rear to front

**Selected on 15 December 2026.** Use the rod side as stage 1 and the full-bore cap side as stage 2. During return the rear outlet $O_1$ feeds the front inlet $I_2$. During advance the rear fills through $I_1$ while the front discharges through $O_2$. This orientation avoids sending the larger sweep into the smaller receiving chamber. Retain the reverse case for comparison.

**Volume balance.** As defined in [Section 1.8](derivation/pump.pdf), $d$ is rod diameter, $D$ is bore diameter and $S_{\mathrm{op}}$ is commanded travel, all in metres. The transfer imbalance in cubic metres is

$$
E_{\mathrm{tr}}=W_r-W_c=-\frac{\pi d^2}{4}S_{\mathrm{op}} .
$$

The deficit relative to the front demand for a non-zero stroke is $(d/D)^2$. A rigid, fully flooded direct hose cannot supply this shortfall from the rear chamber alone. The front sweep is a conditional gross outlet displacement. The net volume reaching the circuit depends on how filling is achieved.

**Open engineering check.** Identify where the missing liquid comes from, verify that any temporary storage recovers over a cycle, and check minimum absolute pressure and actual filling. No replenishment path, permissible deficit or pressure limit has been chosen. Keep the PDS mean flow allowance separate.

**Modelling choice.** No dimensional example or acceptance threshold sets the design. Use the [symbolic derivation](derivation/pump.pdf) and [normalised notebook](review.ipynb) to investigate the geometric bound and the pressure and periodicity conditions. Hardware sizes in unit tests only serve arithmetic checks.

## Decision 03 · One heartbeat per intended external delivery pulse

**Agreed on 15 December 2026.** One mechanical cycle comprises an advance and a return. Count one intended external beat per cycle in single and rod-first pseudo-pulmonary operation. Count two in parallel. The transfer from the rear outlet to the front inlet stays inside the unit. See [Section 2.1 of the derivation](derivation/operating.tex) and [the calculation note](derivation/pump.pdf).

**Operating point.** Specify heart rate and net mean flow at the pump delivery plane for each compatible case. Divide mean flow by beat frequency in consistent units to obtain the required mean volume per beat. Retain both individual pulse volumes in parallel. Use the full advance–return pair to check the mean. The circuit team calibrates the three-element Windkessel. The pump model still needs the resulting pressure load for valve and actuator calculations.

**Checks.** Verify pulse spacing and the signed waveform at the specified measurement plane. The full-fill condition for Mode III remains open under Decision 02.

## Decision 04 · Parallel pulse volume as a bore constraint

**Agreed on 15 December 2026.** Retain the fractional departure of each ideal parallel pulse from the pair mean as a separate constraint. For bore diameter $D$ and rod diameter $d$ in the same units, [Section 2.2](derivation/operating.tex) gives

$$
\varepsilon_{\parallel}=\frac{d^2}{2D^2-d^2}.
$$

The difference between successive pulses divided by their mean is twice this value. Leave the admissible deviation unset until the physiological target and measurement procedure have been agreed. The PDS mean flow tolerance cannot supply this limit. Catalogue candidates can report their deviation now. Acceptance against this constraint remains open.

## Decision 05 · Travel and spare capacity

**Agreed on 15 December 2026.** Evaluate one-way plunger travel for each compatible operating case at the selected bore and rod diameter. A common cylinder must accommodate the largest requirement. Retain the two minimum end gaps and plunger thickness once. Use a separate ceiling on travel utilisation to reserve stroke. Check that the resulting interval fits at its commanded position. No numerical margin, hardware dimensions, case list or motion law have been selected.

## Decision 06 · Begin with a symmetric stroke

**Starting configuration.** Place the commanded BDC and TDC symmetrically. [Section 2.4](derivation/operating.tex) takes the centre of the cylinder between inner planes as the first reference. If end clearances differ, this differs from centring on the usable travel. Check the two limits separately and confirm the reference before programming the controller.

**Geometric consequence.** Changing stroke position changes the residual chamber volumes. Equal travel still gives unequal ideal parallel delivery with a single rod. Only the rear gas space of Mode I is intentionally vented. Treat free gas in a wet chamber separately.

## Decision 07 · Separate delivery efficiencies for the two chambers

**Agreed on 15 December 2026.** Use a fully primed ideal reference. Keep instantaneous liquid occupancy separate from net delivery over a complete cycle. Retain individual front and rear volumetric efficiencies $\eta_{v,c}$ and $\eta_{v,r}$ at each operating condition. They may coincide. Compare signed outlet volumes under matched loading before assigning values. A combined cycle total alone cannot identify both efficiencies. No air fraction or efficiency value is assumed for the rig.

**Delivery onset is a required output.** For each discharging chamber, locate measured forward flow relative to the actual plunger reversal. Keep the pressure threshold, any observed valve lift and detectable forward flow as separate events. Record the measurement plane, position, elapsed time, fraction of travel and uncertainty. In Mode III the rear event is internal transfer.

## Decision 08 · Reference pressure build-up to inlet sealing

**Modelling basis, 15 December 2026.** Follow each discharging chamber from inlet sealing to the outlet pressure threshold. Compare the predicted plunger position with synchronised pressure, position and signed outlet flow. The valve differential and flow detection rule remain open. A deliberately retained gas pocket is a comparison case only. No air injection or accumulator has been adopted. Consult the circuit team before changing compliance.

## Decision 09 · Chamber compliance

**Modelling basis, 16 December 2026.** Partition the displaced volume between liquid compression, gas compression and expansion of the pressure boundary. Keep the opposite chamber load explicit if it changes appreciably. Exclude the downstream circuit while the outlet valve is closed. Use either a measured total compliance or a sum of separately identified contributions for a given chamber. Retain the nonlinear relation for the sealed interval and limit the linear approximation to small compliance changes.

**Evidence needed.** Record the actual fluid composition and temperature, gas state, plunger coordinate, chamber and downstream pressure histories, opposite-side load, seal configuration and faceplate preload. The structural calculation needs the change in enclosed volume with pressure at fixed plunger position. Reserve independent cases for checking threshold travel and actual flow onset. No FEA output, measured compliance or efficiency is assumed.

## Decision 10 · Full mean flow range in each mode

**Agreed on 16 December 2026.** Require 2–7 L/min net external mean delivery in single, parallel and rod-to-cap operation. Select compatible rate and load combinations. Verify each configuration independently. Leave the additional design reserve open. Pause the disc dynamics work and select the mechanism before choosing a product.

**Independent sizing basis.** P05 leaves the port differential open. Derive filling and ejection allowances from the simultaneous boundary pressures, chamber limits, drive force and the rest of the installed path. Include the paired force constraint when both faces are wet. The two ports in the transfer path share one pressure difference. Do not adopt the previous trial allocation, its timing law, a universal loss coefficient or any earlier ranking.

**First necessary condition.** With no overlap in forward flow, Mode I must move a full cycle volume through each port. At 7 L/min, at least one must reach 14 L/min or more. This is a lower bound on the larger of two peaks. Actual peak flow and valve diameter remain open. The series mode has the same bound only with periodic balance through its four ports and no other source. Resolve Decision 02 before treating that mode as feasible.

**For review.** [Section 2.9](derivation/valve-bore.tex) and [the working derivation, pp. 34–40](derivation/pump.pdf) give the pressure limits, flow bounds, dual-unit reference table and mechanism matrix. Keep the nominal interface, measured fixed bore, effective area and installation envelope separate. Use the [working matrix](VALVE_MATRIX.md) to record evidence for each direction before ranking.

**Next calculation.** Establish the usable inlet pressure throughout filling for a specified inlet boundary, including the proposed impeller, and determine the chamber pressure floor. Check the local seat separately. Confirm the drive force available during the same interval. A prescribed mean cannot supply either instantaneous limit.

## Decision 11 · Variable-speed inlet supply

**Agreed on 16 December 2026.** Use flow as the primary valve criterion. The closed-loop return feeds the variable-speed impeller. In rod-to-cap mode the impeller supplies the external rod-side inlet $I_1$. Flow from $O_1$ feeds $I_2$. The impeller designer owns the hardware and speed control. The piston team supplies pressure and flow requirements for each operating case, including its heart rate.

**For review.** [Section 2.10](derivation/impeller.tex) of the [calculation note, pp. 41–45](derivation/pump.pdf) measures the supply after the feed line and before the external inlet valve. The PDS sets a systemic cycle-mean inlet range of 4–20 mmHg gauge. The proposed transfer-mode arrangement applies this range provisionally at $I_1$ and assesses systemic filling separately at $I_2$. Agree the two physiological targets independently. Check the unresolved volume deficit in Decision 02 as a separate condition.

**Handover.** Decision 21 retains the impeller as a reference supply. Use the [inlet pressure brief](derivation/impeller-brief.pdf) to request synchronised suction, discharge and piston inlet pressures with signed impeller flow. Record tap elevations, charge and compliance state, downstream load, blood analogue properties and temperature. Resolve filling and closed-valve intervals, actual valve opening and chamber minima. Preserve the flow associated with each pressure extreme.

**Open calculation.** Determine the signed return pressure and feed-line drop for each compatible mode, flow, rate and loading case. Then report the smallest and largest required mean impeller rises and the instantaneous peak separately. A prescribed inlet mean leaves the peak and the available valve differential undetermined. Verify the signed flow and pressure at the aortic phantom with the circuit team.

## For review · When can the inlet fill the cap?

**16 December 2026.** [Section 2.11](derivation/filling.tex) of the [calculation note, pp. 46–49](derivation/pump.pdf) starts with Mode I because a single wet chamber has to cover the full delivery range. Treat outlet sealing, threshold crossing and first sustained positive inlet flow as distinct events. Use the TDC reference and actual plunger position at each event.

**Proposed comparison.** Check the drive and chamber pressure floor and the local minimum within the installed inlet during the same sweep. The valve can recover pressure between its narrowest passage and the chamber. A chamber reading alone cannot verify local conditions. Compare the required liquid volume with the maximum attainable forward volume. The quasi-steady bound on effective diameter is a screening calculation. Keep the physical bore, the moving gap and the interface size separate.

**What stays open.** The 14 L/min result in Decision 10 bounds the larger port peak. Establish the forward inlet interval and pressure history before assigning an inlet peak. Obtain the actual fluid and gas state, chamber suction and assembly limits, local pressure evidence, available force on return, and any rear gas pressure. Pair these with the supply conditions in Decision 11. No pressure allocation, waveform, valve coefficient or product has been fixed. Return to the other modes before selecting a common bore.

## Decision 12 · Mechanical timing and suction limits

**Agreed basis, 16 December 2026.** Constrain filling by the mechanical cycle. Derive allowable sub-atmospheric operation for each material, geometry and seal arrangement. Keep atmospheric pressure as the measured reference. No timing split, usable vacuum, seal class or material ranking has been selected.

**For review.** [Section 2.12](derivation/cycle-limits.tex) of the [calculation note, pp. 50–53](derivation/pump.pdf) separates the two moving sweeps and any holds. Count actual forward flow within and outside each sweep. When the Mode I inlet and outlet each conduct forward only on their assigned sweep, bound each duration by the greater of its drive and fluid requirements. Moving and passing liquid can occur together. Reassess the bounds when candidate timing changes the load, delay or attainable flow.

**Pressure boundaries.** Compare atmospheric pressure against the barrel, cap and static joints. Use rear gas pressure against liquid pressure at the Mode I plunger. The rod gland seals the rear chamber. Keep the local valve minimum, assembly, fluid and force checks separate. A barrel with a higher external pressure rating only increases the available suction if the barrel was limiting and other conditions are unchanged. Check how the material and seal choices alter compliance and friction as well.

**Next evidence.** Establish paired motion and signed port flow histories, including any end holds or flow across reversal. Compare cap and rear pressure traces against the actual geometry, supported length, tolerances, preload, liquid condition, gas ingress and drive limits. Keep any missing pressure rating unknown. Test whether the required fill can be achieved above ambient before requiring a vacuum capability.

## Decision 13 · Three timing splits at each compatible heart rate

**Agreed on 16 December 2026.** Compare 40:60, 50:50 and 60:40 at every compatible rate. Write systole first throughout. Keep the rate, net flow, load and fluid fixed within a comparison. Vary the split independently of rate. These are idealised cases. No physiological transition heart rate has been assigned.

**Derived.** [Section 2.13](derivation/phase-cases.tex) of the [calculation note, pp. 54–56](derivation/pump.pdf) gives the beat intervals and the individual valve bounds. The [timing table](derivation/phase-cases.csv) samples every integer rate from 40 to 180 beats/min. Its time entries are arithmetic results. The PDS still requires matching the flow and loading for each qualified case.

**Mode I.** For the ideal comparison put the advance within systole and the return within diastole. At 7 L/min the short ejection window requires at least 17.5 L/min peak at the outlet in 40:60. The short filling window gives the same lower bound at the inlet in 60:40. Both bounds assume positive flow remains in the respective windows. Opening delays and finite acceleration can raise either requirement.

**Routing.** Decision 14 resolves the proposed Mode II hold. In Mode III the external inlet and outlet operate during advance, with internal transfer on return. Retain the separate balance in Decision 02.

## Decision 14 · Hold the plunger after each Mode II delivery

**Agreed on 16 December 2026.** Advance during the first nominal systole, hold at TDC during diastole, return during the next nominal systole and hold at BDC for its diastole. This schedules two beats per mechanical cycle. The split applies to each beat. Retain all three splits from Decision 13.

**Derived for review.** [Section 2.14](derivation/parallel-duty.tex) of the [calculation note, pp. 57–58](derivation/pump.pdf) keeps the chamber efficiencies separate. Both cap ports must pass the cap volume on opposite moves. With equal efficiencies, a non-zero rod and forward flow confined to each move, both cap port peak bounds exceed 17.5 L/min at 40:60 and 7 L/min mean. Equation (F2.137) relates the installed capacity to a necessary minimum cylinder ID under those assumptions. Use each port's pressure and flow evidence before constraining CAD.

**Verification still needed.** Measure cap and rod delivery onset separately, including any flow during holds. Compare the two consecutive pulse spacings and signed branch volumes. A position hold cannot guarantee valve closure or a particular phantom waveform. Check the downstream response with the Windkessel team. The motion profile, installed capacities, pressure limits and design reserve remain open.

## For review · Plunger motion and stopping time

**16 December 2026.** [Section 2.15](derivation/motion-stop.tex) of the [working note, pp. 59–63](derivation/pump.pdf) separates deceleration within the stroke, dwell at the endpoint and measured settling. Keep Decisions 13 and 14. No motion profile or braking duration has been adopted for the rig. The notebook still uses the original no-dwell reference.

**Comparison.** The original quintic slows over half the travel and half the moving time. The proposed split quintic permits independent acceleration and deceleration times and optional cruise. At fixed travel, move time and acceleration time, a shorter slowdown reduces the peak geometric flow but increases the peak deceleration. Check both faces and retain admissible port pressure, reverse flow and seating delay as separate measurements.

**Drive evidence.** The supplied [RS 263-5995 instruction leaflet V10751](https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf) gives the rotor inertia and a 17 ms motor time constant. Measure loaded stopping and overtravel in both directions. Confirm the screw lead and ratio, reflected inertia, selected braking mode, available drive current, chamber loads and friction before applying (F2.150). Check the actual torque envelope and sustained duty separately.

**To agree.** Compare the two profiles at equal stroke and moving time. Set position and speed tolerances and the observation interval from tracking requirements and measurement uncertainty. Retain fault stopping as a separate case.

## Decision 15 · Use the quintic as a reference motion

**16 December 2026.** Retain the original quintic for analytical comparisons. [Section 2.16](derivation/braking.tex) of the [calculation note, pp. 64–67](derivation/pump.pdf) derives it from the commanded travel and zero velocity and acceleration at each end. It is the lowest-degree polynomial satisfying those conditions. The PEAR notebook [P4, §6] introduced it as a demonstration. It does not establish a physiological flow trace. Jerk can change abruptly at a dwell. No zero-jerk condition or final controller command has been selected.

**Derived for review.** For the original quintic, maximum deceleration occurs at 78.9% of moving time, after 93.3% of travel. At fixed stroke and heart rate, the 40:60 Mode II case requires 2.25 times the peak deceleration of 60:40. Compare both directions with their own chamber pressures and losses. Use (F2.164) for the reference and (F2.166)–(F2.168) for the adjustable comparison. These tests give necessary limits under a stated bound on net opposing torque.

**Still open.** Establish signed drive torque against speed and current during slowing, the screw transmission and total reflected inertia, and simultaneous pressure and friction loads. Check peak motor current across the entire sweep. Record actual stop, settling and overtravel independently. Neither the 17 ms motor constant nor the catalogue peak torque establishes the available stopping time. The notebook remains unchanged.

## Decision 16 · Ooznest direct drive and moving groups

**16 December 2026.** Use the [TR12×12–2P screw](https://ooznest.co.uk/product/tr12x12-2p-lead-screw-cut-to-size/) with the [round flanged brass nut](https://ooznest.co.uk/product/tr12x12-2p-lead-screw-round-flanged-nut-brass/). The nominal travel per turn is 12 mm. The motor, flexible coupling and screw share one angular velocity in the rigid model. The captive nut, carriage, moving bushes, connected rod, plunger and carried seals share one linear velocity. The gland and any seals retained by the endplates remain fixed. Include seal drag in the force balance.

**Procurement record.** The selected item codes in Ooznest quote 681132 correspond to 200 mm stock. The later PEAR machining studies use the revised 300 mm blank. Use the finished screw geometry for inertia and check its usable travel separately. Neither stock value fixes V2 travel. Keep original quotes outside the repository.

**Derived for review.** [Section 2.17](derivation/inertia.tex) in the [calculation note, pp. 68–70](derivation/pump.pdf) derives the motor-referred inertia from kinetic energy and bounds the unknown mass of the plunger and moving seals from available net braking torque. Check both directions and the full duty range. No plunger material, seal count or mass is assumed.

**Evidence still needed.** Obtain the coupling and finished screw polar mass moments about the rotation axis. Record whether the moving assembly was weighed with the nut and rod installed. Compare plunger displacement with screw rotation on reversal to check play and compliance. Resolve drive torque and pressure loads before using the mass bound as a CAD constraint.

## For review · Lead screw inertia

**16 December 2026.** [Section 2.18](derivation/screw.tex) of the [calculation note, pp. 71–73](derivation/pump.pdf) separates the fully formed thread from the turned ends. Average the fourth power of the local diameter over one pitch. One revolution samples all six pitches, so the thread contribution enters once.

**Geometry check.** The [CAD comparison](derivation/screw-check.md) uses the archived Rev C screw and a reconstructed Rev F trial. Replacing the Rev C thread with a smooth 12 mm cylinder increases predicted screw inertia by 32.48% at fixed density. Shortening the journals to the Rev F trial lengths reduces it by 1.35%. Both checks use the simplified STEP thread.

**Before assigning a V2 value.** Confirm the external thread section and finished axial dimensions, including reliefs and runout. Weigh the machined screw separately from the nut and coupling, or obtain a traceable material density. Update the rotating inertia and the plunger mass bound for both directions. Check actual stopping with representative loads.

## For review · Flexible coupling inertia

**16 December 2026.** [Section 2.19](derivation/coupling.tex) in the [calculation note, pp. 74–76](derivation/pump.pdf) uses the RS PRO 132-159 BCA coupling. The [size-specific data sheet, pp. 1–3](https://docs.rs-online.com/8ab6/A700000011930141.pdf) and Rev F both give two M4 set screws at each end. Confirm the hardware because the generic product description differs. Exclude the earlier Ruland donor and both shafts from the coupling mass.

**What matters for braking.** The [Rev F fit study](derivation/coupling-check.md) gives an estimated body inertia equivalent to 0.873 kg of translating mass at 12 mm lead, plus 16.3 g equivalent per gram of installed set screws. This uses reconstructed cuts and a reference density for 7075 aluminium. Include the coupling once at motor speed. No total inertia or plunger mass limit has been accepted.

**Before using the result.** Record screw seating, weigh the body and fasteners separately and check the geometry. Use the bounds in (F2.193) to test the braking margin. If the choice depends on the remaining uncertainty, measure axial inertia. Check relative hub rotation and loaded stopping on both sweeps before relying on the rigid drive approximation.

## Decision 17 · One translating mass at maximum flow

**17 December 2026.** Lump the moving carriage and rod into one mass. Set its upper bound from the maximum required net mean delivery of 7 L/min in each mode. Use the attached hardware, moving bushes, nut, plunger and carried seals once. If weighed without the plunger and its seals, the base assembly leaves a separate mass allowance for those parts. Fixed guides and glands stay outside the weighing boundary.

**Derived for review.** [Section 2.20, pp. 77–79](derivation/pump.pdf) and the [calculation checks](derivation/mass-check.md) use the quintic reference and the three timing splits. At fixed net delivery, efficiency, geometry and moving fraction of a beat, increasing rate shortens travel, preserves peak speed and increases acceleration. Intersect the signed torque limits over advance, return and the required compatible duties. Check zero acceleration separately.

**Open inputs.** Confirm rate and loading combinations at 7 L/min, bore, rod, efficiencies, actual rotating inertias and the motoring and braking torque limits at speed. Obtain synchronised chamber pressures and friction data. The 180 beats/min capability does not assign a simultaneous 7 L/min duty. Resolve the transfer balance for Mode III. Recheck lower flows and the eventual reserve duties before releasing a mass target to CAD.

## For review · Motor torque over the sweep

**17 December 2026.** [Section 2.21, pp. 80–83](derivation/pump.pdf) separates the motor ratings, steady electromagnetic torque and shaft output. At 1,600 rev/min on a 24 V supply, McLennan gives 0.09 and 0.12 N·m with different reference amplifiers. With 24 V across the motor and the listed resistance and back EMF, the steady model gives 0.964 A. The two published torque constants give different results. Neither reproduces the higher shaft rating under these assumptions.

**Proposed check.** Apply signed current and terminal voltage limits throughout the motion in Decision 17. Peak acceleration and deceleration both occur at four ninths of peak speed. At peak speed, acceleration vanishes but a changing current can still demand voltage. Check both sweeps and any holds with synchronised pressures and speed.

**Evidence still needed.** Use the [source comparison and measurement plan](derivation/motor-check.md) to identify the installed motor, drive limits and braking behaviour. Keep the two torque constants separate. Leave the supply, mass limit and design reserve open.

## Decision 18 · Preserve the option of 7 L/min at 180 beats/min

**17 December 2026.** Retain the combined upper flow and rate as an explicit design stress check. Assess each mode and all three timing splits. Keep the transient motor equation through acceleration, braking, holds and reversal. The steady characteristic is a preliminary comparison. Report whether a candidate would rule out this option before freezing its bore, valves or drive. The PDS requirement to agree the load for each operating combination remains in effect.

**Derived for review.** [Section 2.22, pp. 84–86](derivation/pump.pdf) and the [calculation checks](derivation/extremes-check.md) give 38.89 mL per beat and a shortest move of 133.3 ms. At fixed effective area and split, going from 40 to 180 beats/min at the same flow multiplies acceleration by 4.5 and jerk by 20.25 while preserving peak speed. Use the low-rate comparison to check travel independently. Figure 27 isolates rotor inertia to show why checking peak speed alone can miss peak voltage.

**Open acceptance conditions.** Identify the paired pressure and flow traces, timing, fluid condition and duration at which the option is to be demonstrated. Check signed motor and supply margins, thermal duty, filling and actual delivery. Resolve Mode III replenishment. No combined maximum pressure requirement, continuous-duty claim or reserve percentage is implied. Report unavailable evidence as unresolved.

## For review · Pressure forces and mechanical resistance

**17 December 2026.** [Section 2.23, pp. 87–88](derivation/pump.pdf) and the [LaTeX source](derivation/loads.tex) distinguish the pressure force on the moving assembly from the drive force that balances it. The cap and rod-side areas differ. The load can assist or oppose motion. Where face pressures are known, valve and pipe effects already enter through them.

**Proposed breakdown.** Keep plunger seal, rod gland and guide drag as separate axial demands. Track screw and nut friction, screw support losses and motor drag as torques. Refer all contributions to the motor once. Keep inertia separate from dissipative losses. The balance assumes a level axis unless an axial weight term is included.

**Evidence for V1 and V2.** Measure breakaway and running drag in both directions. Compare the guided carriage, rod through the gland and complete wetted assembly using synchronised current, motion and pressure data. Update moving inertia and account for changes in alignment and lubrication between tests. An aggregate torque residual cannot isolate a seal on its own. No friction law, O-ring configuration or coefficient has been selected.

## For review · Pressure across the two plunger faces

**17 December 2026.** [Section 2.24, pp. 89–92](derivation/pump.pdf) and the [LaTeX source](derivation/pressure.tex) isolate the hydraulic part of the drive load. Positive travel runs from BDC towards the cap. Use the full projected bore and rear annulus. Refer the two simultaneous face pressures to the pressure surrounding the exposed rod. Figure 29 separates pressure assistance, opposition and balance for either direction.

**Assumptions under review.** For measured pressure, verify each tap represents its effective face average and correct for timing and elevation. For prediction use a local storage model per wet chamber with retained gas, no phase change, no gas transport and negligible coupling of wall deformation between chambers. Carry the states through valve changes. During a hold the pressure can evolve even though the plunger is stationary. Use absolute pressures when assessing gas or vapour.

**Impeller and modes.** Decision 20 sets the rear gauge pressure to zero in the Mode I baseline. In Mode II the inlet can feed the rear on advance and the cap on return. In Mode III the external inlet feeds the rear on advance. During internal transfer the initial state and two chamber pressures still matter. The volume deficit in Decision 02 remains open. A smaller resisting force can still leave the fluid opposing travel.

**Checks.** The six intended valve vectors match Decision 01. The force balance is invariant to a common datum change. Equal positive gauge pressures push the plunger towards the rod. For a sealed wet pair, one face compresses as the other expands and their local stiffnesses add. A constant common pressure increase changes the peak load but contributes zero net work around a closed position cycle. These are analytical checks. Loaded assistance has yet to be measured.

**Evidence still needed.** Agree simultaneous pressure and signed flow traces at the inlet, outlet and both chambers. Include plunger position, valve transitions and the rear gas pressure for Mode I. Confirm representative tap locations, quantify uncertainty around the force sign change and reserve independent rate and loading cases for validation. No pressure setpoint, seal law or motor margin has been adopted.

## Decision 19 · Only the external rod is exposed to atmosphere

**Agreed on 18 December 2026.** Correct A6 in [Section 2.24, p. 89](derivation/pump.pdf). Only the rod segment outside the gland is exposed to room air. Both face pressures use that local atmospheric reference. A6 leaves the two chamber pressures unspecified. The rod gland seals the rod. A vent in a rear blank is a separate path.

## Decision 20 · Atmospheric rear chamber in Mode I

**Agreed modelling assumption, 18 December 2026.** The rear vents admit and exhaust air with negligible pressure drop on both sweeps and during holds. Set $p_r(t)=p_{\rm atm}$ and $p_r^g(t)=0$. This is a separate assumption from A6. It applies only to the dry rear in Mode I. Both wet chambers retain their own pressure histories in Modes II and III.

**Consequence.** [Section 2.25, pp. 93–95](derivation/pump.pdf) and [its LaTeX source](derivation/mode-i.tex) use the full bore area for the pressure load. The drive balances $F_{\rm I}=A_c(p_c-p_{\rm atm})$ with positive force towards the cap. Keep rod gland friction and all other mechanical loads separate. The cap pressure remains a state even with both liquid valves closed. Equation (F2.240) tests assistance on return with the inlet conducting. Filling and minimum absolute pressure require their own checks.

**Vent sensitivity.** The vented baseline draws air in on advance and expels it on return. For the same flow, area ratio and efficiency, the shorter moving interval sets the higher reference air demand. Reversing the split swaps the demanding direction. Resolve real vent pressure by measurement or a gas balance. Keep a sealed blank as a separate comparison. No vent hardware, flow coefficient, thermal law or force allowance has been selected.

**Bench check of the assumption.** Record rear gauge pressure, cap pressure and plunger position on a common time base for each intended timing and load. Include reversals and holds. Bound pressure measurement error and annular area tolerances. Use (F2.246) to test the assumption once a force error allowance has been agreed. Restore the rear pressure term if the installed vents exceed that allowance. The nominal flow and upper rate combination remains a stress check under Decision 18.

## For review · Mode I from operating BDC to the outlet pressure threshold

**18 December 2026.** [Section 2.26, pp. 96–98](derivation/pump.pdf) and the [LaTeX source](derivation/mode-i-opening.tex) apply Decisions 07–09, 15 and 20. The reference case starts with both valves seated at departure from BDC. If the inlet seals later, retain BDC as the travel datum and start sealed compression at the actual seating pressure and position. Use the signed port balance if there is no isolated interval.

**Cap state.** Carry forward the pressure from filling. Use either the total pressure-dependent compliance or its component model. The local linear approximation requires little variation over the pressure rise. The dry rear remains at atmospheric pressure. Its pressure equals the reference at the exposed rod, so only cap gauge pressure contributes to the hydraulic force.

**Threshold calculation.** Compare the cap pressure with the local downstream pressure plus the installed opening differential. For a pulsatile load find the first admissible crossing of (F2.251). For a fixed load use (F2.252) and Figure 31 to obtain plunger travel and elapsed time. Flag a threshold already met at sealing, a crossing at TDC, an unreachable threshold or an earlier drive or pressure limit. Apply the pressure force once with (F2.254).

**Design implication.** For the sealed start and a fixed threshold, (F2.257) links the fraction of travel needed for compression to mean delivery and beat rate. At fixed flow, efficiency and compression volume a shorter stroke leaves a smaller fraction of travel after the pressure crossing. Re-evaluate compliance, pressure and efficiency at each duty.

**Evidence needed.** Determine the sealing state, assembled cap compliance and local pressure history on both sides of the outlet. Agree the opening differential definition for the mechanism under consideration. Use independent load cases to check pressure crossing, observed lift and sustained flow against synchronised position. Keep valve selection, post-opening behaviour and code implementation open.

## Decision 21 · Specify pressure at the piston inlet

**Agreed on 18 December 2026.** Carry the cap pressure from filling into sealed compression. The piston model states the required inlet pressure for each operating case at the external tap after the feed line and before the installed inlet path. The designer of the upstream supply chooses how to meet it. The variable-speed impeller drawing from the return remains the reference arrangement from Decision 11. No speed law or source hardware is fixed by the chamber equations.

**Mode I boundary.** [Section 2.27, pp. 99–100](derivation/pump.pdf) and [the source](derivation/inlet-requirement.tex) trace the signed flows from the previous outlet seating to the next sealed advance. Calculate the absolute sealing pressure using (F2.259) or obtain it from synchronised measurements. A seated valve permits a pressure difference at zero flow. Preserve the actual seating time if it falls after BDC.

**Proposed output.** Report the selected cycle-mean inlet gauge pressure, corresponding signed flow trace, filling pressure floor and least margin for the declared rate, flow, timing and load. A constant pressure is an ideal comparison. With ripple use (F2.262). For a fixed test target flag a shortfall. Where the target is free, identify the lowest studied setting that passes pressure, volume, timing and drive checks. Record unknown inputs rather than assigning a pressure rise.

**Handover.** The [one-page brief](derivation/impeller-brief.pdf) separates the PDS systemic settings from source pressure rise. A return-fed impeller requires the return pressure and feed-line drop. A raised reservoir and a pneumatically controlled chamber remain alternative concepts [68]. Compare at the same tap, including pressure variation and closed-loop return balance. Mode III still needs a separate assessment at the internally fed inlet.

**Evidence needed.** Obtain installed inlet pressure and flow behaviour, cap compliance, assembly and fluid limits, drive margin and the circuit load history. Verify net delivery, inlet tracking with uncertainty and the cap pressure at sealing. Use independent cases for validation. No numerical instantaneous minimum has been established.

## For review · Mode I return from TDC to the inlet threshold

**18 December 2026.** [Section 2.28, pp. 101–103](derivation/pump.pdf) and [the LaTeX source](derivation/mode-i-return.tex) apply the inlet boundary in Decision 21 to the return sweep. The cap pressure starts from the end of ejection. Record the actual outlet seating event and any hold at TDC. If the outlet closes late, carry signed flow to seating and count travel from TDC only once. If the inlet is already conducting, skip the isolated expansion model.

**Pressure and motion.** Use gauge pressures across the inlet valve and absolute pressure in the compliance model. Use the local unloading compliance of the cap at the appropriate retained volume. Use the first admissible crossing of (F2.268) if inlet pressure fluctuates. For constant pressure at the valve entrance, (F2.269)–(F2.270) give travel and time. Report an already satisfied condition, an earlier pressure or drive limit, a crossing at BDC and insufficient travel separately.

**Design check.** When all forward filling occurs on return, (F2.271) gives the latest possible crossing from an independently supported upper bound on inlet flow. Use the larger of the timing and sustained filling pressure requirements at the same duty. Equation (F2.274) gives the maximum admissible inlet cracking differential under the stated assumptions. Keep its numerical value open. Passing the inequality alone cannot demonstrate delivery.

**Evidence needed.** Measure position, signed inlet and outlet flows, and pressures at the cap and inlet valve on a common time base. Identify the seating state, local compliance, pressure limits and actuator margin. Use independent cases to check predicted crossing, lift and net admitted volume. No candidate valve, assumed lag or numerical supply pressure has been adopted.

## For review · Piston pressure and booster location

**18 December 2026.** [Section 2.29, pp. 104–106](derivation/pump.pdf) and [the source](derivation/pressure-source.tex) compare three arrangements under the same pulsatile duty. Decisions 11 and 21 still specify the upstream reference and the inlet pressure interface. No change to the plumbing has been agreed.

**Proposed first comparison.** Evaluate the piston as the only active pump. Establish inlet pressure through the return charge or a reservoir and use the team's calibrated arterial load. At the resting reference the mean rise between pump taps is 80 mmHg. In vented Mode I the drive balances cap gauge pressure on the full bore during ejection. Compare the available pressure in (F2.281) with the simultaneous outlet requirement. The catalogue shaft power alone cannot establish tracking.

**When assistance could help.** Consider the upstream impeller if the supply cannot maintain the required inlet history or filling. Consider a booster between the outlet and phantom only if a pressure shortfall remains at the desired pulse after checking drive losses and circuit calibration. With negligible storage and no branches a series booster receives the pulse in Figure 33, including the zero-flow interval. Retain the original pressure taps and verify the booster's performance and permitted operating range throughout the beat.

**Evidence needed.** Record synchronised plunger position, motor current and voltage, cap and pump-port pressures, signed port flows and signed phantom flow with local pressure. Compare peak, timing, reverse volume and mean delivery at matched loads. Verify independent overpressure protection before loaded tests. Repeat with both chamber pressures in the wet modes. The pressure and flow maxima in the second comparison on p. 105 are independent limits, with no assigned heart rate or new acceptance duty.

## For review · Pressure over the commanded stroke

**18 December 2026.** [Section 2.30, pp. 107–111](derivation/pump.pdf) and [the source](derivation/pressure-limit.tex) extend (F2.281) to signed current and terminal voltage limits. At each instant use the same target motion, face pressures, pressure slope, inertia and loss history. In vented Mode I the equivalent pressure equals the cap gauge pressure. Refer it to the outlet only during forward conduction. Check both wet faces together in Modes II and III.

**Proposed bore check.** Use (F2.293)–(F2.295) to intersect permissible diameters through advance, return and holds. Recompute the geometry-dependent terms and valve states for each candidate. Record where the least margin occurs, the active constraint, pressure, pulse timing and signed delivery. The 7 L/min at 180 beats/min stress check remains separate. No new bore, pressure target or impeller location has been agreed.

**Analytical comparison.** With 40% advance in that stress check, speed peaks at 66.7 ms. Including only the rotor inertia in a 24 V terminal voltage comparison gives the tightest upper bound on pressure plus its electrical time constant times pressure slope at 50.0 or 51.1 ms. The two catalogue torque constants produce different results. The calculated optima on p. 111 exclude transmission and carriage inertia, friction, current limits and hydraulic losses. They do not establish a pump rating.

**Verification.** Independently evaluated the quintic derivatives at 200,001 evenly spaced points per advance for all twelve combinations on p. 111. The peak times agreed with the stationary point calculation within half a sample and all rounded table entries agreed. Compared the signed pressure inequalities with direct current and voltage checks in 100,000 synthetic cases. These numerical checks provide no bench validation.

**Evidence needed.** Obtain the actual terminal voltage and armature current limits in both directions, assembled inertia, seal and screw losses, and synchronised target or measured cap and outlet pressures with flow. Separate opening pressure from the drop during delivery. Use these data to compute the least margin at a common bore and check waveform tracking before selecting assistance.

## Decision 22 · Compare valve fit and pressure across supply arrangements

**Model scope agreed on 18 December 2026.** Retain piston-only, upstream impeller and downstream impeller cases. The upstream routing in Decisions 11 and 21 defines the inlet-assisted case. Leave supply selection open. Compare larger cylinder IDs, with 60 mm as a reference only. No minimum, preferred catalogue size or final design follows from that reference.

**Meaning of the optimum.** [Section 2.31, pp. 112–115](derivation/pump.pdf) and [its LaTeX source](derivation/valve-fit.tex) explain why the bore in Section 2.30 maximises one voltage-based bound for one advance. It omits valve fit, current limits, friction and inertia beyond the rotor. Equation (F2.301) gives the sensitivity to a change in ID. Recalculate the actual signed margins and pulse at a common measured bore for every duty.

**Proposed valve check.** Give each mechanism a measured flow bore and an installation diameter for each depth. Check both ports on each face, the rod gland, seals, six bolt locations, access and tolerances in one assembly. Use (F2.302)–(F2.303) for circular features with movable, opposed centres. Equation (F2.306) connects steady pressure loss and valve fit. Use measured pulsatile performance and valve timing for the subsequent dynamic comparison.

**Keep the outcomes separate.** For each supply arrangement, compare the same signed flow and pressure targets at the phantom. Preserve the individual piston tap requirements. Record filling, ejection, valve drop, current, voltage and assembly margins, alongside any missing evidence. Report the combined high-rate stress check separately. Leave hardware, pressure allocations and scoring open.

**Verification.** Recalculated the 36 entries on p. 112 from the direct armature voltage equation over 100,001 points per advance. Tested the derived fit conditions against explicit centre clearances for 100,000 synthetic pairs. These are numerical checks of the equations. They do not establish that an available valve can deliver the target trace or fit the real assembly.

## Decision 23 · Define the physical valve bore as an input

**Scope requested on 18 December 2026.** [Section 2.32, pp. 116–119](derivation/pump.pdf) and [its LaTeX source](derivation/common-bore.tex) use one physical passage diameter in millimetres or inches. Keep the cylinder ID, installation features, nominal pipe designation and lift-dependent flow area separate. Try the same measured bore at every active port. Inlet and outlet mechanisms may differ. The input defaults to blank.

**Measurement agreed on 18 December 2026.** The rig measures volumetric flow rate. Bore velocity is an optional calculation. Size the passage using port flow and the pressure loss available to that valve. Keep target mean, predicted port flow and the flowmeter reading separate. Record the measurement location, averaging window and direction sensitivity. Validate mean delivery against a mean reading. Leave peaks, reverse flow and individual branch flows unverified unless the measurements resolve them.

**Method for review.** For each supply arrangement in Decision 22, find the assemblies that pass every compatible duty across 2–7 L/min in all three modes. Keep 7 L/min at 180 beats/min as a separate stress check. Where feasible sizes form intervals, compare the largest required minimum with the smallest permitted maximum. Otherwise check each candidate across the range, including low-flow opening and closure. Report the limiting port, time and margin. No speed limit, pressure allocation, valve size or impeller choice is set here.

**Evidence needed.** Match each port's flow to its available pressure and installed losses over the pulse. Include simultaneous filling and ejection, the shared transfer differential and the Mode III rod-volume deficit. Resolve the periodic balance before claiming transfer performance. Check both faceplates, the gland, seal and bolt clearances, tool access and manufacturing tolerances. Keep cases with missing evidence open.

**Verification.** Equivalent metric and inch inputs produced the same area and all nine peak velocities. Zero, negative and simultaneous inputs were rejected. The pressure, paired force, series loss and opposed-port inequalities agreed with direct calculations for 100,000 synthetic cases. These checks verify the algebra and unit handling. Actual valve response and assembly fit still need testing.

## For review · Pressure available to each conducting valve

**19 December 2026.** [Section 2.33, pp. 120–122](derivation/pump.pdf) and [the derivation](derivation/port-pressure.tex) connect the pressure limits to the flow comparison in Decision 23. The PDS reference rise of 80 mmHg is the difference between the two mean tap pressures. Each valve has its own instantaneous limits.

**Mode I.** Intersect the physical cap limits with the signed drive limits at the specified pressure slope. Use the inlet pressure upstream of the installed valve on return and the outlet pressure downstream of the installed valve on advance. Include the rest of the branch once. Check the local pressure minimum independently. Compare piston-only, upstream and downstream assistance at matched phantom targets.

**Comparison by flow rate.** For each port, compare the installed steady curve with the intersection of all allowable pressure intervals at the same flow. Figure 36 gives two phases of the ideal 40% advance at 7 L/min where the outlet flow is 14.58 L/min and the accelerations have opposite signs. For time-dependent valve motion use synchronised pressure and flow histories. Test opening, closure and net volume separately.

**Two wet faces.** On simultaneous external paths apply the area-weighted drive limit once to both valves. On Mode III return the transfer valves share the differential between the chambers after the line drop. Verify periodic liquid balance before assigning their flows. No split or mechanism has been selected.

**Verification.** Independent numerical checks with 100,000 synthetic cases agreed with direct chamber bounds, both directions of the paired force balance, the transfer pressure balance, the conditional bore interval and the intersection at equal flow. Differentiating the quintic independently recovered the two marked phases and the ideal 32.8125 L/min peak. These checks concern the equations. Physical validation remains open.

**Next evidence.** For each duty establish the admissible chamber pressure range, the drive limits and the simultaneous external pressure and flow traces. Resolve the non-valve branch contributions. Use paired port pressures or a characterised valve curve under matching conditions to assess the loss. Report the time, pressure, flow and uncertainty at the smallest margin. Pump tap means alone cannot establish a numerical allowance.

## For review · Minimum filling pressure in vented Mode I

**19 December 2026.** [Section 2.34, pp. 123–125](derivation/pump.pdf) and [the derivation](derivation/fill-floor.tex) relate the cap pressure to the local minimum along the inlet passage. Figure 37 separates the net valve drop from the pressure that recovers before the fluid reaches the cap. The required inlet pressure uses each contribution once and can be evaluated with port flow rate.

**Proposed fluid comparison.** Compare liquid equilibrated with air at operating temperature with a batch of known lower gas content. Test a criterion that avoids gas supersaturation alongside a separate vapour pressure margin. This criterion is proposed for review. It does not predict bubble onset or supersede the earlier trapped-gas comparison. Pure water checks the vapour pressure calculation only. The BMF specification sets a nominal deployment temperature at the stent and leaves the pump batch properties to be established.

**Design implication.** For the air-equilibrated case under this criterion, the minimum local pressure must stay at least atmospheric before adding a gas margin. The cap pressure must also cover any recovery from the local minimum. A stronger barrel improves suction only when barrel resistance governs. For lower gas content check the vapour, barrel, joint, plunger, seal and drive bounds before allowing any negative gauge pressure.

**Verification and evidence.** Independent pressure comparisons for 100,000 synthetic states agreed with the combined lower bound and the inlet margin. Checks of the required mean inlet setting recovered the smallest instantaneous margin for four window lengths. Actual mixture, gas state, temperature, atmospheric pressure, recovery, pressure margins and qualified component limits remain open. Record measured flow, pressures and position on a common time base before testing predictions at independent loads.

## Decision 24 · Retain both fluid preparation cases for screening

**19 December 2026.** Carry forward the air-equilibrated reference and the comparison with a known lower dissolved-gas content from [Section 2.34](derivation/fill-floor.tex). Use the air-equilibrated case for the initial comparison. No actual batch state, gas margin or safe suction limit has been established.

## Decision 25 · Retain all four assembly views and link a calculation sheet

**19 December 2026.** Provide a selector for the animated section, orbitable 3D body, switchable cutaway and simultaneous views. Use the shared case for the [live calculation sheet and assembly](design/GUI_REVIEW.md). The MAN actuator workbook provides the input and results layout. Keep its test dimensions separate from V2. The supplied preview uses WebGL 2 with a 2D fallback. An example 3D shape cannot certify hardware fit.

**Review limits.** Face pressures are prescribed per moving sweep. Missing load inputs stay unset. Geometric displacement, net pulse targets and measured flow remain distinct. Keep the earlier pressure, drive, valve, transfer and bench checks open.

## Decision 26 · Keep Mode I inlet and outlet conduction separate

**19 December 2026.** During vented Mode I the wet cap should admit and eject liquid in separate phases. In the order `(I1, I2, O1, O2)` the intended states are `1000` for admission, `0010` for delivery and `0000` for isolation. Exclude `1010` from the intended sequence. Flag any observed overlap and retain the signed flow measurements. Check reseating after ejection independently of the opening criterion for a seated outlet.

## For review · One inlet setting throughout refill

**19 December 2026.** [Section 2.35, pp. 126–127](derivation/pump.pdf) and the [LaTeX source](derivation/fill-window.tex) give a test for one cycle-mean gauge pressure per duty with a prescribed ripple. Over all required forward inlet flow, take the largest lower limit and the smallest of each upper limit. The lower limit may equal the mechanical ceiling in the ideal model. It must remain strictly below the seated-outlet threshold. Report which times and simultaneous flows govern each bound. Recompute the histories if a change in the supply alters the flow or the pressure response.

**Scope.** Verify opening deadlines, closed-inlet pressures, signed volume, valve closure and the delivered pulse separately. No numerical pressure range or impeller duty has been agreed. Maintain separate cases for return pressure alone, upstream assistance and downstream assistance.

**Verification.** The [reproducible arithmetic check](derivation/check_fill_window.py) compared the intersection with direct pressure tests at 490,000 settings across 10,000 synthetic traces. The results agreed, including equality at each limit and the case where different times require incompatible settings. Bench validation remains open.

## For review · Inlet pressure fluctuations during Mode I filling

**19 December 2026.** [Section 2.36, pp. 128–130](derivation/pump.pdf) and its [LaTeX source](derivation/inlet-ripple.tex) distinguish two uses of the inlet trace. For measured timing, apply Section 2.35 to the signed waveform. For unknown timing, start with the instantaneous pressure limits before subtracting ripple. Allow either extreme at every required filling instant. Keep dip and crest allowances separate. Use the smaller allowance for a symmetric specification and retain the strict outlet-opening condition, including a tie.

**Mean and slope.** Test the specified duty mean first. Only compare the midpoint when free to adjust the mean within the PDS and when limits stay fixed. Check the rate of change against the voltage equation once. Recompute the pressure and flow histories if valve response, flow, pressure recovery, load or drive losses change. The pressure test assumes an already seated outlet and leaves timing, net volume and the delivered pulse to separate checks.

**Handover.** Use the same piston inlet tap for return pressure alone and both impeller placements. Record time-aligned pressure, signed flow and position. Report the governing instant, uncertainty and slope as well as the cycle mean and the largest positive and negative departures during required inlet flow. The upstream impeller rise also depends on simultaneous return pressure and feed loss. No waveform, supply, numerical tolerance or setting has been selected.

**Verification.** The [Python arithmetic check](derivation/check_inlet_ripple.py) compared direct chamber and voltage inequalities with the pressure bounds for 320,000 fixed-mean and 50,000 free-mean cases across 10,000 synthetic traces. The checks covered strict and inclusive endpoints, zero width, slope sensitivity and the sinusoidal identity. The arithmetic passed. Physical validation remains open.

## For review · Passive return and the need for inlet assistance

**19 December 2026.** [Section 2.37, pp. 131–134](derivation/pump.pdf) and the [LaTeX source](derivation/passive-return.tex) compare the piston-only case with the filling, mechanical and seated-outlet limits at the external inlet tap. Keep the pressure on the liquid return independent of the dry rear vent. Use a measured or coupled return pressure, or derive it from an initial pressure and the volume balance for a specified return compliance. Omit any storage already included by the circuit team. Record elevations, the actual passive feed path, fluid properties, pressure and signed flow on a common time base.

**Timing result.** At fixed mean delivery, heart rate and feed geometry with ideal quintic filling, the peak inertial drops for 40%, 50% and 60% of a beat spent filling are in the ratio 2.25 to 1.44 to 1. This comparison isolates inertia. Check the measured flow derivative, pressure recovery, friction and actual valve timing before inferring the lowest inlet pressure. Revisit the moving fraction if dwell is added.

**Interpretation.** A lower-bound shortfall is the extra pressure needed at the piston tap for fixed histories. If either upper limit would be violated at that addition, more pressure alone cannot solve the problem. Recompute suction, feed losses and loop response for an upstream impeller. Keep downstream assistance separate. A pressure pass leaves the target mean, full cycle, signed volume, drive and phantom waveform to verify. No return layout, compliance, pressure datum value or impeller choice has been agreed.

**Verification.** The [arithmetic checks](derivation/check_passive_return.py) passed 80,000 comparisons against the direct chamber and valve tests for 10,000 synthetic traces. Numerical differences of the swept volume recovered the peak ratios and frequency scaling. The normalised peak error fell from 0.02475 with 40 intervals to 0.00000264 with 2,560. For a sinusoidal feed and constant return, the integrated volume returned to its starting value and the largest storage error fell by about fourfold per grid doubling. These tests verify the equations. Independent bench validation remains open.

## Decision 27 · Keep direct return and reservoir options open

**Agreed on 19 December 2026.** Retain the direct connection and a reservoir in the return line. Compare both against the same piston inlet, delivered flow and phantom pressure requirements. Include vented and sealed vessels as alternative models for review. The reservoir layout and the choice of impeller assistance remain separate decisions.

**For review.** [Section 2.38, pp. 135–137](derivation/pump.pdf) and the [LaTeX derivation](derivation/return-storage.tex) distinguish the total change in liquid volume outside the pump from the working volume needed locally at the return. For ideal single-chamber operation the former is one stroke volume. To calculate the latter, integrate the difference between the returning flow and the piston feed. Check cycle closure first, then use the full range between the extrema. Reserve additional volume for submergence, dead volume, freeboard and headspace.

**Return boundary.** On a direct path with no storage or branches, instantaneous flow at both ends must agree, including when the inlet is closed. Account for compliance elsewhere in the circuit once. The vented model relates surface height to pressure and area to pressure swing. The sealed model adds the pressure change from the external gas space. This leaves the wet chamber gas assumption unchanged. Recalculate the coupled flow and pressure histories for each arrangement before comparing the pressure margins of Section 2.37.

**Verification.** The [independent checks](derivation/check_return_storage.py) recovered the uniform-return benchmark at all three filling fractions by integrating the flow. The largest error in swing relative to stroke volume was below 3 parts in 100 million at 5,000 intervals per phase. A further 10,000 synthetic comparisons of starting volume and 2,000 tests of tank pressure and slope passed. Uniform return is an arithmetic check only. Actual storage demand needs the synchronised return and feed histories from the rig or coupled circuit model. No tank size, gas charge or operating level has been chosen.

## For review · Size return storage against the inlet limits

**19 December 2026.** [Section 2.39, pp. 138–141](derivation/pump.pdf) and its [LaTeX source](derivation/return-sizing.tex) connect the allowable pressure fluctuations to the volume swing at the return. Keep Decision 27 open. No footprint, liquid level, gas charge or supply has been chosen.

**Common comparison.** Transfer each instantaneous inlet constraint to the return by adding the simultaneous signed feed drop, including any upstream rise once. For a direct path without branches or storage, require equal instantaneous end flows, all three pressure tests during filling and the correct mean over the full cycle. Retain the independent timing, volume, voltage, closed-inlet and phantom checks.

**Storage.** An interval common to all filling instants gives a conservative first test. At a prescribed mean use the actual average stored volume and the two distinct excursions. For the vented vessel check required free-surface area, height and usable volume together. For the sealed vessel subtract the hydrostatic swing before inverting the gas law. Distinguish gas remaining at maximum liquid level from headspace at minimum liquid level. Retain the strict outlet condition at a tie. If the gas allowance is non-positive at nonzero liquid swing, no finite headspace passes that common interval.

**Timed comparison.** Before rejecting a layout, use the synchronised flow, return pressure and feed-drop histories. For a linear reservoir the time-dependent constraints give an interval of reciprocal compliance, which can also bound the largest feasible area. For a sealed vessel test the non-linear pressure trace directly. Recompute the coupled histories for each duty, using the same pump and phantom targets. Return pressure offset, geometry, usable level range, flow histories and uncertainties are still required for numerical sizing.

**Verification.** [Independent arithmetic checks](derivation/check_return_sizing.py) passed 12,000 fixed-mean compliance and area cases, 40,000 simultaneous pressure comparisons and 5,000 non-linear headspace and charge cases. Tests included the strict outlet boundary, both signs and zero stored volume relative to the mean, cancellation between return pressure and feed drop and a non-positive gas allowance. These checks use synthetic data. Bench validation remains open.

## For review · Effective area through the valve pulse

**19 December 2026.** [Section 2.40, pp. 142–146](derivation/pump.pdf) and its [LaTeX source](derivation/valve-area.tex) relate the required flow history to opening, pressure and physical bore. Decisions 23, 26 and 27 remain in force. No mechanism, coefficient, bore, return layout or impeller has been selected.

**Pressure and timing.** Use simultaneous volumetric flow and differential pressure at matching locations. In vented Mode I the chamber limits give an inclusive pressure interval. Keeping the opposite passive check seated adds a strict condition after reseating. At a prescribed positive flow a positive lower pressure limit also constrains effective area from above. A gross forward volume alone gives a necessary capacity bound. Check the actual lift throughout the pulse, signed reflux and the net volume at the intended delivery plane.

**Finding.** At either extremum of flow slope in the ideal quintic move, the flow is $4/9$ of peak. That instant requires more effective area than peak flow if its positive differential allowance is less than $16/81$ of the allowance at peak flow. Even at equal allowance the physical bore requirement can be higher there if the effective area per unit bore area falls below $4/9$ of its value at peak flow. These are analytical comparisons, not assigned pressure or opening histories.

**Design matrix.** Obtain installed loss and opening data for each mechanism and check the active area against the entire admissible interval. Preserve both shared-load checks in the wet modes and resolve the Mode III transfer deficit. Record the controlling port and instant, uncertainty and separate faceplate envelope. Numerical size selection awaits the local pressure histories and mechanism evidence. Keep the high-rate stress check distinct.

**Verification.** [Reproducible arithmetic checks](derivation/check_valve_area.py) passed 50,000 synthetic port comparisons including 1,443 excluded threshold ties and 7,516 accepted physical boundaries. Additional checks cover the three ideal move fractions, volume conservation, 5,000 bore, lift and paired-path cases and 1,000 integrated volume cases. These verify the algebra. Bench calibration and independent validation remain open.

## For review · Flat-disc lift, spring and opening time

**19 December 2026.** [Section 2.41, pp. 147–151](derivation/pump.pdf) and the [LaTeX source](derivation/disc-lift.tex) extend the gap model in Section 2.8 as a reference for mechanism comparison. Retain all eight candidates and both inlet and outlet duties. No valve, hardware dimension, coefficient, pressure allocation or spring value has been selected.

**Geometry and spring.** Apply the port and finite-stop limits together. At a fixed differential allowance and discharge coefficient, doubling flow multiplies the seat diameter bound from the circular port by $\sqrt{2}$ and that from the fixed stop by two. Distinguish independently set preload from a fixed installation compression. Check both ends of the pressure range and the strict opposite-valve condition at the same flow. A static calculation does not establish transient opening or closure.

**Position and clock.** For the ideal single-chamber quintic target with fixed allowance and discharge coefficient, half the peak minimum lift is needed at 22.94% of moving time, after 8.30% of plunger travel. On the shorter sweep in the combined stress check this is 30.59 ms after departure, including pressure build-up. Recalculate the deadlines if the flow target or allowance varies. These fractions refer to the required hydraulic opening, not the fraction of mechanical travel to the stop.

**Transient limit.** Bound the fastest monotone first opening from rest by work and energy. With the same target, spring rate and force bound, halving available time reduces the upper moving mass to one quarter. A candidate that passes still needs a coupled response calculation. A smooth rise from force balance gives cubic initial lift, whereas the ideal reference demands a quadratic start. Check the actual delivery onset and signed beat volume separately.

**Verification.** [Arithmetic checks](derivation/check_disc_lift.py) passed 5,000 geometry and spring cases, 20,000 pressure interval comparisons, 10,000 rising-side inversions, the three splits and four timing rows, and 5,000 comparisons with exact step responses. The small-stiffness and smooth-ramp limits were also checked. Synthetic cases verify the algebra only.

**Next evidence.** Establish how the actual pressure crossing and first flow relate to plunger position. Resolve local pressure, compliance, the signed volume swept by the disc and storage to the meter. Agree on the waveform and beat-volume acceptance measures before ranking mechanisms. Reserve independent bench conditions for validation.

## For review · Flat-disc closure, reverse volume and stiffness

**19 December 2026.** [Section 2.42, pp. 152–157](derivation/pump.pdf) and its [LaTeX source](derivation/disc-closure.tex) compare the closing requirements against the opening constraints of Section 2.41. The flat disc is an analytical reference. Keep the other mechanisms, timing splits, operating modes and supply cases open.

**Clock and measurement.** Time first contact separately from sustained seating, allowing for any rebound before the opposite check opens. Calculate reverse volume at the specified plane from the negative part of signed flow. Separate flow through the closing gap, disc displacement, bounce, seated leakage and intervening storage. PDS-PUMP-001 P04 distinguishes unwanted pump backflow from intended phantom reversal. No per-valve limit follows from mean tracking alone.

**Result.** For an undamped first descent from rest at a prescribed lift under constant reverse pressure, the time to contact decreases with stiffness. Reverse gap volume also decreases for a positive reverse coefficient and differential. Equations (F2.452)–(F2.456) bracket the minimum stiffness analytically. Independent preload and pressure assistance can satisfy both closing checks with no positive stiffness minimum. If the initial lift or load changes with the spring, repeat the coupled calculation. A higher impact energy is a separate design consequence.

**Candidate test.** For one spring specification use the largest closure minimum and the smallest static opening maximum over its assigned duties. A sufficient closing stiffness above the opening maximum alone cannot exclude the spring. Refine the threshold first. Test transient opening, minimum differential, rebound, seating force, tolerance, local pressure and waveform separately. The combined maximum flow and rate remain a stress check.

**Verification.** [Arithmetic checks](derivation/check_disc_closure.py) passed 2,000 independent integrations, including 918 cases with a capped opening, and 6,000 inverse checks of the time or volume threshold. The normalised comparison, signs and integration convergence were also checked. These are synthetic tests. No bench result is claimed.

**Next evidence.** Establish the signed inlet and outlet histories, the earliest opposite opening, the time from contact to sustained seating, the actual starting state and the permitted reverse volume per event from waveform sensitivity. Keep the gap and measurement planes explicit. No numerical deadline, reflux allocation or spring has been agreed.

## For review · Permissible reverse flow and stroke recovery

**19 December 2026.** [Section 2.43, pp. 158–164](derivation/pump.pdf) and its [LaTeX source](derivation/reflux-budget.tex) derive the constraints on one closure event in Section 2.42. No numerical valve limit, performance margin or waveform tolerance is agreed.

**Delivery.** Use the signed volume over a complete mechanical period at the stated meter. P01 allows a total mean error of 2% including expanded uncertainty at compatible loads. If forward delivery equals the target with zero uncertainty, the Mode I comparison at 7 L/min and 180 beats/min leaves 0.778 mL per beat for all uncompensated shortfall. This remains a stress check. The parallel mean covers both pulses. Distinguish the two outlet traces from their combined flow. In Mode III only the cap outlet delivers externally and the transfer deficit still requires a replenishment path.

**Recovery.** At fixed gross forward volume per unit travel, the extra stroke fraction equals the ratio of external branch reverse volume to the target net volume. Check the available stroke against geometry, speed, torque, current and voltage across both sweeps and holds. Recompute at the new load. A measured net volumetric efficiency already includes outlet backflow. Check inlet capacity separately.

**Waveform.** For equal mean delivery, (F2.474) gives a necessary condition on the signed volume deficit within the reversal window at the same measurement plane. Also test peak error, timing and intended circuit reversal under P04. Use matched-load traces to quantify how an event at a pump valve changes pressure and flow at the phantom. Retain both direct and reservoir returns, with and without inlet assistance.

**Verification.** [Arithmetic checks](derivation/check_reflux_budget.py) passed the four comparison rows, 4,000 mean and travel cases, 1,500 branch balances, 1,000 drive interval tests, 23 exact waveform bounds and 3,000 signed trace and sensitivity cases. Integration of a sine reversal converged at second order. These are synthetic tests.

**Next evidence.** Agree the target traces, measurement planes and error limits with the circuit team. Measure signed flow and pressure around each closure, resolve the loaded travel envelope and check the sensitivity on independent loads. Only then allocate the remaining reverse volume to the gap, allowing once for swept volume, rebound and seated leakage.

## For review · Waveform distortion and the valve closure allowance

**19 December 2026.** [Section 2.44, pp. 165–171](derivation/pump.pdf) and its [LaTeX source](derivation/waveform-error.tex) propose a comparison at each specified measurement plane. Retain the PDS limits on mean delivery and individual pressure features. The pulsatile RMS, timing, pressure–flow phase and reversal tolerances remain open. No numerical closure delay, reverse volume or physiological reference has been adopted.

**Measurement.** Preserve the common trigger and physical transit time. Separate the mean bias from the RMS error of the pulsatile component. Normalise the latter by the reference pulsatile RMS only when resolved. Keep signed reverse volume, onset, duration, peaks and phase as separate outputs. In Mode II report the alternating error before averaging beats. Identify any measurement location used as a substitute for another and demonstrate equivalence.

**Timing sensitivity.** For an ideal Mode I quintic delivery pulse, a rigid shift of 1% of a beat gives relative pulsatile errors of 10.20%, 8.59% and 7.58% at the 40/60, 50/50 and 60/40 splits respectively. All preserve mean, volume and peak height. This comparison neither prescribes a timing tolerance nor identifies a valve seating time. The longer ejection leaves less filling time. Retain all three splits at each compatible rate.

**From the circuit back to the valve.** Identify the permitted changes in the selected phantom and arterial outputs with the Windkessel team. Use the baseline error, measurement uncertainty, response sensitivity and model remainder to bound additional disturbances. For a characterised event shape, retain both ends of the interval from (F2.493)–(F2.494). Intersect it with the drive, volume and hydraulic limits of Section 2.43. Cases with unknown tolerances or unmeasured responses remain open.

**Verification.** [Independent arithmetic checks](derivation/check_waveform_error.py) passed 2,000 error decompositions, 3,027 periodic shift integrals, 406 window bounds and 4,000 signed response cases. The periodic integral includes 205 cases with contributions from neighbouring pulses. All 15 initial sensitivities agreed. The largest absolute error in squared relative distortion on the sampled comparisons fell from 0.0003772 to below 0.000000010 on refinement from 32 to 1,024 bins. These checks use synthetic traces. Reserve independent physical loads for validation.

## For review · Resting aortic-root flow and motion comparison

**19 December 2026.** [Section 2.45, pp. 172–178](derivation/pump.pdf) and the [derivation](derivation/reference-wave.tex) assess source flow at 5 L/min and 70 beats/min. **Keep the physical phantom inlet plane open.** The systemic root comparison does not define the abdominal or pulmonary targets. No controller command or acceptance threshold is selected.

**Reference.** Use the central times and reverse volume from Charlton et al., Table A2, with the PEAR net volume and a [pinned template extract and licence](derivation/reference-ordinates.txt). The 79 ms timing originates in Doppler velocity measurements and is a modelling assumption for volumetric flow. Use sign-preserving interpolation and separate lobe areas as specified on p. 173. Retain these as comparison inputs only. The trace is neither a measured subject nor an age-specific target for all 65–84 year olds.

**Shape and cost.** At fixed volume and common onset, changing symmetric quintic duration cannot match both peak timing and peak flow. For the ideal Mode I comparison at 40/60, the split profile from Section 2.15 moves the peak from 171.4 to 79 ms. Relative pulsatile RMS error falls from 74.4% to 28.9% at unchanged peak flow and stroke. Peak acceleration is 2.17 times the symmetric value. Keep all three splits for the loaded comparison and the symmetric pulse as a baseline.

**Circuit interpretation.** The inventory swing needed between the two assumed flow planes in a branch-free path falls from 25.39 to 9.64 mL in that comparison. This volume difference alone does not establish the response of a compliance or size the return reservoir. The 3.99% minimum error is conditional on a non-negative source, fixed volume and this particular signed reference at the same plane. Preserve intended downstream reversal independently from pump leakage.

**Verification and next evidence.** The [checks and export script](derivation/check_reference_wave.py) compare nine commands by piecewise and sampled integration. The [waveform CSV](derivation/PEAR_Root_Flow_Comparison.csv) uses a variable time step in seconds and flows in mL/s. All integrated volumes agree within 0.001 mL. Check loaded drive voltage, current, acceleration and valve timing at matched duty before a motion decision. Obtain paired pressures and signed flows at the selected planes, then check circuit predictions on independent loads.

## For review · Plunger asymmetry and drive limits

**19 December 2026.** [Section 2.46, pp. 179–186](derivation/pump.pdf) and its [derivation](derivation/asymmetry.tex) compare early plunger peaks at fixed stroke and sweep time. No motion command, bore, tolerance or pressure load has been selected. Check both ramps, both sweeps, holds and the repeated thermal duty. An unknown armature limit, braking path or load leaves the assembled result open.

**Reference calculation.** In ideal vented Mode I, use the earlier 1,600 rev/min speed comparison at 5 L/min, 70 beats/min and the 40/60 split. This implies an equivalent 39.42 mm ID for the calculation only. Retain the same displacement per radian across splits and stress checks. Pairs use the RS and McLennan torque constants in that order. With rotor inertia alone, zero imposed load and ideal signed 24 V terminal availability, the earliest peak for 40/60 is 32.74 / 29.98 ms. Adding the estimated Rev F coupling body alone changes those times to 37.78 / 34.61 ms. The finished screw, moving assembly, friction and chamber pressure remain to be included.

**Waveform trade-off.** At 40/60, a 79 ms peak gives 28.91% relative pulsatile RMS error against the Section 2.45 source reference. The lowest calculated error is about 16.85% at 45.76 ms, which puts the peak 33.24 ms early. In the RS calculation, peak current rises from 0.776 to 1.340 A and the steady opposing torque allowance from the upper voltage constraint falls from 68.0 to 36.7 mN·m. Retain the symmetric pulse, reference timing and waveform fit as separate comparisons. Test physical timing independently.

**Stress check.** At 7 L/min and 180 beats/min with the same reference geometry, the short sweep exceeds the voltage allowance on advance at 40/60 and on the fixed symmetric return at 60/40. At 50/50 the earliest peak passing the voltage check is 42.34 / 38.76 ms. Re-evaluate each candidate bore with signed hydraulic loads. Keep the high-rate combination as a stress case, with no simultaneous pressure extreme assumed.

**Verification and next evidence.** [Offline checks](derivation/check_asymmetry.py) cover 104 ramp comparisons, current integration, varying loads, the timing search and [Figure 50](derivation/asymmetry-comparison.pdf). Measure drive inertia and drag and obtain time-aligned position, terminal voltage, armature current, chamber pressures and signed flow. The shared supply current limit alone cannot set the bridge current envelope. Retain both return paths and impeller options. The physical phantom plane remains open.

## For review · Loaded plunger timing and bore

**19 December 2026.** [Section 2.47, pp. 187–194](derivation/pump.pdf) and the [derivation](derivation/loaded-timing.tex) connect signed chamber pressure, mechanical loss, bore, reflected inertia and ramp timing. No cylinder diameter, actuator setting or pressure bound is adopted. Keep the physical phantom inlet location open.

**Two ways to check a load.** When signed traces exist, evaluate both motor equations through both sweeps and holds. Before measurement, use (F2.528)–(F2.530) to bound pressure and loss including their rates of change. The resulting test allows their worst contributions to coincide. Failure of that test alone cannot rule out a particular time history. Check the bridge current, braking, heat, travel and mechanical constraints separately.

**Comparison.** Use the vented Mode I resting example at 5 L/min, 70 beats/min and a 40/60 split with a symmetric return. Include the rotor, estimated coupling body and archived Rev F screw with a proxy density. The 60 mm bore is a discussion point. The 120 mmHg effective pressure bound is a sensitivity coordinate, not a measured chamber load or an inference from mean outlet pressure. Before allocating mass to the moving assembly and other rotating parts, the RS voltage calculation leaves 50.32 N for equivalent losses at 79 ms and 40.26 N at 45.76 ms. See the [timing](derivation/loaded-peak.pdf), [mass](derivation/loaded-mass.pdf) and [bore](derivation/loaded-bore.pdf) comparisons. The 79 ms pressure optimum and loss optimum differ. At that load coordinate, moving from 60 mm to the calculated loss optimum of 61.35 mm gains only about 0.09 N under these assumptions.

**Next evidence.** Preserve the symmetric, reference-timed and lower RMS candidates. Identify the winding and signed armature limits. Weigh the moving parts and establish actual rotary inertias. Estimate the combined drag from position, current and chamber pressures, then separate plunger seal and rod gland effects. Compare pressure and signed flow on independent loads. Keep both return layouts and impeller options. Use 7 L/min at 180 beats/min as a separate stress case.

**Verification.** [Numerical checks](derivation/check_loaded_timing.py) cover 24,048 signed samples with synthetic pressure and drag, 10,000 diameter interval comparisons, 606 mass bounds and 51,000 signed mass tests. No bench validation is implied.

## For review · Seal tolerances, guidance and friction

**19 December 2026.** [Section 2.48, pp. 195–200](derivation/pump.pdf) and [working equations](derivation/seal-guide.tex) cover the piston seal, rod seal and linear rod guide. The design brief requires all three functions. Future procurement is through Simply Bearings or a UCL-approved supplier. No product, nominal fit, seal profile, friction coefficient or bearing type is fixed.

**What the drawing must control.** Use the carriage travel as the proposed datum. Measure the installed guide bore, both radial seal spaces and their offsets over travel, including clamping and operating effects. For the circular-section reference, (F2.543)–(F2.544) allocate the allowable squeeze range between manufacturing variation and eccentricity. The plain guide screen (F2.547) checks both forced interference and maximum overhang. Use the same shaft size in the guide and gland checks. Revisit the contact law for lip seals and the play and compliance model for rolling guidance.

**What the drive must overcome.** Keep rod seal drag in vented Mode I if installed. In both wet modes track the actual differential across each seal. Keep guide reactions separate from axial hydraulic force. Count the new guide once within the existing guide term of Section 2.23. Compare directional breakaway, running losses and the rate-sensitive voltage constraint in (F2.552)–(F2.556). The reference voltage allowance is shared with the rest of the mechanism.

**Next evidence.** Obtain compatible squeeze or interference limits, installed size and form limits, relative alignment under load and material behaviour in the working liquid and cleaner. Measure staged drag with controlled wetting, temperature, pressure, alignment and rest. Separate external leakage from internal bypass. Time command, first motion and actual outlet flow on a common clock. Hold out independent operating cases for verification against the bench.

**Checks.** [Arithmetic checks](derivation/check_seal_guide.py) use 5,000 synthetic cases including 40,000 squeeze corners, two-dimensional guide offsets, shaft coupling, moment reactions and loss envelopes. Hardware performance remains unmeasured.

## For review · Piston seal compression, pressure and drag

**19 December 2026.** [Section 2.49, pp. 201–206](derivation/pump.pdf) and [working equations](derivation/piston-seal.tex) treat one circular-section piston ring as an analytical reference. Product, nominal dimensions, seal count and material remain open.

**Manufacture.** Use (F2.557)–(F2.560) to invert the loose and tight squeeze conditions into a feasible nominal groove root diameter interval. Under fixed fitted section bounds and independent size limits, a unit of additional radial offset allowance consumes four units of the nominal diameter interval. Reassess stretch for each actual root diameter. Check fill, land clearance, groove flanks, extrusion and fluid compatibility separately.

**Force and pressure.** The radial fits of Green and English [93] compare two static numerical restraint conditions. Peak pressure alone does not identify the contact width, pressure distribution, lubricant shear or fraction of load carried by the solid. Use the sliding integral in (F2.563) or measure piston drag directly. Retain the directional restart test. The chamber pressure thrust is already included in the drive model.

**V1 diagnostic.** Under smooth circumferentially uniform response with full contact and small eccentricity, minimum squeeze and the transverse reaction change at first order. The integrated axial seal drag has no linear offset term. Check offset, guide reactions, bypass and drag independently. Compare opposite offsets under matched conditions. No V1 cause is established.

**Evidence to collect.** Measure the installed bore and root over travel, fitted section, temperature and fluid state. Measure the loss after correcting for guide load, inertia and pressure. Vary the sign of the chamber differential independently of stroke direction where possible. Quantify leakage separately from friction and reserve independent cases for bench validation.

**Verification.** [Numerical checks](derivation/check_piston_seal.py) cover 5,000 synthetic tolerance cases, 80,000 size and offset combinations, the published fit evaluation, force symmetry, the small-offset expansion and the ideal split sleeve integral.

## For review · Seal material, lubrication and motor demand

**19 December 2026.** [Section 2.50, pp. 207–213](derivation/pump.pdf) and [working equations](derivation/seal-material.tex) combine three independent reviews of material response, lubrication and experimental identifiability. The following choices are proposed for discussion. Material, hardware, numerical fit and drive settings remain open.

| Review | Consequence for V2 | Discriminating check |
| --- | --- | --- |
| Elastomer response | Hardness can support a sensitivity calculation. Installation age and stationary dwell are separate variables. | Characterise a conditioned coupon and measure relaxation under fixed installed squeeze. |
| Lubrication | Separate boundary friction, fluid shear and pressure thrust in the analytical model. A measured full-bore residual already includes the effect of the pressure reference. | Compare forward and reverse efforts at matched position and both chamber pressures. Record pressure, motion, flow and bypass together. |
| Independent review | Axial drag alone cannot recover both modulus and coefficient in (F2.574). Split sleeve response also depends on angular loading. | Constrain one parameter independently, check the sleeve in several orientations and account for guide reaction. |

**Proposed drive input.** Use the incremental signed force observed after adding the piston seal, correcting each run for inertia, pressure and matched baseline losses. If the guide load changes, attribute the result to the assembly. Keep breakaway, continuous reversal and running drag separate. Carry the signed history into Section 2.47 once. The lead-screw current sensitivity applies only to that transmission.

**Cross-check.** A fully open, concentric annular gap isolates the pressure accounting in (F2.579)–(F2.583). Its residual can change sign while total dissipation remains nonnegative. This benchmark cannot predict leakage or material performance of the installed ring.

**Numerical evidence.** [Independent checks](derivation/check_seal_material.py) evaluate parameter rescaling, the coupon energy derivative, installation time, the split sleeve integral and a finite-volume solution of the annular flow. The maximum scaled error across force, flow and dissipation for 54 synthetic cases fell from about 0.000678 at 16 intervals to 0.000000662 at 512. Each difference is divided by the larger of unity and the magnitude of its dimensionless reference. Seven additional small gaps test the asymptotic conductance. No bench calibration or hardware validation is claimed.

**Next decision.** Agree which controlled changes can be made in a matched test of the guided carriage with and without the piston seal. Establish the measurement uncertainty and acceptable bypass, breakaway and waveform limits before assessing independent assemblies.

## For review · Rod gland and linear guidance

**19 December 2026.** [Section 2.51, pp. 214–222](derivation/pump.pdf) and [working equations](derivation/rod-guide.tex) combine four reviews covering the gland, guide reactions, tolerance verification and bench measurements. A circular-section rod seal and a plain cylindrical guide provide the analytical reference. Both inboard and outboard guidance remain open. No product, material, fit, guide length or drag coefficient has been fixed.

**One rod, two limits.** The largest uniform rod gives the least guide clearance. With full guide play and an overhung gland, the smallest rod can allow enough tilt to produce the most local compression. With an independent fixed offset limit, the largest rod governs compression. If both limits apply, test the changeover in (F2.593) as well as both endpoints. Allow different journal diameters where necessary. A fixed gland must pass (F2.590) separately.

**Manufacturing decision.** Measure the free carriage path in both transverse directions at two axial stations, through both sweeps and after reassembly. Use its offset and slope to bound the guide span together with the allowable offsets at the piston and rod seal. Check the common machining datum, installed guide size after tightening the six bolts, surface condition and full swept journal. A measured unloaded trajectory needs confirmation under load before it can narrow the offset envelope.

**Guide load and friction.** Opposed reactions can add sliding drag even when their net transverse force vanishes. The edge reactions in (F2.597) are a lower bound on total normal load for the assumed span. The spring and beam model tests sensitivity to stiffness after contact. The rolling guide and lip seal alternatives require their own response data.

**Bench decision.** Measure axial effort for a matched unpressurised baseline, guide, gland and combined assembly. Compare the interaction in (F2.602) with repeatability and reassembly uncertainty. Correct pressurised fixture and pump data with the appropriate force balance. Track net liquid escape and inward air separately. Retain the installed seal load in vented Mode I and check the actual wetting state. Reserve independent measurements for validation.

**Verification.** [Arithmetic checks](derivation/check_rod_guide.py) cover 12,000 synthetic geometries with 1,536,000 corner evaluations, 5,000 path and contact cases and 5,000 fixture and pump signal cases. The synthetic sample deliberately includes interior crossovers. Its counts do not estimate manufacturing yield. No bench data have been used to calibrate or validate the results.

## For review · Piston rod diameter and support stiffness

**19 December 2026.** [Section 2.52, pp. 223–231](derivation/pump.pdf) and [working equations](derivation/rod-sizing.tex) connect the shared rod fit to structural load, plunger stroke and delivery. The reference is a solid circular rod with a rotationally compliant carriage joint. No numerical rod size, allowable stress, safety factor, support stiffness, transfer route or material has been selected.

**Loading.** Use simultaneous axial force, acceleration and pressure in (F2.606)–(F2.608). Contact drag and the mass beyond a cut can change which station governs compression. Use the actual section force in the strength calculation. The effective pressure correction in (F2.609) is local to a fully wetted free segment. A wet assembly needs consistent pressure and interface forces. Keep tension and stress reversals for joint retention and fatigue checks.

**Decision on support.** Until the guide or piston restraint is characterised, compare an unbraced spring-supported rod with an ideal clamp. For fixed joint stiffness, the critical load of that unbraced family cannot exceed rotational stiffness divided by the joint-to-load span. If the required stability load reaches this limit, reconsider the joint, span, loading or restraint before increasing stock diameter. Measure angular compliance relative to the frame, including its variation through travel and after reassembly. ISO/TS 13725 excludes internal rod buckling from its scope.

**Delivery.** Check both commanded and actual plunger endpoints. Mode II can impose a two-sided area band when the rear and cap efficiencies differ. Mode III still needs a periodic balance across the transfer line and cap. The geometric deficit criterion alone cannot establish that balance. Recalculate mass, gland contact, guide drag, drive demand and clearances at each candidate size. Retain the tolerance crossover from Section 2.51 and separately report the high-flow, high-rate stress case.

**Verification.** [Numerical checks](derivation/check_rod_sizing.py) use 12,000 synthetic coupled cases, all 100 plotted samples and five meshes for the independent slope calculation. The first stability root matches the two numerical columns of Pinarbasi [107], Table 2, for six finite positive stiffnesses. At dimensionless stiffness 10, the adjacent Exact entry reads 2.0517 and the numerical columns give 2.04167. The derived root squared is 2.04166951. Across six stiffnesses and four subcritical loads, maximum relative errors at 256 elements were 0.00000285 for critical load, 0.0000520 for joint moment and 0.0000542 for tip displacement. The tests establish numerical consistency. Calibration and independent bench validation remain outstanding.

## For review · Carriage to piston rod connection

**19 December 2026.** [Section 2.53, pp. 232–241](derivation/pump.pdf) and [working equations](derivation/rod-joint.tex) compare the Rev B pin, screws on flats, a split clamp, a threaded shoulder and a captured floating head. Keep the horizontal cross-pin and provisional top M3 screw of the V1.3 Rev B sketch distinct from the earlier two perpendicular grub screws. The reference drawing is provisional. No V2 joint, fit, load allowance, permissible play or preload has been selected.

**First comparison.** With the cross-pin secured independently, compare top screw disengaged and seated under the same assessed fixture conditions. Record the push–pull force against local displacement, residual slip at unload, free rod centreline in both planes and added reaction after fitting the guide. A top screw can take up clearance while shifting the rod axis. Check the pin for the full thrust before crediting friction. For an illustrative 2.4 mm centred hole through an 8 mm rod, 62.38% of the gross section remains. Actual rod drilling, strength and fatigue resistance require separate evidence.

**Timing.** Under the full flank reversal and stationary rod assumptions of (F2.644), 0.10% of travel in free play consumes 4.76% of the quintic moving time. Evaluate each sweep and distinguish mechanical recontact from actual delivery. Apply endpoint shortening once using (F2.623).

**Alignment and support.** First check radial and angular fit across the full stroke. The reference unbraced column gives a strict lower rotational stiffness. The guide can impose an upper stiffness after first contact. Use (F2.652) only under the stated constant dead load, fixed free mismatch and single-contact conditions. Check the other edge using (F2.653). Rebuild the model when actual forces vary along the rod, a released direction depends on guide support, or the load line follows the rod. Correct the datums before adding float. Compare a preloaded shoulder if pin take-up governs. Repeat the stability and loaded alignment checks for every replacement.

**Verification.** [Numerical checks](derivation/check_rod_joint.py) cover 6,000 synthetic grip, preload and fit cases, 6,000 single and paired contact cases, the area integral, motion inversion, and both plots. A separate piecewise-linear slope calculation used 192 comparisons per mesh across six meshes. Its largest relative flexibility error fell from 0.00977 at 16 elements to 0.00000954 at 512. The opposed-edge example gives signed dimensionless reactions of −48.304 and +28.423. No experimental load or calibration follows from those examples. Keep the notebook and pump modules unchanged until agreement.

## For review · Carriage loading and linear guides

**19 December 2026.** [Section 2.54, pp. 242–252](derivation/pump.pdf) and [working equations](derivation/carriage-guides.tex) follow the carriage from the nut to the rod joint. Compare two round shafts with four flanged bushes first. If transverse installation error drives drag, compare a laterally floating second pair under the same loads. The V1.3 Rev B geometry is a reference. No bushing type, shaft stock, allowable reaction or carriage thickness has been released for V2.

**Drawing check.** Confirm whether 8 mm includes the 2 mm flange, where the bore carries load and whether the intended seat alters clearance after assembly. With uniform barrel contact and the 24 mm body, a 6 mm insertion gives 18 mm between reaction centres. An 8 mm insertion gives 16 mm. At 100 N axial force and 65 mm offset, the ideal equal-share bush reactions are 180.6 and 203.1 N respectively. The longer active barrel lowers average projected pressure despite the higher reaction. Neither the 64 mm transverse shaft pitch nor the 8.10 mm piston rod bore sets that spacing.

**Guidance.** Equations (F2.658)–(F2.661) show three redundant reactions in the four-point model. A primary pair with one vertical follower restrains all five unwanted rigid motions but doubles the primary reactions under pure pitch. Check minimum spacing, pressure distribution and available travel using (F2.663)–(F2.665). Include preload, misalignment, nut torque and signed guide friction. The rod offset alone does not set a locking threshold. Test the actual contact arrangement in both directions.

**Position and compliance.** Use the measured effective shaft span and end restraints. With the illustrative 150 mm simply supported span, 8 mm diameter, 200 GPa modulus, 110 mm travel, 18 mm axial spacing and constant 100 N comparison, the mean height shift peaks around 43 mm either side of centre. The largest pitch occurs at the ends. Record guide position, carriage pitch, pin travel, plunger travel, applied loads and drag on one clock. Use the simultaneous correction (F2.679) only if position is measured at the nut. Keep the sensor boundaries from Sections 2.51–2.53.

**Verification.** [Reproducible checks](derivation/check_carriage_guides.py) cover seven constraint ranks, five geometry cases and 6,000 signed equilibria with independent stiffness solves, spacing inversions and drag checks. An independent cubic beam discretisation confirmed deflections, reactions and maximum bending moments for 2,000 synthetic cases and both Figure 75 profiles at 81 positions. Numerical consistency does not validate the real contact or end restraints. Retain the existing notebook and model implementation until review.

## Decision 28 · Four brass bushes on steel shafts

**Agreed on 19 December 2026.** Use four brass bushes, two per steel shaft. The pair of shafts restrains rotation about the leadscrew. Machine the carriage, piston rod and plunger. This settles the guide arrangement discussed in Section 2.54. The fits, shaft supports and carriage material remain open.

## For review · Machined carriage profile

[Section 2.55, pp. 253–254](derivation/pump.pdf) and [its drawings and equations](derivation/carriage-shape.tex) compare profiles at equal depth and a common volume limit. Carry the solid taper B into the next CAD review. Use the Rev B interfaces, a 28 mm rod head, a 44 mm theoretical root and R9 blends. Machine the three parallel bores in one setup. The old switch pusher needs new mounting centres at 24 mm body depth.

The [14-profile comparison](derivation/carriage/README.md) predicts 27.5% less pin displacement for B than the straight reference A under the same idealised 100 N axial load. The wider, pocketed C gives 2.6% less displacement than B. Only the four finalists were refined. The fixed nut floor can carry some pitch moment. Check the actual pin contact, screw torque, flexible guides and reversing load history before accepting a geometry or load rating. The study leaves the pump model and notebook unchanged.

## Pending validation · From outlet opening to delivery

[Section 2.8](derivation/operating.tex) extends the pressure balance to a chamber exchanging liquid. The reference case is a passive, spring-loaded flat disc. This is a candidate geometry for the derivation. No valve type, spring or diameter has been selected.

- Keep differential pressure, lift, open passage area, effective flow area and external mounting dimensions distinct. The binary valve state records the intended route. A valve may be only partly open.
- For a catalogue valve, start with measured pressure loss against flow for the complete part. For a custom valve, characterise the relationship between pressure, lift and gap flow. Avoid applying a spring threshold twice.
- Compare pulse onset, peak pressure loss, signed volume and reverse flow against synchronised measurements. Distinguish moving-disc displacement from flow across the seat. Flag unintended valve overlap.
- Confirm the pressure budget, motion profile and operating cases before assigning a numerical minimum effective area. Where transient evidence is missing, record an unknown result in the matrix.

## What the V2 brief fixes

| Starting point | What remains to prove |
| --- | --- |
| Lead screw and variable stroke | Decision 16 sets a direct drive and nominal 12 mm lead. Verify measured travel per turn, usable stroke, motor curve, driver limits, backlash and moving inertia. |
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
