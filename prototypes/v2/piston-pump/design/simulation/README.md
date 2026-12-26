# Study 30 · Run a pump case

Use the existing handler for design decisions. Each run takes one immutable motion case and, optionally, a separate set of CAD features. A successful run establishes numerical consistency of a prescribed command. It cannot establish actual delivery or motor, valve, pressure, seal or stress capability. [Equation map, solver choices and verification plan](ARCHITECTURE.md).

For the Qt 6 Quick/QML desktop, interactive 3D preview and XLSX input sheet, see the [desktop plan](desktop/PLAN.md) and [launch instructions](desktop/README.md). The command-line workflow below runs independently of Qt.

## Local development

Keep work on `prototype/2-v2-pump-handler`. On Ubuntu, use Git, GNU Make, a C++20 compiler with floating-point `from_chars`, a current Node.js LTS and Python 3.12 with venv. The C++ programs depend only on the standard library. The tested build used GCC 14.2, Node 24.24, Python 3.12, NumPy 2.3.5 and Matplotlib 3.10.8 on Debian 13. The numerical pins were also installed in a fresh Python 3.12 environment on Debian 13. A fresh CAD install and Ubuntu execution remain to be checked. These are direct package pins. Keep this environment separate from the earlier notebooks.

From the repository root, use

```bash
cd prototypes/v2/piston-pump/design/simulation
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-cad.txt
make test
python -B test_cad.py
code ../PEAR_V2.code-workspace
```

For numerical work alone install `requirements.txt` instead and omit CAD commands. VS Code process tasks resolve `python3` through the inherited PATH. Start VS Code from the activated environment or set its task command to that environment's interpreter. Check the active terminal with `python3 -c 'import sys; print(sys.executable)'`. The **PEAR 30** tasks run here, in the simulation directory. Rebuild after source changes. Existing **PEAR 29** tasks still cover the browser, JavaScript suites and earlier MAPDL preparation.

## First run

Open [the handler](../PEAR_GUI_Review.html) locally. In **Valves → Port duty → Study 29 → Try worked example**, inspect the required pair list, the diameter candidates and the recalculated length. In **Study 30** choose a test command. Download **Motion case · JSON** and retain **Download study** separately. The included [example](example.json) is reproduced by the JS regression from three Mode II sizing duties. The browser example also sizes other routes. The exported command and barrel match in this example because the installed port bounds and coverage allow it. The compact case carries the resolved travel and geometry only.

From the simulation directory, choose a new run folder each time. Use an exported JSON path in place of `example.json` to exercise another row.

```bash
run_dir="$HOME/PEAR-results/study30-001"
python -B run.py example.json "$run_dir" --features features.json
python -B run.py --verify "$run_dir"
python -B view.py "$run_dir" --check
python -B view.py "$run_dir"
```

Omit `--features features.json` to run without CAD and skip both viewer commands. `--intervals 1000` sets the coarse intervals per beat. A second run doubles this resolution. The viewer uses VTK with OpenGL and requires a graphical session with X or XWayland on Linux. Use the arrow keys to step through recorded samples, B to hide the barrel, Home and End for cycle boundaries, and drag to orbit. The headless check verifies STL topology, part volume and BDC/TDC registration. It cannot test a graphics driver.

## Read a run

| File | Meaning |
| --- | --- |
| components.json | Desktop drawing metadata with five independent materials and paired size deviations in mm. Omitted from older and CLI-only runs. |
| case.json, features.json | Original inputs. Desktop runs retain the feature file even without CAD export. CLI runs include it when supplied. Dimensions are in mm. |
| coarse.csv, cycle.csv | SI samples at two resolutions. Positive z is towards the cap. Positive Qcap and Qrod mean out of each respective chamber. Qout is the ideal external discharge. |
| elastic.csv, pipe.csv | Five radial meshes each. **Independent, fixed benchmark problems**, identical across pump commands. See [cylinder](cylinder.md) and [pipe](pipe.md). |
| motion.pdf, refinement.pdf | Matplotlib plots generated from the saved CSV columns. |
| cad/pump.step, cad/*.stl | Five editable-by-regeneration solids at commanded BDC and display meshes. STL is unitless, interpreted in mm. |
| manifest.json | Completion record, Git state, source and binary digests, measured software versions, case hashes and reduced metrics. |

A failed run may leave partial files. Only use folders with a completed and verified manifest. Verification compares file hashes and recomputes motion reductions. Keep notes and external solver outputs in sibling folders. Preserve the run and full study together. For an archival environment record, save `python -m pip freeze` alongside the run. Rebuild the three binaries from the recorded revision instead of transferring machine executables.

## External tools

The external fixtures have separate commands. Use a new folder outside the repository for each. Confirm the target Ubuntu release before choosing packages. The first command reports executables on PATH. Check the solver and mesher paths configured in FreeCAD separately. Load the OpenFOAM environment before launching VS Code if using its task.

```bash
python3 -B external.py
python3 -B external.py ccx "$HOME/PEAR-results/patch-001"
source /opt/openfoam14/etc/bashrc
python3 -B external.py foam "$HOME/PEAR-results/pipe-001"
```

These commands copy only the fixture inputs and save their hashes and solver logs. They check for output files. The corresponding verification notes define the numerical checks to perform on the real results before automating further processing. There are no inferred external results in the plots.

- **FEA.** Evaluate [FreeCAD FEM with Gmsh](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/FEM_Install.md) first on Linux. Run the [unit patch](ccx/patch.md) with standalone CalculiX, then check the imported fields against the numerical results. Use [CalculiX GraphiX (CGX)](https://www.calculix.de/) as a fallback. Record tool versions and keep the same solver build for comparisons.
- **STEP review.** Check all five solids, the rear datum and interfaces in mm. Use N and MPa for static analysis, adding s and tonnes for dynamics. Save the native .FCStd file and [export the solver deck](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/FEM_SolverCalculixCxxtools.md) outside the verified run. Keep legacy APDL files separate despite the shared .inp suffix.
- **CFD.** Select [OpenFOAM Foundation 14](https://openfoam.org/download/14-ubuntu/) for the first Ubuntu runs. Follow that release's setup, load its environment and record `foamVersion` and the installed package revision. Check the path to `blockMesh`, `checkMesh` and `foamRun` before running the [pipe check](foam/README.md). Use ParaView for field inspection. Record the solver version and raw log with every case.

The production external solvers have not been run here. The fixture checks and acceptance targets in this directory are numerical verification aids only.

## Comparing the two drives

Export each drive with the same source, case geometry, duty and split. Process the files in different directories. For an overlay use `python -B compare.py SCREW_RUN DISC_RUN NEW_PDF`. The script verifies both folders, checks the case inputs against each other and plots only the fine CSV traces. For a static illustration of the example assembly, the optional Blender 4.3 script uses `blender -b -t 4 --python render.py -- CAD_FOLDER OUTPUT.png`. The view separates the plates and cuts the display barrel only. It does not modify STEP geometry or produce numerical results.
