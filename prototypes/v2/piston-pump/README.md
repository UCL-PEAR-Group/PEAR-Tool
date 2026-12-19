# PEAR · V2 piston pump

[Design docket](DOCKET.md) · [Valve mechanism matrix](VALVE_MATRIX.md) · [Inlet pressure brief](derivation/impeller-brief.pdf) · [Calculation note](derivation/pump.pdf) · [LaTeX](derivation/pump.tex) · [Review notebook](review.ipynb) · [Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2)

Run the cycle explorer to compare single action, direct O₁ to I₂ transfer in both orientations, and parallel delivery. The rod-first configuration is displayed initially. The model calculates required geometric flows. It flags a direct-hose imbalance without assuming a bypass, a pressure response or a feasible filled stroke. The notebook uses symbolic dimensions and a dimensionless cycle viewer. The earlier worked cases remain in the branch history.

## Run from this directory

Use Python 3.12. The prototype has its own environment and imports no V1 code.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m jupyter lab review.ipynb
```

In Windows PowerShell, use `py -3.12 -m venv .venv` then `.\.venv\Scripts\Activate.ps1` for the first two steps. The tested Linux package snapshot is [requirements-linux-py312.txt](requirements-linux-py312.txt). Install that file instead of the direct dependency list for the recorded versions on Linux. Run all cells with the environment kernel. A GitHub notebook preview is static.

## Rebuild the live calculation note

```bash
python examples.py
python -m pytest -q
cd derivation
latexmk -pdf -halt-on-error pump.tex
```

A TeX distribution with pdfLaTeX, Latin Modern and standard LaTeX packages is needed. Two passes of `pdflatex -halt-on-error pump.tex` also work. Commit source, regenerated table and reviewed PDF together. The test checks the table against the Python results. Changes to prose and symbolic equations still require review.

The inlet pressure brief is the team handover page of Section 2.10. Extract it by title in the derivation directory after a rebuild. This step uses the optional `pypdf` package.

```python
from pypdf import PdfReader, PdfWriter

