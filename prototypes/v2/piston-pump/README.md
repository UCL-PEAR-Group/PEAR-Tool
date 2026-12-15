# PEAR · V2 piston pump

[Design docket](DOCKET.md) · [Calculation note](derivation/pump.pdf) · [LaTeX](derivation/pump.tex) · [Review notebook](review.ipynb) · [Issue 2](https://github.com/UCL-PEAR-Group/PEAR-Tool/issues/2)

Start by choosing what the return stroke does. The notebook compares cap-only delivery, minimum delivery on separate paths and joined outlets for the same physical piston. It is an exploratory sizing tool. No V2 hardware or clinical performance is established.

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

## Model boundaries

| Item | Status |
| --- | --- |
| [sizing.py](sizing.py) | Full and annular areas, three routing cases, per-line event count, mean flows, working stroke and minimum internal length for one case. |
| [examples.py](examples.py) | Generates the comparison table from the same calculation functions used by the notebook. |
| [tests](tests/test_sizing.py) | Historical arithmetic, area identity, consistency, limiting cases and invalid input checks. |
| Motion and drive | Symbolic equations in the note. Hardware curves, time integration, pressure boundaries and braking remain open. |
| Catalogue, valve matrix and CAD | Decision logic proposed in the docket. No supplier selection, production dimensions or CAD export. |

[The earlier V1 work](https://github.com/UCL-PEAR-Group/PEAR-Tool/tree/ab757b74e49a5d3ce7e29f49e0c211225abf509b/prototypes/v1/design-1-piston-pump) remains a reference. The internal project handover and original notebook are identified in the note by title and section.

## Software references

[JupyterLab](https://jupyterlab.readthedocs.io/en/stable/getting_started/installation.html) hosts the notebook. [ipywidgets](https://ipywidgets.readthedocs.io/en/latest/examples/Using%20Interact.html) connects sliders and the routing selector to a single redraw function. [Matplotlib](https://matplotlib.org/stable/api/_as_gen/matplotlib.animation.FuncAnimation.html) handles the section and curve, with animation available if a time law is selected. NumPy supplies the bore sweep. SciPy is reserved for subsequent solver work. The interface has no independent sizing equations.
