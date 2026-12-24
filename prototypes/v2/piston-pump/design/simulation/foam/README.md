# Foundation OpenFOAM 14 · straight pipe smoke test

**Prepared, awaiting local execution.** This case checks the CLI and pressure-driven flow in a stationary pipe against the steady Poiseuille solution. It contains no pump, moving mesh or valves.

From this dictionary directory on Ubuntu with the Foundation 14 package installed, run the following in Bash. The commands copy inputs to a clean directory and retain logs. Stop if the mesh checks fail.

```bash
(
set -e
source /opt/openfoam14/etc/bashrc
test "$WM_PROJECT_VERSION" = 14
caseDir=$(mktemp -d)
printf '%s\n' "$caseDir"
cp -R 0 constant system "$caseDir/"
cd "$caseDir"
blockMesh > log.blockMesh 2>&1 &&
checkMesh > log.checkMesh 2>&1 &&
grep -F 'Mesh OK' log.checkMesh &&
foamRun -solver incompressibleFluid > log.foamRun 2>&1 &&
find postProcessing -name '*.dat' -print -exec tail -3 {} \;
)
```

The steady SIMPLE iteration index is not physical time. Inspect the final residuals, flux history, continuity and axial profile. Reaching 3,000 iterations alone does not demonstrate convergence. Keep both outward-signed patch sums from the same iteration. The inlet must be negative. Compare the net imbalance with the outlet flux.

The 0.2 m tube has radius 0.005 m, density 1050 kg/m³ and dynamic viscosity 0.004 Pa s. The fixed static pressure drop is 10 Pa. The field p is pressure divided by density in m²/s². The normal flow is solved. For the fully developed reference, mean speed is 0.0390625 m/s, axial centreline speed is 0.078125 m/s and Reynolds number is 102.54.

$$
Q=\frac{\pi R^4\Delta p}{8\mu L}=3.06796158\times 10^{-6}\ \mathrm{m^3/s}.
$$

The 160 × 16 × 1 mesh spans a 2° wedge. The ideal outlet sector flux is $Q/180=1.70442310\times10^{-8}$ m³/s. Multiply the solved outlet sum by 180 for a full-circle estimate. The planar chord approximates a circular arc, giving a sector area 0.0203% below the ideal area. Refine radial and axial resolution separately and check wedge angle sensitivity. If the profile develops axially, inspect the pressure gradient and velocity profile inside the tube before interpreting the endpoint comparison. This single mesh establishes no accuracy claim.

## Sources

- [Foundation 14 solver setup and steady controls](https://doc.cfd.direct/openfoam/user-guide-v14/backwardstep)
- [Collapsed wedge block and axis, §5.4.11](https://doc.cfd.direct/openfoam/user-guide-v14/blockmesh)
- [Pressure-driven velocity boundary](https://cpp.openfoam.org/v14/classFoam_1_1pressureInletOutletVelocityFvPatchVectorField.html)
- [Surface field sums](https://cpp.openfoam.org/v14/surfaceFieldValue_8H_source.html)
- [Womersley 1955, subsequent oscillatory benchmark](https://doi.org/10.1113/jphysiol.1955.sp005276)