doc = PdfReader("pump.pdf")
title = "Piston pump inlet requirements"
page, = (p for p in doc.pages if title in p.extract_text())
brief = PdfWriter()
brief.add_page(page)
brief.add_metadata({"/Title": f"PEAR V2 | {title}"})
brief.write("impeller-brief.pdf")
```

### Try a physical valve bore

At the top of [common-bore.tex](derivation/common-bore.tex), put a positive physical diameter in the last pair of braces of either `\ValveBoreMM` or `\ValveBoreInch`. Use a number in millimetres or a decimal or fraction in inches, without a unit suffix. Leave both empty for the symbolic derivation. A nominal pipe size alone is insufficient.

Use volumetric flow rate for comparison with the meter at its installed location. Page 116 gives predicted single-chamber peak flows. Rebuilding with a bore adds both units, passage area and nine calculated peak velocities on p. 117. No velocity measurement or speed threshold is required for the pressure-loss check on p. 118.

To try a dimension in a separate PDF without editing the source, run the following from `derivation` in Bash. The fraction illustrates the input format only.

```bash
pdflatex -halt-on-error -jobname=bore-review '\def\ValveBoreInch{3/4}\input{pump.tex}'
```

## Model boundaries

| Item | Status |
| --- | --- |
| [cycle.py](cycle.py) | BDC/TDC calibration, reference motion, exposed areas, volumes, valve vectors, switched areas and transfer residual. See [cycle tests](tests/test_cycle.py). |
| [sizing.py](sizing.py) | Historical three-case sizing comparison, per-line event count, mean flows, working stroke and minimum internal length for one case. |
| [examples.py](examples.py) | Derives the transfer identities in SymPy and generates the normalised table for the working note. |
| [tests](tests/test_sizing.py) | Historical arithmetic, area identity, consistency, limiting cases and invalid input checks. |
| Motion and drive | The notebook retains the original quintic without dwell. The proposed profiles, Mode II holds and loaded braking checks in Section 2.15 are analytical work only. |
| [Valve mechanisms and bore](derivation/valve-bore.tex) | Section 2.9 derives the pressure, flow and bore constraints for review. The full flow range applies in each mode. The numerical bore and valve choice remain open. |
| [Impeller pressure and flow](derivation/impeller.tex) | Section 2.10 defines the return and supply pressure taps, filling constraint and required pressure rise for review. Numerical limits need paired return and feed data. |
| [Inlet opening and filling](derivation/filling.tex) | Section 2.11 links plunger return, pressure at the chamber and inside the inlet, and liquid volume per fill. The equivalent diameter bound is conditional on quasi-steady flow. No physical size has been selected. |
| [Cycle timing and suction](derivation/cycle-limits.tex) | Section 2.12 bounds the return time from the complete mechanical cycle and assigns the pressure on each side of the barrel, cap and seals. The material comparison is conditional on the installed assembly. |
| [Systolic and diastolic timing](derivation/phase-cases.tex) | Section 2.13 compares 40:60, 50:50 and 60:40, systole first. The [timing table](derivation/phase-cases.csv) contains the three cases at each integer rate from 40 to 180 beats/min. |
| [Mode II dwell and valve capacity](derivation/parallel-duty.tex) | Section 2.14 applies the agreed dwell at each reversal. It derives the two onset intervals, chamber shares and a conditional minimum cylinder bore for a given rod and installed valve capacity. These calculations are under review. |
| [Plunger motion and stop time](derivation/motion-stop.tex) | Section 2.15 compares the reference quintic with adjustable ramps, relates peak flow to braking demand and defines a bench check for the RS 263-5995 drive. The profile and braking limits remain open. |
| [Quintic justification and braking limits](derivation/braking.tex) | Section 2.16 derives the benchmark from six end conditions. It locates maximum deceleration, bounds travel and braking time in both directions and treats the adjustable ramp as a comparison. Loaded stopping remains unverified. |
| [Equivalent inertia and plunger mass](derivation/inertia.tex) | Section 2.17 uses the Ooznest TR12×12–2P direct drive. Figure 23 identifies the rotating and translating parts. The combined mass of the plunger and its moving seals remains a variable with a conditional upper bound from braking. |
| [Lead screw inertia](derivation/screw.tex) | Section 2.18 derives the thread and journal contributions. The [numerical checks](derivation/screw-check.md) use two historical fit studies. The V2 screw profile and final machining dimensions remain open. |
| [Flexible coupling inertia](derivation/coupling.tex) | Section 2.19 separates the body and four set screws of RS 132-159. The [Rev F geometry check](derivation/coupling-check.md) gives inertia per unit mass and the effect on braking. Check actual mass, geometry and relative motion at reversal. |
| [Moving mass at maximum delivery](derivation/mass.tex) | Section 2.20 treats the carriage and rod assembly as one moving mass. The [calculation checks](derivation/mass-check.md) connect 7 L/min to both sweeps, with a separate check of the full torque history. A numerical mass limit needs the selected geometry, duties and loaded drive data. |
| [Motor torque and speed](derivation/motor.tex) | Section 2.21 compares the M66CE reference ratings with the steady electrical model. The [motor checks](derivation/motor-check.md) cover the data discrepancy, signed limits and tracking through each sweep. For review. |
| [High-rate capability](derivation/extremes.tex) | Section 2.22 retains 7 L/min at 180 beats/min as a design stress check. The [calculation checks](derivation/extremes-check.md) separate the rotor comparison, long-travel case and loaded acceptance. |
| [Pressure and mechanical resistance](derivation/loads.tex) | Section 2.23 maps pressure, seal and guide forces to the drive. It distinguishes screw, support and motor losses from inertia and proposes how to investigate V1 drag. For review. |
| [Plunger pressure forces](derivation/pressure.tex) | Section 2.24 defines the pressure reference and assumptions, identifies the active inlet for each sweep, and tests when chamber pressure assists motion. Figure 29 shows the balance condition. For review. |
| [Mode I pressure and air vent](derivation/mode-i.tex) | Section 2.25 assumes atmospheric pressure in the vented rear throughout Mode I. It derives the cap pressure load and the return assistance condition. The restricted vent model is a sensitivity check. |
| [Mode I pressure before ejection](derivation/mode-i-opening.tex) | Section 2.26 relates the sealed cap pressure to the quintic advance and predicts the outlet pressure threshold in position and time. For review. Lift and sustained flow remain separate events. |
| [Pressure required at the inlet](derivation/inlet-requirement.tex) | Section 2.27 carries the filling pressure into the next advance. Specify a mean gauge pressure at the external inlet with the corresponding flow and check the filling margin. The supply designer chooses how to generate it. |
| [Mode I return and inlet threshold](derivation/mode-i-return.tex) | Section 2.28 links TDC, outlet seating, cap decompression and the first inlet pressure crossing. A conditional limit on cracking pressure accounts for the remaining filling time. For review. |
| [Piston pressure and booster location](derivation/pressure-source.tex) | Section 2.29 compares the piston as the only active pump, inlet assistance and a series booster. It gives the ideal pulse, outlet power and a torque-based pressure check. For review. |
| [Pressure over the commanded stroke](derivation/pressure-limit.tex) | Section 2.30 gives signed pressure limits for the prescribed motion and pressure slope. Compare bore constraints at each instant and review the simplified voltage calculation for all three splits. |
| [Cylinder ID, valve fit and supply options](derivation/valve-fit.tex) | Section 2.31 explains the voltage optimum and links both faceplates to valve bore and pressure loss. Compare piston-only, inlet-assisted and outlet-assisted cases. The 60 mm reference imposes no bore limit. |
| [Common physical valve bore](derivation/common-bore.tex) | Section 2.32 takes one optional diameter in the calculation note. The proposed test combines instantaneous pressure, paired valve loads and faceplate fit across compatible duties. The notebook and valve selection are unchanged. |
| [Pressure available to each valve](derivation/port-pressure.tex) | Section 2.33 derives the permissible drop at each port flow, including equal flows during acceleration and deceleration. It checks simultaneous drive loads and internal transfer separately. The method is for review. |
| [Minimum filling pressure](derivation/fill-floor.tex) | Section 2.34 proposes a dissolved-gas criterion and combines the liquid, assembly, drive and local inlet limits for vented Mode I. Figure 37 shows pressure recovery. The BMF condition and operating pressure remain open. |
| Catalogue and CAD | See the docket for procurement decisions. V2 production dimensions and CAD export remain open. |

For the timing table, use equations (F2.122) and (F2.125). Multiply durations in seconds by 1,000 for milliseconds. The Mode I inlet and outlet columns give dimensionless lower bounds on peak flow divided by mean delivery. Mode II has two beats per cycle. Decimal places preserve arithmetic for import. Pair each rate with a compatible load before using a row as a test case.

[The earlier V1 work](https://github.com/UCL-PEAR-Group/PEAR-Tool/tree/ab757b74e49a5d3ce7e29f49e0c211225abf509b/prototypes/v1/design-1-piston-pump) remains a reference. The internal project handover and original notebook are identified in the note by title and section.

## Software references

[JupyterLab](https://jupyterlab.readthedocs.io/en/stable/getting_started/installation.html) hosts the notebook. [ipywidgets](https://ipywidgets.readthedocs.io/en/latest/examples/Using%20Interact.html) connects sliders and the routing selector to a single redraw function. [Matplotlib](https://matplotlib.org/stable/api/_as_gen/matplotlib.animation.FuncAnimation.html) handles the section and curve, with animation available if a time law is selected. NumPy supplies the time sweep. SymPy checks the symbolic geometry and transfer bounds. SciPy is reserved for subsequent solver work. The geometry and transfer logic are shared by the three plumbing configurations.
