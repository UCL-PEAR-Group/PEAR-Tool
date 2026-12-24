# CalculiX and PrePoMax · first verification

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

Record the solver version from the log. Review completion and warnings before interpreting the last step. Keep the original input, log and all outputs together. Use PrePoMax to inspect the generated `patch.frd` in mm, N and MPa. Compare signed component values to `patch.dat`. Exaggerating the shape for display must leave the numerical displacement unchanged. Use the original CLI deck for the reference run. If a GUI re-exports the deck, compare its sets, constraints, loads and print requests before solving again.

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
- [PrePoMax](https://prepomax.fs.um.si/) and [supported analyses and elements](https://prepomax.fs.um.si/features/).
- [Ubuntu 24.04 LTS package record](https://packages.ubuntu.com/noble/calculix-ccx) for the 2.21-1 distribution build.
