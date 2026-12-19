# Piston pump dashboard · Design review 01

**19 December 2026 · Proposed for discussion**  
[Design docket](../DOCKET.md) · [Calculation note](../derivation/pump.pdf) · [Existing notebook](../review.ipynb)

The first decision is what an engineer should see when changing a duty point. The proposed default is a longitudinal section with a common time cursor for plunger position, port flow and ideal valve states. A separate, fixed assembly view provides spatial context. The alternative is to place an orbitable 3D cutaway in the same space with a switch to the longitudinal section. Test whether the two valves at each end and the rod remain readable during playback before replacing the section.

![Parallel delivery during advance with cap delivery and rod refill](PEAR_GUI_Preview.png)

The screenshot is an illustrative case at 5 L/min and 70 beats/min with a 40% systolic fraction and a rod-to-cylinder diameter ratio of 0.20. It sets no dimensions or duty requirement. The standalone review pack contains a visual prototype. This branch retains the existing research notebook and calculation modules.

## Proposed workspace

| View | User action | What to inspect |
| --- | --- | --- |
| Cycle | Play, pause, step between phases or drag either time cursor | Which valve is conducting, the plunger position and the instantaneous flow at that same time |
| Compare | Select a timing split or supply a physical bore | Largest demand at any port, travel, and loss scale per unit coefficient |
| Assembly | Inspect the rod gland, piston seals and six-bolt endplates | Possible mounting conflicts for a future dimensioned assembly |
| Model review | Check the assumptions behind an output | Which quantities come from ideal motion and which require measurements |

Keep mean external flow, target heart rate, systolic fraction, plumbing and rod ratio visible. Both bores start unset. A physical valve passage may be entered in mm or inches. Cylinder ID sets travel for the selected ratio. A larger port reduces the reference loss scale. It cannot demonstrate that a check valve opens fully. A common flowmeter reading belongs at its own measurement plane. Velocity is derived if required.

## What is already established

- [Sections 1.8 and 2.1–2.5](../derivation/pump.pdf) define stroke, beat accounting, chamber areas and the external volume target. The preview uses ideal unit efficiency. Preserve separate chamber efficiencies in the research model.
- [Section 2.14](../derivation/parallel-duty.tex) gives two deliveries over two beats. The after-delivery holds occur at TDC and BDC. The current notebook motion helper has no dwell. The preview applies the quintic separately on each moving interval. Transfer uses the rod as stage 1. The positive deficit is the magnitude of the negative signed balance in the docket. It is displayed separately from conditional gross delivery.
- [Section 2.32](../derivation/common-bore.tex) relates flow to common physical bore. The coefficient scale uses the density reference in [Section 2.11.7](../derivation/filling.tex). Retain a blank result until a passage is supplied. No supplier, loss coefficient or pressure allowance is assumed.
- [Sections 2.17–2.31](../derivation/pump.pdf), [Section 2.33](../derivation/port-pressure.tex) and [Section 2.34](../derivation/fill-floor.tex) motivate future pressure and drive views. Keep piston alone, inlet assist and outlet assist as separate cases. Use synchronised inlet, outlet and chamber pressures, motor limits, actual port characteristics and conditioned fluid data before reporting margins. A pressure threshold, valve movement and detectable flow are three separate events.

## Verification and decision boundary

The offline preview was checked over 243 combinations of three modes, three timing splits, three rod ratios, three flows and three rates. Each had 401 sample times including reversals. The reference used the branch's Python motion and routing helpers, with separate intervals for the parallel holds. Integrated demands, timing, signed direction, binary routes and the transfer shortfall were checked. The numerical agreement concerns the chosen ideal equations. The animation makes no claim about real valve lift, loop pressure or clinical outcomes.

The opening screen uses parallel mode to expose both pulses and both holds. The rod slider range is a display choice. Assess the design by finding the limiting port, seeing the refill deficit and distinguishing a requested waveform from a measured trace. Record the preferred opening view before implementation.

## Proposed implementation after review

Use one Python calculation path to produce a time-indexed cycle, events and case metadata. Pass the arrays to the notebook view when inputs change. Use a single playback clock to update the piston, valve state and chart without requesting a new solve for every frame. Preserve all event times and test the interpolation around closure and dwell boundaries. Keep input values, units, source, model revision and solver settings with each saved case.

Evaluate [Jupyter Widgets](https://ipywidgets.readthedocs.io/en/stable/examples/Widget%20List.html) for numerical input, [anywidget](https://anywidget.dev/en/getting-started/) for the linked viewer and [WebGL 2](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API) for an optional interactive 3D section. These are candidate interfaces. Measure solve time, transfer cost, frame time and interaction latency on the target machine before deciding on C++ or a native OpenGL window. Profile each cost independently. The engineering review still needs bench measurements and separate validation cases.
