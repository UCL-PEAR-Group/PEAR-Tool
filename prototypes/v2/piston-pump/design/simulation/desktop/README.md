# PEAR V2 desktop simulation

Start with the [platform setup guide](../../../../../../SETUP.md) for Arch Linux, Ubuntu or Windows. From the checkout root on Linux, run `python3 pear.py run`. On Windows use `py -3.12 pear.py run`. The Qt application runs locally. Run setup again after upgrading to build the preview renderer and install the XLSX dependencies.

This Qt Quick application examines one Study 30 motion case at a time. The [original handler](../../GUI_REVIEW.md) remains available for the full design study, including hardware sizing, valve research and case export. Preserve the full study separately. One motion case cannot reconstruct it.

## Run a case

1. Choose **Open case** for a Study 30 export or start with the supplied [example](../example.json). The centred plunger is an illustration before calculation. The planned cycle shows the command timing.
2. Use **Edit duty** to select a route, flow in L/min, rate in bpm and timing split. The required stroke updates as you type or move the sliders. For Mode II the timing applies to the move and hold in each of two beats. For I and III it applies to advance and return in one beat. A uniform disc requires equal moves without dwell.
3. **Apply as new case** creates a separate input snapshot and clears the previous result from view. Bore, rod, plunger, clearances, design stroke, internal length, utilisation and drive remain fixed. Both the previous case and its saved results remain on disk. Use **Cancel** to keep inspecting the previous result.
4. Select **Run simulation**. The C++20 kernels and Python verifier run in a separate process. The default grids use 1,000 and 2,000 intervals per beat. The desktop increases the coarse grid in steps of ten when the shortest disc ramp needs more resolution. The limit is 50,000 coarse intervals per beat. The fine grid always doubles the coarse count.
5. Choose **Open run** for a folder containing `manifest.json`. **Verify** repeats the file checks and motion reductions. Recheck after any external change. Keep the manifest, CSVs and PDFs together. Verification does not independently rerun the solvers or authenticate the author.

## Edit the assembly

Use **Ctrl+1** for Cycle, **Ctrl+2** for Assembly, **Ctrl+3** for Sheet, **Ctrl+4** for Plots and **Ctrl+5** for Results. Plots and Results require a verified run.

- **Cutaway** sections the housing to expose the piston. **Solid** shows the outside. **Exploded** separates the five parts with illustrative spacing. **Piston** isolates the rod and plunger. **Axial** shows the dimensioned schematic.
- In 3D, drag to orbit, use the wheel or **−** and **+** to zoom, and double-click or use **Reset** to return home. **Side**, **Rod end** and **Cap end** give orthographic views. **Cycle** pairs the axial schematic with a synchronised 3D cutaway above the graph. Choose **+ Solid** to see the exterior or **Axial** to expand the schematic.
- Select **Cylinder**, **Plunger**, **Plates** or **Duty**. Dimensions are in mm. Shaft and plunger clearances are radial. Groove pitch is centre to centre. Enter ratios as fractions, e.g. 0.9 for 90%. Calculated dimensions update as you edit. A valid draft shows a centred preview. Play or scrub an applied, verified case for the recorded motion.
- **Apply inputs** creates a new case. **Discard** restores the previous case. While a draft is pending, the previous run stays on disk and its plots are hidden. After applying, select **Run simulation** to recompute.
- The preview uses the same dimensions as the optional CadQuery export. The 3D renderer draws analytic surfaces directly. It does not load a STEP mesh. **Run + STEP** requires `pear.py setup --cad` and writes five solids at commanded BDC plus display meshes. Threads, seal solids, joint details and loads are outside this model. The ports and grooves are illustrative.

**Restoring geometry.** A standalone Study 30 export supplies the motion case. Additional CAD dimensions start from [features.json](../features.json). Opening an applied desktop job's `input.json` or `duty.json` with its intact `result.json` and `features.json` restores both checked snapshots. For completed runs, use **Open run** on the folder. A warning identifies legacy runs that lack the feature file.

## Link raw inputs

The native **Sheet** grid and the parameter panel share one draft. Their edits appear immediately in both views. **Raw inputs** holds 23 values. **Calculated** shows nine read-only dimensions. Definitions, units and row numbers correspond to the workbook.

1. Start with an applied case. Select **New XLSX** to create and link a new workbook outside completed runs. **Link XLSX** reconnects an existing PEAR workbook with the same example or trial source. Opening another case ends the connection.
2. Use **Open file** or open the workbook in a spreadsheet editor. Change only the blue cells in `Inputs!D6:D28` and save. PEAR checks the file every 1.2 seconds when idle. **Reload** reads it on demand. External saves enter the draft for review. They never launch a run.
3. Check the dimensions and any warnings. Close the spreadsheet editor before writing back, especially on Windows. **Apply and sync** saves the raw inputs and recalculated **Derived** values to the workbook and creates a new case. Reopen the file in the editor to see the saved values. The workbook contains values only. Calculated cells are ignored on import.
4. If both copies changed, **Reload** replaces local edits after confirmation. **Unlink** keeps the local draft and leaves the workbook untouched. Discarding an incoming draft disconnects its workbook. To retain both versions, unlink, apply locally, then choose **New XLSX** with another filename.

Keep the PEAR template intact. The link accepts local, values-only .xlsx files up to 2 MiB with the two expected sheets. Headers, keys, units and source are checked. Formulas, macros and external links are rejected. An input that would lose precision at 15 significant digits is stored as decimal text. The app preserves the full value. A link covers saved files on disk. Unsaved edits in another program are invisible to PEAR.

## Inspect a result

- **Cycle** pairs the section with a phase timeline and one time trace. Play once or repeat at 0.25×, 0.5×, 1× or 2×. The buttons beside Play jump to phase boundaries. Left and Right step individual samples. Home and End jump to the cycle boundaries.
- **Plots** expands the graph. Choose Flow, Position or Velocity and drag on the graph or timeline. The marker always uses the nearest full-resolution sample. Shaded intervals mark holds. Position is absolute displacement from the rear inner plane, positive towards the cap. Velocity is signed. The axial scale inside the barrel is linear. Vertical dimensions, wall thickness, end plates and external rod length are schematic. For geometry inspection use the [CAD workflow](../README.md).
- **Results** reports ideal mean flow, sampled peaks, grid sizes, residuals, revision, environment and equation references. **Motion PDF** opens the Matplotlib report. This is prescribed motion with unit delivery. Actual delivery, pressure, motor load and stresses require separate evidence. Mode III needs replenishment.

## Reproducibility

Run `python3 pear.py check` from the repository root on Linux or `py -3.12 pear.py check` on Windows. The automated checks exercise geometry and motion snapshots, changed input detection, workbook conflicts, 3D projection, draft edits, verified traces, resizing, channel switching, phase navigation, playback, verification and error recovery. On Linux run `QT_SCALE_FACTOR=1.5 python3 pear.py check` to include fractional scaling. Native file dialogues, desktop file associations, compositor behaviour and GPU rendering still require a real desktop session.

By default, each operation has a new directory under `~/PEAR-results/desktop`. Pass `--results DIRECTORY` to the launcher for a different writable location outside the checkout and completed runs. **Job files** opens the working folder with the input, execution log, job metadata and any chart cache. An edited case retains the original example or trial provenance and records its parent path, motion and feature hashes and any linked workbook digest in its own `job.json`. The next run records that input path. Preserve both jobs when tracing a derived case. **Run folder** opens the verified output. Failed jobs retain diagnostic files.

See the [architecture and equation map](PLAN.md) for the scope of the numerical checks.
