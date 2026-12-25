# Study 30 desktop preview

Open one exported command, run the existing calculation and inspect its verified traces. This optional viewer leaves the [browser study editor](../../GUI_REVIEW.md), the C++ kernels and the [CAD and solver workflow](../README.md) independent. See the [design plan and equation map](PLAN.md) for the decisions and limits.

## Launch on Linux

Use the software branch with Python 3.12 and venv, Git, GNU Make, a C++20 compiler and Node.js. From the repository root, create a dedicated environment on first use.

```bash
cd prototypes/v2/piston-pump/design/simulation
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r desktop/requirements.txt
make test
python -B -m desktop
```

For subsequent launches activate the same environment, use `make` after changes to the kernels and run the last command. A Linux desktop is needed for interaction. The default case is [example.json](../example.json). Pass an exported JSON path or a completed run directory as the positional argument. Use `--results DIRECTORY` to override the default job location under `~/PEAR-results/desktop`. Keep it outside the checkout and existing runs.

1. **Open case** checks one Study 30 export and saves an exact snapshot. Use **Download study** separately in the browser to preserve the full design. Reopen a changed case before using it.
2. **Run** uses the snapshot. A new job contains a new `run/` directory and its own log. Wait for completion before closing. The default coarse and fine grids have 1,000 and 2,000 intervals per beat. For a finer disc ramp, use the [CLI](../README.md#first-run) with `--intervals` and open its completed folder here.
3. **Open existing run** selects the directory containing `manifest.json`. **Verify** rechecks it. Both read a point-in-time record. Recheck after any external change. A successful check covers the file inventory, hashes and recomputed motion summaries. It does not authenticate the author or independently rerun each solver. Keep the manifest, CSVs and PDFs together and never annotate that folder.
4. Click or drag along the graph, use the time slider or play a cycle. The arrow keys step one sample. Home and End go to the two cycle boundaries. Times, position and ideal outlet flow come from one fine-grid row. The horizontal scale inside the barrel is linear. The vertical scale, wall, outer rod length and plate thickness are schematic. Use the separate VTK viewer for geometry checks.
5. **Run details** shows the recorded revision, numerical environment, reductions and equation references. **Job files** opens the job with the local metadata, log and preview. **Run folder** opens the completed output. Files in a failed job are retained for diagnosis. A subsequent run always uses a new directory.

The display distinguishes the geometric travel, centred limit, design stroke and current command. An off-grid advisory is independent of the v1 validator. The verified example is a synthetic test. Mode III requires make-up liquid. Flow at the phantom, measured position, motor load, pressure and stresses remain unavailable.

## Repeat the checks

From the same activated environment after `make test`, run

```bash
pyside6-qmllint desktop/*.qml
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
    python -B -m unittest -v desktop.test_worker desktop.test_controller desktop.test_window
```

These tests use temporary job folders. They check snapshot preservation, input rejection, changed CSV detection, exact cached trace values, duplicate action handling, scrubbing, playback, resizing and recovery. Qt offscreen tests do not exercise native file dialogues, file associations, the window manager or a GPU. Test those on the target Ubuntu installation. The CAD checks and external verification cases have separate dependencies.

[Qt for Python process API](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QProcess.html) · [Qt Quick and QML](https://doc.qt.io/qtforpython-6/tutorials/basictutorial/qml.html)
