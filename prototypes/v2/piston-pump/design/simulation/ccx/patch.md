# CalculiX and FreeCAD FEM · first verification

[patch.inp](patch.inp) is a synthetic constant-strain test for the input deck, axis conventions, force signs and result import. It uses **N, mm and MPa** throughout. One MPa equals one N/mm². A compatible dynamic extension would use seconds and tonnes. This deck is static. All dimensions, stiffnesses and forces are test values.

## Run from a directory containing patch.inp

Use a new results folder on each run. With the CalculiX executable available as `ccx`, run the following in Bash.

```bash
set -e
work=$(mktemp -d)
cp patch.inp "$work/"
printf 'Results in %s\n' "$work"
cd "$work"
ccx -i patch > patch.log 2>&1
test -s patch.dat && test -s patch.frd
cat patch.log
cat patch.dat
```

Record the solver version from the log. Review completion and warnings before interpreting the last step. Keep the original input, log and all outputs together. Use the original CLI deck for the reference run. This fixture includes its mesh and requires only `ccx`.

## Linux field review

1. Check signed displacements, base reactions and integration-point stresses in `patch.dat` against the targets below.
2. Open `patch.frd` in FreeCAD FEM, the first Linux candidate. Retain the ASCII output requests `*NODE FILE` and `*EL FILE` for the [text reader](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/Fem/feminout/importCcxFrdResults.py). Check node 7 displacement and the uniform axial stress field in mm and MPa. Exaggerating the shape for display must leave the numerical displacement unchanged. Use CalculiX GraphiX (CGX) as a fallback.
3. [FreeCAD registers .inp for mesh import and .frd for results](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/Fem/Init.py). If a GUI exports a new deck, compare the element type, sets, material, constraints, loads and print requests before solving in a separate folder.

## Expected values

One fully integrated C3D8 element spans 10 mm along each axis. The isotropic modulus is 1,000 MPa and Poisson ratio is 0.30. Symmetry restricts only the normal displacement of each coordinate plane at zero, allowing lateral contraction. Four equal loads of +25 N on the upper face reproduce a uniform axial traction of +1 MPa. For this uniaxial state, the exact displacement vector at coordinates in mm is

$$
(u_x,u_y,u_z)=(-0.0003x,-0.0003y,0.001z)\ \mathrm{mm}.
$$

| Quantity | Expected result |
| --- | --- |
| Displacement of node 7 | (−0.003, −0.003, +0.010) mm |
| Base nodes 1–4 | Each has −25 N axial reaction, together −100 N |
| Integration-point stress | All eight points have +1 MPa in S33 and zero in the other components |
| Elastic energy from half the sum of load times displacement | 0.5 N mm |

For the initial text-output check, use absolute tolerances of $10^{-7}$ mm, $10^{-4}$ N and $10^{-5}$ MPa. Sum RF3 only over BASE. CalculiX includes applied forces in RF and summing the entire model can conceal a sign error. For stress compare the integration-point output in `patch.dat` before inspecting the nodal contours.

The analytical values were checked independently by assembling the trilinear brick stiffness with 2 × 2 × 2 Gauss integration. This checks the mechanics. It does not demonstrate external solver execution, establish mesh adequacy for a cylinder or qualify a real material. Follow it with the open-cylinder benchmark and only then an assembly with the intended supports, contacts and load paths.

## References

- [CalculiX CrunchiX 2.21 manual](https://www.dhondt.de/ccx_2.21.pdf), §3 units, §5.1 beam deck, figures 57–58 brick numbering and integration, §7 CLI, §7.15 concentrated loads and §§7.97–7.98 nodal output.
- [FreeCAD FEM installation and solver configuration](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/FEM_Install.md).
- [CalculiX solver and GraphiX pre/post-processor](https://www.calculix.de/).
