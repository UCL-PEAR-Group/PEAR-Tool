# PEAR V2 desktop design plan

**25 December 2026 · Proposed for [issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2) · Software baseline [9231f57](https://github.com/UCL-PEAR-Group/PEAR-Tool/commit/9231f57d3d07ab4f816d535304943dd973f6140a)**

The desktop checks whether a particular cylinder can accommodate a prescribed command and shows ideal displacement throughout the cycle. Keep the [browser handler](../../GUI_REVIEW.md) for sizing, comparison and full study editing. Study 30 exports **one motion case**. It cannot restore the study, establish loaded capability or control a pump.

## Architecture and ownership

| Layer | Proposed responsibility | Reason and review point |
| --- | --- | --- |
| Qt 6 Quick Controls | QML presents the case, parameter groups, spreadsheet, section views, trace cursor and run provenance. Use optional PySide6-Essentials 6.8.3 in `simulation/desktop`. | Reuse Python orchestration. Consider a C++ Qt host if deployment or measured responsiveness requires it. Keep the CLI independent of Qt. |
| Python controller | Launch `python -B -m desktop.worker` with one of `open`, `run`, `verify` via asynchronous QProcess from the simulation directory. Use the active interpreter and separate arguments. | Process isolation keeps numerical work off the UI thread. Consider persistent workers only if repeated start-up dominates measured batch time. |
| Existing simulation | [run.py](../run.py) owns parsing, validation, execution, reduction and verification. [motion.cpp](../motion.cpp) owns the two drive laws and SI histories. [plots.py](../plots.py) owns scientific reports. | Keep the command line and desktop on the same calculation path. QML displays recorded values and never reconstructs trajectories. |

**Open case** snapshots the original bytes and applies `read_json` and `validate`. Show the filename, digest and source. Reject duplicate keys, missing or extra fields. Keep project notes, duty classification and UI state outside `PEAR-motion-1`. A changed source requires reopening to use the new bytes.

**Edit duty** creates a new Study 30 input with fixed hardware. In `duty.py`, convert flow in L/min to mm³ per beat using 1,000,000 × flow / rate. Divide by the shared `run.delivery_area_mm2` for the stroke in mm. Mode II uses the mean effective area of the cap and rod faces. Modes I and III use cap area. Reapply `run.validate`, including the design stroke and drive timing limits. Check the parent bytes again on Apply. The new job records the parent path and SHA-256. It retains the existing schema and example or trial provenance. A preview checks geometry only.

**Assembly and Sheet** use [parameters.py](parameters.py) as the common input schema. A draft separates the 13 editable motion fields from ten CAD fields. Preserve example or trial source, unmodified derived inputs and the motion schema. Changes to the design stroke, utilisation, plunger thickness or clearances recompute internal length through `run.required_length_mm` (F2.24). Flow, rate, effective area and route determine commanded stroke through the existing delivery calculation. Check geometric interference through [cad.dimensions](../cad.py). CAD-only changes do not modify the motion law. The feature snapshot travels with every new desktop run, including motion-only jobs.

**Workbook** accepts saved PEAR-inputs-1 values into the same draft. [design.py](design.py) checks for competing edits. [workbook.py](workbook.py) compares the file digest before encoding and immediately before replacing the file. Writes use a complete sibling file. The link is local to the open case. Derived cells are outputs. Save job snapshots with the workbook when archiving a design.

**3D inspection** uses [assembly.cpp](assembly.cpp) for an orthographic projection of the same five idealised solids defined by [cad.py](../cad.py). [rendering.py](rendering.py) passes immutable dimensions and a pose to the asynchronous Qt image provider. The static preview centres the plunger. Verified animation uses the recorded position, with no interpolation of the motion law. The preview shares dimensions with CAD and is not an independent check of the design.

**Run simulation** creates a unique user job directory outside Git. Pass the snapshot and a fresh, absent `run/` child to `run.execute`. Keep input, logs and preview files beside that child. Preserve failures, including partial output. Disable conflicting actions until the worker finishes. Clear stale results on case change or failure. Select the first permitted coarse grid from 1,000 through 50,000 in steps of ten for which `run.ramp_resolved` gives at least 20 intervals across the shortest non-zero disc ramp. Record both grid sizes. The CLI retains its explicit interval control.

**Verify** calls `run.verify` after execution and on demand. **Open run** applies the same check before showing results, writing diagnostics elsewhere. Scope success to file hashes and recomputed motion reductions against `PEAR-run-1`. Expose revision, dirty state, grid sizes and available tool versions. Never add files inside a completed run.

## Engineering display contract

Use the [working derivation](https://github.com/UCL-PEAR-Group/PEAR-Tool/blob/4f55c610ee416e52a68f55a4a9929dca15e9e7ff/prototypes/v2/piston-pump/derivation/pump.pdf) and [decision docket](https://github.com/UCL-PEAR-Group/PEAR-Tool/blob/4f55c610ee416e52a68f55a4a9929dca15e9e7ff/prototypes/v2/piston-pump/DOCKET.md) as read-only references. Equation numbers below refer to that revision.

| Display | Equation or decision | Implementation and constraints |
| --- | --- | --- |
| Common hardware | G1.1–11, F2.17–24, decisions 05–06 | [Barrel sizing](../../valves/barrel26.js) and `run.validate`. Show bore, rod, plunger, minimum gaps and internal length in mm. Distinguish total travel, maximum centred travel, design stroke and operating command. Total travel subtracts plunger thickness and both gaps from internal length. Centred travel instead subtracts thickness and twice the larger gap. |
| Selected duty | F2.1–7, F2.10–16, F2.30–32 | [Study 30 export](../../valves/case30.js) assumes unit delivery. Show paired L/min and beats/min, route, drive and timing. Show Mode II as two beats with unequal volumes in mL, each with a move and hold. Mode I vents the rear. |
| Motion | F2.122–123, F2.129–131, F2.138–140, F2.157, F2.169–170 | In `motion.cpp`, `sample` schedules moves and holds. `screw_move` evaluates the quintic. The screw advances 12 mm/revolution. The [Study 28 yoke](../../valves/actuator28.js) maps to `disc_move`. Uniform rotation requires equal moves without holds. |
| Recorded position and flow | G1.21–24, G1.31–39, F2.21, decision 02 | `write_cycle` and `reduce_cycle`. Convert absolute `z_m` to mm from the rear inner plane, positive towards the cap. BDC and TDC are absolute plunger mid-plane positions. Study 29 displacement starts at commanded BDC. Positive chamber flow points outwards. Mode III rear transfer is internal. Show the make-up deficit and mark cap delivery conditional. |

Keep the barrel fixed when switching compatible commands. Version 1 requires equality to the minimum centred length in F2.24 although the derivation permits longer barrels. A different installation needs a versioned contract. Keep the utilisation ceiling case-specific. The [browser grid](../../valves/capacity27.js) restricts duties more tightly than the CLI. Flag off-grid cases independently. Distinguish required, reference and stress duties. Decision 18 leaves 7 L/min at 180 beats/min as a stress check pending approval.

## Display and sampling

`chart.py` reads the verified fine grid, saves a Matplotlib preview and caches time in s, position in mm, ideal flow in L/min and velocity in m/s. The native chart draws directly from the cache. The worker checks the cycle digest again before publishing its result. `phase_ranges` in `duty.py` defines the schedule for the input plan, timeline, hold shading and phase navigation. Verified boundaries use recorded times. A shared boundary takes the next phase label, with the final sample assigned to the last phase.

`series.py` sends normalised recorded time and ordinates in display units to `Trace.qml`. It retains extrema in time order per display column, including the cycle endpoints, with at most 8,192 columns. Only the drawing is reduced. Cursor selection uses the full time grid. Native labels and independent axes keep their text size as the plot changes shape. `Playback.qml` and `Section.qml` read the same sample. Python retains the scientific PDF export. No browser engine or JavaScript handler is embedded.

## Rollout and acceptance

1. **Case review.** Preserve browser export and CLI behaviour. Reject invalid geometry, inconsistent length and a uniform disc with holds. The [older cycle explorer](../../../cycle.py) omits holds and cannot serve as a Mode II timing reference.
2. **Run review.** Exercise both drives and all routes. Check reversal positions, closure, signed balance, individual beat integrals and grid refinement against the [numerical checks](../run.py). Reject a modified CSV in a copy. Preserve the original.
3. **Inspection.** Tie the QML section and interactive traces to one fine `cycle.csv` sample index. Check both reversals, holds and end samples, keyboard stepping, resizing and error recovery. Retain the [manual CAD and VTK workflow](../README.md) for independent datum and interference checks.
4. **Later evidence.** Evaluate FreeCAD FEM with standalone CalculiX via the [unit patch](../ccx/patch.md) and OpenFOAM Foundation 14 via the [pipe fixture](../foam/README.md). These and the C++ benchmarks remain independent of pump results. Keep stress, pressure, actual delivery and motor demand pending.

Work only on `prototype/2-v2-pump-handler`. Leave S02, cavity corrections, residual volumes, gas, compliance, pressure crossing and reserve selection to the analytical workstream until the user names the merge point. Preserve commanded traces separately from measured motion. Calibrate sensors and losses separately, then compare synchronised position, pressure and flow at defined planes on withheld duties with recorded uncertainty. Bench agreement alone cannot establish clinical predictive validity.
