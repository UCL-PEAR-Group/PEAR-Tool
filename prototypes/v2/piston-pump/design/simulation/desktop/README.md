# PEAR V2 desktop simulation

Start with the [platform setup guide](../../../../../../SETUP.md) for Arch Linux, Ubuntu or Windows. From the checkout root on Linux, run `python3 pear.py run`. On Windows use `py -3.12 pear.py run`. No browser is required to run the example or edit its operating duty.

This Qt Quick application examines one Study 30 motion case at a time. The [original handler](../../GUI_REVIEW.md) remains available for the full design study, including hardware sizing, valve research and case export. Preserve the full study separately. One motion case cannot reconstruct it.

## Run a case

1. Choose **Open case** for a Study 30 export or start with the supplied [example](../example.json). The centred plunger is an illustration before calculation. The planned cycle shows the command timing.
2. Use **Edit duty** to select a route, flow in L/min, rate in bpm and timing split. The required stroke updates as you type or move the sliders. For Mode II the timing applies to the move and hold in each of two beats. For I and III it applies to advance and return in one beat. A uniform disc requires equal moves without dwell.
3. **Apply as new case** creates a separate input snapshot and clears the previous result from view. Bore, rod, plunger, clearances, design stroke, internal length, utilisation and drive remain fixed. Both the previous case and its saved results remain on disk. Use **Cancel** to keep inspecting the previous result.
4. Select **Run simulation**. The C++20 kernels and Python verifier run in a separate process. The default grids use 1,000 and 2,000 intervals per beat. A short disc ramp may need a finer [command-line run](../README.md#first-run) using `--intervals`. Open that completed folder in the desktop.
5. Choose **Open run** for a folder containing `manifest.json`. **Verify** repeats the file checks and motion reductions. Recheck after any external change. Keep the manifest, CSVs and PDFs together. Verification does not independently rerun the solvers or authenticate the author.

## Inspect a result

- **Cycle** pairs the section with a phase timeline and one time trace. Play once or repeat at 0.25×, 0.5×, 1× or 2×. The buttons beside Play jump to phase boundaries. Left and Right step individual samples. Home and End jump to the cycle boundaries.
- **Plots** expands the graph. Choose Flow, Position or Velocity and drag on the graph or timeline. The marker always uses the nearest full-resolution sample. Shaded intervals mark holds. Position is absolute displacement from the rear inner plane, positive towards the cap. Velocity is signed. The axial scale inside the barrel is linear. Vertical dimensions, wall thickness, end plates and external rod length are schematic. For geometry inspection use the [CAD workflow](../README.md).
- **Results** reports ideal mean flow, sampled peaks, grid sizes, residuals, revision, environment and equation references. **Motion PDF** opens the Matplotlib report. This is prescribed motion with unit delivery. Actual delivery, pressure, motor load and stresses require separate evidence. Mode III needs replenishment.

## Reproducibility

Run `python3 pear.py check` from the repository root on Linux or `py -3.12 pear.py check` on Windows. The automated checks exercise snapshots, changed input detection, duty edits, verified traces, resizing, channel switching, phase navigation, playback, verification and error recovery. On Linux run `QT_SCALE_FACTOR=1.5 python3 pear.py check` to include fractional scaling. Native file dialogues, desktop file associations, compositor behaviour and GPU rendering still require a real desktop session.

By default, each operation has a new directory under `~/PEAR-results/desktop`. Pass `--results DIRECTORY` to the launcher for a different writable location outside the checkout and completed runs. **Job files** opens the working folder with the input, execution log, job metadata and any chart cache. An edited case retains the original example or trial provenance and records its parent snapshot path and digest in its own `job.json`. The next run records that input path. Preserve both jobs when tracing a derived case. **Run folder** opens the verified output. Failed jobs retain diagnostic files.

See the [architecture and equation map](PLAN.md) for the scope of the numerical checks.
