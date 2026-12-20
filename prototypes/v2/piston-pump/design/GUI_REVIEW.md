# V2 piston pump · visual prototype handler

**Study 04 · 20 December 2026** · [Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2) · [Viewer](PEAR_GUI_Review.html) · [Jupyter](PEAR_GUI_Review.ipynb) · [Specifications](valves/specifications.json) · [Design docket](../DOCKET.md) · [Earlier matrix](../VALVE_MATRIX.md)

Download the HTML using the raw-file download on GitHub. Open it locally and select **Valves**. Appending `#valves` to the local file URL opens that view directly. The notebook can open it too. WebGL is optional. Follow source links in the standalone viewer if your notebook restricts pop-ups. The section, cycle, assembly and spreadsheet remain available. No controller is connected.

**Save before closing.** Use **Valves → Download study** for the four configurations, pressure records, offers, tasks and current pump settings. **Open study** replaces the local draft on confirmation. **Spreadsheet → Save case** stores only the pump settings as before. Keep raw test data outside both files. Do not commit private supplier or operator data to this branch.

## From mechanism to installed assembly

1. **Mechanisms** compares the 12 mechanisms with no scores. Select a row to see its supporting designs and study groups. **Source sheets** preserves the 102 original observations and provides the records used for the new means. Read the reported conditions and numbered references. Sources were reviewed on 20 December 2026. Catalogue values are indicative until the purchased variant, current drawing and conditions are confirmed. The drawings in the viewer are original schematics. The rotary selector is a two-position counterexample. A closed command in the assembly drawing does not prove physical seating.
2. **Morphology** covers the fixed cap inlet, cap outlet, rear inlet and rear outlet. Choose any of A17–A20. Try a pattern on a blank row or assign each element, interface and location independently. The “named example” applies only to the primary reference shown under the port. Alternate products in the data tables have separate records. Select “own design” to investigate a different part. Give each change of plumbing, carrier, variant, orientation, tolerances or control a fresh build revision.
3. **Port duty** uses the operating point at left and the delivery ratios in Spreadsheet. Capacity means the complete pulse bound in §2.56 for review. Observations are associated with one build and duty. Return to the same settings to see the earlier record. The cursor is exempt. Download each revision before changing the reference, fluid or trial. Blank evidence never establishes a margin.
4. **Eligibility** mirrors the 16 gates and 10 decision criteria in the team's PEAR_Valve_Eligibility.xlsx. See [review.json](valves/review.json) for the workbook fingerprint. For a complete build without a known contradiction, export a ten-cell CSV from Morphology and paste as values into Assembly C:L, rows 24–27 respectively. Keep the JSON for locations, forms, controls and evidence. Confirm the common passage by drawing and establish the case pack revision before entering Evidence. Eligibility is adjudicated in the workbook. A successful row export is only a transfer of inputs. Never infer a pass from the catalogue or a score from a missing reading.
5. **Project** provides an editable local work plan with separate zone, status, owner, date and evidence fields. Use the CSV for review. No remote task service is updated. Owners and review dates await assignment. The four phases adapt the [Design Council Double Diamond](https://www.designcouncil.org.uk/resources/the-double-diamond/) (CC BY 4.0). Return to requirements when a build reveals a missing limit.

6. **Procurement** separates the manufacturer variant from each supplier and seller SKU. Use **Exact products** to start a new offer for an existing design. Under **Supplier matrix** select **Edit** to record the terms or add a separate offer for the same product. Confirm the seller, unit of sale, lead time, dated quotation, delivery and UCL approval evidence. Listings alone establish none of these. The 17 commercial designs available for enquiry exclude three research records and the unsuitable two-position routing. No order is sent.

## Two decisions and their evidence

One mechanism can have multiple physical designs. Each design can have multiple quotations. The common key is the design ID. Keep supplier and quote details out of the engineering sample.

- **Mechanism data** come from [catalogue.json](valves/catalogue.json). The 26 selected observations cover 21 designs or study groups. [means.js](valves/means.js) forms 17 groups by mechanism, measure with units, declared conditions and evidence type. To extend the data, resolve aliases for identical designs before assigning an ID. Review matching conditions, units, source locations and configuration differences with the raw data. Repeated reports of one design count once. Conflicting values withhold the entire group until reviewed.
- **Statistics** use the sum of distinct design values divided by the number of designs, with the observed minimum and maximum. Nine groups have two designs each. The remaining eight have one observation each and no mean. M09 uses the two reported group means for each test, with equal weight per group. These are small descriptive samples. Ranges cannot substitute for manufacturing tolerances or uncertainty. Compare spring disc and hinged flap catalogue Kv only at their stated nominal size and water reference. Packages differ. Keep each umbrella size and retention method separate.
- **Design decisions** use the S01–S16 evidence for the intended configuration. Require at least two distinct eligible mechanisms for the same function before a mechanism scoring discussion. Two sellers of one product do not create competing mechanisms. For the bore and plate layout, carry forward a verified physical passage, full seat envelope and tolerance limits on a real implementation. Keep the measured pulse loss and reverse volume tied to its installation.
- **Procurement** starts with three [supplier listings](valves/leads.json) checked on 20 December 2026. Confirm both ½ in matches and resolve the ball versus guided-cone wording before relying on the third listing. Prices, stock, pack sizes and purchasing approval are unconfirmed. Divide units needed by units per pack and round up. Multiply packs by pack price and add delivery once per independent quotation, using the same VAT basis. Enter zero only for confirmed free delivery. Reconcile shared delivery when combining lines. Record fittings and fabrication separately.
- **Saving** uses Study 04 files with format `PEAR-valves-2`. Study 03 imports preserve previous pump settings, configurations, evidence and tasks, and start with the three unverified supplier leads. Save as a new study. Use **Export means** for the design data and **Export offers** for procurement. The separate PEAR_Valve_Matrices.xlsx workbook is a companion snapshot with editable offer lines. When transferring quotes use its input columns only. The workbook and viewer do not synchronise automatically.

## Morphological study

The four examples are hypotheses for comparison. All leave dimensions and the source of transfer make-up open. They supply no team choice. For specific restrictions consult the linked M-records in the viewer.

| Pattern | Inlet / outlet on each face | Question and decisive evidence |
|---|---|---|
| Flexible inserts | M07 / M08 | Does the duckbill supply the complete refill pulse after soak? Compare inlet pressure, lip recovery and reverse volume at matched installation and temperature. |
| Interchanged inserts | M08 / M07 | Keep the external case fixed. Measure the change in inlet margin and closure at both faces. Record the new mounting geometry and seal tolerance. |
| Commanded outlets | M07 / M10 | Keep inlet duty fixed. Evaluate whether independent outlet timing warrants its power, wiring, adaptors, delay and fault exposure. Check the common passage before testing. |
| Direct mounting conflict | M02 / M03 | The named GF 562 requires straight sections and Genebre 2415 excludes pump adjacency. Reject this installation. A separate line needs renewed inertance, bleed, load and service checks. |

The analysis follows [Ritchey, 2015](https://www.swemorph.com/amg/pdf/amg-4-2-2015.pdf), especially the pairwise exclusions. The implemented checks cover selected incompatibilities only. Additional examples are the Genebre 2430 and 2401 installation restrictions, passive-only control of a powered shut-off, the terminal positions of M12 and a direct hose at positive rod diameter. A change from a named example to an unspecified mechanism never confers eligibility.

## Calculation scope and merge routine

The branch `prototype/2-v2-pump-handler` is retained for repeated integrations from `research/2-v2-piston-pump`. Keep both after merges. Commit reviewed calculation changes with their checks first. Update the viewer in a following commit. No changes to the formal derivation, hardware dimensions, approved catalogue, weights or team decisions are implied here. The equations reference the separate review extract PEAR_Valve_Duty_and_Bore.pdf, pp. 255–262. The checked-in research note still ends at §2.55 on this base.

- F2.682–686 use the fixed stroke and the no-cruise quintic. Peak equals 15/8 times the move mean. The two deliveries in parallel share one sweep length over two beats. The calculated windows refer to commanded motion.
- F2.688 requires pressure and opening over the entire pulse. Use synchronous losses at the common speed peak for F2.692. Forces here are additional resistance magnitudes. The actual maximum may occur elsewhere. Do not add those losses again to measured chamber loads.
- F2.699–700 require the missing rod volume every return. Moving the replenishment junction changes branch duties. Recirculation can change measured delivery. The transfer rows remain geometric until the team documents this junction.
- The 16 gates and C1–C10 measures are held apart. Catalogue water, air and test-loop evidence does not establish BMF durability, safety, physiological fidelity or clinical validity. No dynamic simulation, hardware test or weighting exercise is part of this revision.

Edit the small sources in [valves/](valves/). Regenerate the marked viewer regions after each merge. The build uses Python's standard library. The arithmetic tests use Node. From this directory run

```sh
node valves/duty.test.cjs
node valves/means.test.cjs
python3 valves/build.py
python3 valves/build.py --check --smoke
```

Open the temporary smoke-test HTML printed by the last command. It uses artificial records, intercepts downloads and reports pass or failure. It checks separation of offers from means, pack costs, legacy imports, profile navigation, images, case changes, assembly exclusions, the workbook row, signed margins, task data and JSON round trips. Keep it outside Git. For a release also review the live HTML visually and check the notebook on the target machine. If the catalogue or data contract changes, increment the study revision and plan how to migrate prior evidence.

---

## Study 02 · original viewer and calculation sheet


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
