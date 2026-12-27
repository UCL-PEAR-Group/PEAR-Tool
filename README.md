# PEAR-Tool

Predicting Endovascular Aneurysm Repair (PEAR) · UCL MECH0073

## V2 pump software

[Clone and set up on Arch Linux, Ubuntu or Windows](SETUP.md) · [Desktop workflow](prototypes/v2/piston-pump/design/simulation/desktop/README.md) · [Equation map](prototypes/v2/piston-pump/design/simulation/desktop/PLAN.md)

This branch contains the Study 30 Qt Quick desktop simulator, C++20 motion kernels, Python plotting and optional parametric CAD. The [original browser handler](prototypes/v2/piston-pump/design/GUI_REVIEW.md) remains the full study editor. The desktop now edits cylinder, plunger, end plate and duty inputs. Use **Assembly** to select any of five moving or fixed components, edit its nominal dimensions, record a material and check dimensional tolerances. **Drive** shows a reversing TR12×12 leadscrew or an eccentric disc and slotted yoke coupled to the pump. Middle-drag to orbit and middle-click a surface to set a pivot. Inspect the signed shaft speed alongside each recorded piston position. **Sheet** provides the input grid, component records and an optional two-way link to a local XLSX workbook. Run setup again after updating an older checkout to install the workbook dependencies and build the preview renderer.

**[Manufacture](prototypes/v2/piston-pump/design/simulation/desktop/MANUFACTURING.md)** imports local STEP solids or the current pump. Compare milling, turning and turning with secondary milling. Preview stock and compare MechSpace with Roberts G13 using separately recorded workshop limits. Inspect bore walls, grooves, recesses and internal radii. Enter thread and bearing requirements, check proposed tools and compare tube stock with bar. Use [Access](prototypes/v2/piston-pump/design/simulation/desktop/CAM_REVIEW.md) to group approach directions and test a straight tool assembly against the finished part and an optional fixture box. Save a PDF, cut list, feature and access schedules and reusable plan. Use `python3 pear.py setup --cad` on Linux or `py -3.12 pear.py setup --cad` on Windows to enable it.

After installing the [prerequisites](SETUP.md), run these commands in the checkout root.

| | Linux | Windows x64 developer prompt |
| --- | --- | --- |
| Set up and test | `python3 pear.py setup` | `py -3.12 pear.py setup` |
| Launch | `python3 pear.py run` | `py -3.12 pear.py run` |
| Diagnose | `python3 pear.py doctor` | `py -3.12 pear.py doctor` |

The example is a prescribed motion case with ideal displacement. Hydraulic, structural and measured results require separate evidence.
