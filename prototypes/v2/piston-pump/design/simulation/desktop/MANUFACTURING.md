# Planning a blank and machining route

Use **Manufacture** (Ctrl+7) to screen one solid at a time against stock and machine limits. A plan can contain multiple solids. The result describes what the software has checked. A machinist still needs the dimensioned drawing, material specification, machine and fixture details to release a job.

## Open a model

From the repository root on Linux, install the optional packages and run the extended checks once. Use the Windows launcher `py -3.12` in the x64 developer prompt in place of `python3` on Windows.

```bash
python3 pear.py setup --cad
python3 pear.py run
```

- **Import STEP** opens a local .step or .stp file. Drag one file into Manufacture or open it directly with `python3 pear.py run "/path/to/part.step"`. No upload to a server is involved. Supplier data links open in your browser only when selected.
- **Use pump** snapshots the current valid nominal geometry, including draft edits, at commanded bottom dead centre. The five component names and drawing grades come from PEAR. The actuator is excluded. The snapshot stays independent of subsequent edits. A material change here leaves the drawing and workbook unchanged.
- Select the solid above the 3D view. Inspect the X, Y and Z spans in mm and confirm units against the drawing. Orbit with middle drag, pan with Ctrl + middle drag, zoom with the wheel and pick a pivot with middle click. **Along X/Y/Z** changes the camera only. The setup axis changes the stock calculation.
- The reader uses declared STEP units and converts geometry to mm. It expects valid closed solids. Repeated occurrences remain separate, with their original placements. Loose surfaces, missing length units and incomplete transfers can prevent import. Export a simpler solid from CAD if needed. Limits are 100 MiB, 128 solids, 500,000 preview triangles per solid, two million overall and three minutes for the job. A failed import keeps the previous plan open.

## Set up each solid

1. Choose **Mill** for rectangular stock, **Turn** for simple lathe work or **Turn + mill** for round stock with a second setup. The initial route is a suggestion based on full cylindrical surfaces. Select the principal setup axis X, Y or Z. For a tilted spindle datum, align the model to a principal axis in CAD before export.
2. In **Blank**, enter machining allowances and any extra holding length in mm. Defaults of 1 mm per side or radius, 1 mm per end and zero extra grip are editable examples. Replace them with workshop values. Include kerf or extra facing stock explicitly where applicable.
3. Leave each available stock dimension empty to use its calculated value, or enter actual stock and check the amber outline. Use a conservative available size after supplier tolerances. **Hide blank** removes the outline only.
4. In **Machine limits** (or **Limits** at a UCL workshop), use the working envelope remaining after clamps, chuck, toolholder and access clearances. The combined route checks the full initial blank on both machines, using the shorter usable length. Supply available one-sided reach and the largest drill where relevant. These values belong to this solid. Recheck them after changing route or axis.
5. Choose a grade or enter a custom one. No grade is inferred from external geometry. The five density presets link to supplier data in [shop.py](shop.py). Only an exact preset name supplies a density. Check the actual product, condition and stock form. Overriding density replaces the source label. Changing grade clears the previous price. Cost needs both density in kg/m³ and a quote in £/kg.
6. Review **Checks**, **Tools** and **Bores**. Read each tool suggestion with the feature dimensions and proposed sequence. Finished diameters are drawing targets. Choose pilot, boring, reaming and threading operations according to the drawing and available equipment.

| Result | Meaning |
| --- | --- |
| Outside selected limits | A recognised feature, blank size or entered capacity conflicts with this setup. Read the reason and reconsider the route, stock or machine. |
| Review required | An input or geometry check remains unresolved. Examples include missing machine limits, an uncertain bore end or a second fixture. |
| Fits stated limits | The implemented checks found no conflict with the supplied inputs. Tool access, tolerances, workholding and the actual process still require review. |

## Compare UCL workshops

**Compare sites** runs the selected part, blank, material, process and orientation through both sets of workshop checks. The job dimensions above the two cards come from the selected stock and recognised bore walls. They show what to discuss with the workshop. The cards show recorded capacities and reasons for a block or review. Select either workshop to open its settings, or close the comparison without changing the plan. **Custom** keeps the original independent estimates.

