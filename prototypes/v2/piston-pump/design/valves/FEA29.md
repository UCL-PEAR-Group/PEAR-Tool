# PEAR V2 · Local handler development and Ansys preparation

## Open the checkout

Use the existing `prototype/2-v2-pump-handler` branch. The [workspace](../PEAR_V2.code-workspace) opens the repository root, so Git and Codex can see the history and the full pump model. From the repository root on Linux, run

```bash
git status --short --branch
code prototypes/v2/piston-pump/design/PEAR_V2.code-workspace
```

If the VS Code command is unavailable, use **File → Open Workspace from File**. Run **Tasks: Run Task** and choose **PEAR 29 · Inspect local tools and ANSYS paths**. Supply absolute paths without surrounding quotes when prompted. Keep generated files and bench records outside the checkout.

The preflight inspects local paths only. [Ansys 2026 R1 platform support, p. 4](https://ansys.synopsys.com/content/dam/it-solutions/platform-support/2026-r1/ansys-r1-2026-platform-support-by-application-product.pdf) lists Ubuntu 22.04 and 24.04 LTS x86-64 for Mechanical APDL. Confirm the actual release, institutional licence, installation and supported host before using a solver. All the preparation steps below run without Ansys.

## Edit, build and check

Use **Open offline handler** or open [PEAR_GUI_Review.html](../PEAR_GUI_Review.html) directly in a browser. The checked-in HTML is generated. Edit the source modules, rebuild, then include both the source and regenerated HTML in the same commit. The [handler guide](../GUI_REVIEW.md) describes the controls. From the repository root, use

```bash
cd prototypes/v2/piston-pump/design
python3 -B valves/ubuntu29.py preflight
python3 -B valves/build.py
python3 -B valves/build.py --check
python3 -B valves/ubuntu29.py node-tests
python3 -B valves/fea29_test.py
```

The remaining commands use this design directory. The checks use Python 3 and Node.js. The independent CSV reader needs Python 3.9 or later and the standard library. The offline equations are embedded SVG. To change them, edit [motor_equations.py](motor_equations.py), run it with pdfLaTeX and PyMuPDF available, then rebuild the handler. For the separate worked note, use Node.js, Python with NumPy and Matplotlib, and pdfLaTeX with Latin Modern. Omit the last flag for JSON and plots only.

```bash
python3 -B valves/motor_report.py "$HOME/PEAR-results/study29-note" --pdf
```

## Prepare one set of simultaneous events

1. Open **Valves → Port duty → Study 29**. Choose one hydraulic mode under **Test a pair**. Choose the pair or required rows together, set the ratio, and review all warnings. The demo uses hypothetical inputs. Measured pressures should refer to the two chambers with the same gauge reference.
2. Save **Motor · CSV** and **FEA events · CSV** together with the study, CAD revision, inputs and Git commit. The first contains electrical checks and the second is the input for the Python tool. For each motion direction the latter keeps a full row at maximum absolute thrust, output torque and piston acceleration. Different criteria can identify the same instant. These are demands even when the motor bounds are exceeded.
3. Run **Prepare MAPDL files without solving** with the events CSV and a new directory. The following example assumes the export was saved as `events.csv`. Existing output directories are protected. Run **Verify prepared MAPDL files** to repeat the input and file checks later.

```bash
python3 -B valves/fea29.py "$HOME/Downloads/events.csv" "$HOME/PEAR-results/study29-run01"
python3 -B valves/fea29.py --verify "$HOME/PEAR-results/study29-run01"
```

The folder holds the unmodified CSV, a manifest with its SHA-256 digest and one numbered [MAPDL parameter file](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ans_apdl/Hlp_P_APDL3_3.html) per event. Verification recomputes the signed balances, kinematic identities and torque transformations, then compares each file with the expected bytes. Retain the original export separately for provenance. No meshing, load application, solution or machine command is included.

## Map one case to a free body

Use N, mm, s, tonne and MPa. Positive axial travel is towards the cap, measured from the commanded BDC for that duty. A case describes the **whole translating group**. Check the actual contact surfaces and axes before using the suggested selection names in the manifest.

| Physical quantity | MAPDL parameter | Application |
| --- | --- | --- |
| Bore, rod, stroke, position | P29D, P29ROD, P29STR, P29Z | Match the CAD revision and offset the commanded BDC from the physical end. |
| Drive force | P29DRV | Distribute through the actual nut or yoke load path. Derive lateral loads separately. |
| Chamber pressures | P29PC, P29PR | Apply gauge pressures on the wetted cap and rod faces. The rear is dry in Mode I. |
| Hydraulic resultant | P29HYD | Alternative to both face pressures for the translating group. |
| Axial resistance | P29DRAG | Replace with resolved seal and guide tractions if modelling those contacts explicitly. |
| Mass, acceleration and equivalent inertia force | P29MASS, P29ACC, P29INER | Apply the equivalent force only for a static balance. Exclude it if inertia is already resolved. |

Check that P29DRV + P29HYD + P29DRAG + P29INER sums to zero within rounding. Shaft torques in the CSV are in N m and belong to the drive model. For a carriage alone, isolate the carriage mass and derive the relevant rod, drive and guide reactions at their actual offsets. For the cylinder and end plates retain the Study 22 pressure, gasket, pretension and contact workflow. No fastener torque can be inferred from the drive torque.

Before comparing designs, record each material model, geometry, contact, constraint, load provenance and mesh revision. Check reactions and moments against the same free body. Refine the mesh at the guide seats, rod connection and load introduction regions. Compare displacement and stress away from singularities across successive meshes, and keep measured deflection and pressure for a separate validation step.
