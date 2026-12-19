# Piston pump dashboard · Assembly and calculation sheet

**19 December 2026 · Study 02**  
[Design docket](../DOCKET.md) · [Calculation note](../derivation/pump.pdf) · [Research notebook](../review.ipynb) · [Interactive HTML](PEAR_GUI_Review.html) · [Jupyter viewer](PEAR_GUI_Review.ipynb)

Download the HTML and open it locally, or keep the HTML and viewer notebook side by side and run both notebook cells. Use the blue Spreadsheet cells to edit the operating point. The live assembly shares a clock with the cycle plot. Press Play or drag the time cursor. The original research notebook remains separate.

![Parallel delivery on the moving 3D cutaway](PEAR_GUI_Preview.png)

| Selector | View | Controls |
| --- | --- | --- |
| A | Longitudinal section | Read valve direction and chamber activity |
| B | Orbit 3D | Set barrel opacity, rotate and zoom |
| C | Cutaway | Select assembled, transparent or sectioned geometry |
| D | Dual | Compare the orthographic section with the orbiting model at the same instant |

The opening view is C. Drag to orbit, shift-drag to pan and scroll to zoom. Double-click to reset. WebGL 2 renders the assembly. The section remains available without WebGL. The geometry is schematic, rod thickness is visually limited for port clearance and the external rod is cropped. Use the numerical table for dimensions.

## Editable calculation sheet

The MAN live piston and lead-screw calculator informed the blue input and linked results layout, pressure conversion and lead comparisons. The viewer adds V2 routing, parallel holds, chamber delivery ratios and transfer accounting. No MAN example bore, working pressure or load is preset. Default lead is 12 mm per revolution with direct coupling.

Select any cycle row to move the time cursor. Use Lead sweep to apply a different lead and Position to RPM to compare opposing sweeps at the same position. Copy table transfers a snapshot. Save case and Load case store input settings in JSON without writing into the Python kernel. Keep the original measurements separate from any saved scenario.

The Inputs sheet uses prescribed face pressures on each moving sweep. It adds translating inertia and signed sliding resistance to the hydraulic load. The displayed ideal motor torque omits rotating inertia, losses, stiction and hold forces. The 401 time samples show geometric demand. The two delivery ratios apply to the volume accounting.

## Checks and open questions

The mesh and shaders ran on Mesa OpenGL ES 3.2. The 2D fallback and controls were exercised with a simulated document. A further 162 combinations checked the sheets, load signs, phase mapping and saved-case round trips. Playback in the target notebook browser and physical behaviour still need testing.

The screenshot is an illustrative case at 5 L/min and 70 beats/min with a 40% systolic fraction and a rod-to-cylinder diameter ratio of 0.20. It sets no dimensions or duty requirement. The viewer is a design prototype. This branch retains the existing research notebook and calculation modules.

## Workspace

| View | User action | What to inspect |
| --- | --- | --- |
| Cycle | Play, pause, step between phases or drag either time cursor | Which valve is conducting, the plunger position and the instantaneous flow at that same time |
| Compare | Select a timing split or supply a physical bore | Largest demand at any port, travel, and loss scale per unit coefficient |
| Assembly | Inspect the rod gland, piston seals and six-bolt endplates | Possible mounting conflicts for a future dimensioned assembly |
| Model review | Check the assumptions behind an output | Which quantities come from ideal motion and which require measurements |

Keep mean external flow, target heart rate, systolic fraction, plumbing and rod ratio visible. Both bores start unset. A physical valve passage may be entered in mm or inches. Cylinder ID sets travel for the selected ratio. A larger port reduces the reference loss scale. It cannot demonstrate that a check valve opens fully. A common flowmeter reading belongs at its own measurement plane. Velocity is derived if required.

## What is already established

- [Sections 1.8 and 2.1–2.5](../derivation/pump.pdf) define stroke, beat accounting, chamber areas and the external volume target. The preview defaults to unit delivery ratios. Change them independently in the sheet.
- [Section 2.14](../derivation/parallel-duty.tex) gives two deliveries over two beats. The after-delivery holds occur at TDC and BDC. The current notebook motion helper has no dwell. The preview applies the quintic separately on each moving interval. Transfer uses the rod as stage 1. The positive deficit is the magnitude of the negative signed balance in the docket. It is displayed separately from conditional gross delivery.
- [Section 2.32](../derivation/common-bore.tex) relates flow to common physical bore. The coefficient scale uses the density reference in [Section 2.11.7](../derivation/filling.tex). Retain a blank result until a passage is supplied. No supplier, loss coefficient or pressure allowance is assumed.
- [Sections 2.17–2.31](../derivation/pump.pdf), [Section 2.33](../derivation/port-pressure.tex) and [Section 2.34](../derivation/fill-floor.tex) motivate future pressure and drive views. Keep piston alone, inlet assist and outlet assist as separate cases. Use synchronised inlet, outlet and chamber pressures, motor limits, actual port characteristics and conditioned fluid data before reporting margins. A pressure threshold, valve movement and detectable flow are three separate events.

## Verification and decision boundary

The offline preview was checked over 243 combinations of three modes, three timing splits, three rod ratios, three flows and three rates. Each had 401 sample times including reversals. The reference used the branch's Python motion and routing helpers, with separate intervals for the parallel holds. Integrated demands, timing, signed direction, binary routes and the transfer shortfall were checked. The numerical agreement concerns the chosen ideal equations. The animation makes no claim about real valve lift, loop pressure or clinical outcomes.

The opening screen uses parallel mode to expose both pulses and both holds. The rod slider range is a display choice. Assess the design by finding the limiting port, seeing the refill deficit and distinguishing requested and measured waveforms.

## Next research integration

Use one Python calculation path to produce a time-indexed cycle, events and case metadata. Pass the arrays to the notebook view when inputs change. Use a single playback clock to update the piston, valve state and chart without requesting a new solve for every frame. Preserve all event times and test the interpolation around closure and dwell boundaries. Keep input values, units, source, model revision and solver settings with each saved case.

Evaluate [Jupyter Widgets](https://ipywidgets.readthedocs.io/en/stable/examples/Widget%20List.html) for numerical input, [anywidget](https://anywidget.dev/en/getting-started/) for the linked viewer and [WebGL 2](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API) for an optional interactive 3D section. These are candidate interfaces. Measure solve time, transfer cost, frame time and interaction latency on the target machine before deciding on C++ or a native OpenGL window. Profile each cost independently. The engineering review still needs bench measurements and separate validation cases.