| Option | Public evidence reviewed on 26 December 2026 | What PEAR leaves open |
| --- | --- | --- |
| MechSpace, 44 Wicklow Street | [UCL](https://www.ucl.ac.uk/engineering/mechanical-engineering/about/facilities/mechspace) describes CNC milling and turning for student projects. [Technical support](https://www.ucl.ac.uk/engineering/mechanical-engineering/people/professional-services) identifies the site. | Ask the technicians to confirm the machine, operator arrangements, stock, fixtures and availability. |
| Roberts G13 | [UCL High Precision Design and Fabrication Facility](https://www.ucl.ac.uk/engineering/biochemical-engineering/about/design-and-fabrication-facility) lists CNC and manual lathes and mills. Its listed users are Biochemical Engineering, Chemical Engineering and Physics and Astronomy. | Check whether MECH0073 is eligible. If accepted, discuss the drawing and follow the facility’s requisition process, including grant details and supervisor signature. |

**Roberts** here means G13. The Mechanical Engineering Bloomsbury workshop is listed separately in the Malet Place Engineering Building. No capacity or equipment is transferred between facilities. The software makes no booking and sends no project data to UCL.

### What to record

1. In **Workshop**, identify the machine or the lathe and mill pair. Record the source and date of the limits, such as a dated workshop setup sheet. Avoid private identifiers. **Limits** records working dimensions in mm after tool and fixture clearances. The two-machine route checks the full round stock in each fixture.
2. Record individual responses for project access, tooling and fixtures, and stock and grade. **Pending** keeps the job under review. **No** blocks the current setup. Even with three **Yes** responses, the machine name, source of limits and geometric checks still apply. User entries cannot establish formal workshop authorisation.
3. A different workshop, route or axis has independent UCL records for each part. Returning to that combination restores its inputs. Changes to the common blank, allowances or material reset job checks across that part’s UCL setups. Editing a machine, its evidence or a limit resets checks for that setup. Changing density or price alone preserves them.
4. **Save setup** stores a named local version of the entered limits under `manufacturing/machine-setups` in the results directory. It needs the applicable envelope dimensions, machine name and a plain-text reference. Reuse it through **Load** on another part or plan with the same site, route and axis. Confirm the clearances again. Loading a preset resets all three job responses. **Save plan** separately preserves the actual job and its alternatives.
5. Before asking a technician, bring the identified stock form and condition, drawing revision and critical fits, STEP file, planned quantity, required completion date and any measurement requirements. The report lists proposed operations and tools for discussion.

### Machine references and decisions

[Denford’s UCL case study](https://denford.co.uk/case-studies/ucl-case-study) identifies the Turn 270, Turn 370 and VMC 1300 families at MechSpace. Its linked Pro model references describe [Turn 270](https://denford.co.uk/products/turn-270-pro-lathe), [Turn 370](https://denford.co.uk/products/turn-370-pro-lathe) and [VMC 1300](https://denford.lon1.digitaloceanspaces.com/files/VMC-1300-Pro.pdf) configurations. PEAR shows the applicable references alongside the job. Lathe swing and distance between centres do not give available gripping capacity. Mill travel depends on configuration and does not establish an accessible stock envelope. The installed variants and actual working limits remain unconfirmed. No nominal value auto-fills a limit or drives a pass or fail.

The catalogue in [workshops.py](workshops.py) is a dated offline reference. Revisit it when UCL changes the facilities or confirms new machines. Record job-specific evidence in the plan and recheck it when a machine, material, cutter or holding method changes. Only milling, simple turning and the two-setup route are assessed. Other listed processes are informational.

## Calculation record

The [reader](step_geometry.py) measures the original STEP boundary representation before generating display triangles. The [planner](manufacturing.py) uses the following conventions.

| Quantity | Calculation |
| --- | --- |
| Length in mm | Part span along the axis + twice the end allowance + one extra grip length on the negative end |
| Mill block in mm | Each transverse span + twice its side allowance |
| Round blank diameter in mm | Twice the radial bound about the selected spindle line + twice the radial allowance |
| Blank volume in mm³ | Block width × height × length, or π × diameter² × length / 4 |
| Blank or part mass in kg | Corresponding volume in mm³ × 0.000000001 × density in kg/m³ |
| Retained material in % | 100 × solid volume / blank volume, withheld for undersized or unresolved stock |
| Gross material cost in £ | Blank mass in kg × supplied price in £/kg |

The spindle line uses a recognised outer cylinder where available. Unresolved geometry can require a conservative box envelope. A smaller round blank may then fit, subject to a separate radial check. Stock estimates assume a single solid block or bar per occurrence. No nesting, tube-stock optimisation, catalogue rounding, scrap credit, machining time or tooling cost is included.

The reader identifies complete cylindrical bore walls, external lands and possible grooves between shoulders. Bore land length excludes approach, tip and breakout. An off-axis bore conflicts with simple turning. A combination route still needs a fixture check. The geometry checks do not resolve all pockets, threads, enclosed voids, undercuts or tool collisions. No feeds, speeds, G-code, material compatibility or tolerance capability are certified. Nominal STEP geometry does not replace the drawing. No STEP motion, loads or solver results are inferred.

## Worked check and records

For the supplied pump rear plate, the nominal diameter is 90 mm and thickness is 8 mm. A 1 mm radial allowance and 1 mm at each end give a round blank of Ø92 × 10 mm. Adding 8 mm of grip gives Ø92 × 18 mm. Entering Ø100 × 20 mm uses that larger stock for mass and cost. Two off-centre Ø12 mm ports preclude simple turning as modelled. The central Ø8.5 mm opening is a separate feature. These dimensions describe the example geometry only.

**Save plan** writes a fresh folder beneath `~/PEAR-results/desktop/manufacturing/` by default. Keep its files together.

- `source.step` is the preserved STEP snapshot.
- `PEAR-plan.json` stores the selected site and alternative site inputs for each solid, measurements, caveats, density sources, checksums, software revision and package versions.
- `cut-list.csv` contains selected workshops, reported checks, usable limits, sources, unrounded per-solid quantities and status for spreadsheet review. It is an export only.
- `workshop.pdf` summarises the route, assumptions, tools, bores and review items for each solid.

Plans now use `PEAR-manufacture-2`. Version 1 opens under **Custom**, preserving its original limits without attributing them to UCL. Reopen **PEAR-plan.json** through **Import STEP**. PEAR checks the neighbouring snapshot, repeats the geometry measurements, compares the ordered part records and recalculates the assessments from the saved settings. An incompatible geometry change requires fresh review. The checks detect differences from a saved record and cannot authenticate its author. Keep original plans unchanged. Use **Plan folder** to locate the latest saved copy.

Run `python3 pear.py check --cad` after changes. [Geometry tests](test_step_geometry.py), [planner tests](test_manufacturing.py), [rendering tests](test_mesh.py), [persistence tests](test_shop.py), [workshop checks](test_workshops.py), [preset isolation](test_machine_presets.py), [exports](test_workshop_report.py) and the [Qt workflow](test_step_window.py) cover the calculation and file boundaries. Workshop trials and inspection of manufactured parts remain separate validation work.
