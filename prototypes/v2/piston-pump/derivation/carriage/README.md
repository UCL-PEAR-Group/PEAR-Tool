# Section 2.55 · Machined carriage

These scripts reproduce the design comparison for the Rev B interfaces. All coordinates are in mm. They are separate from the pump model. The outputs compare body compliance under one idealised load path. The material, joints and service loads remain open.

## Repeat the comparison

Use an empty working copy of this directory with Python 3, CadQuery 2.7.0, NumPy 2.3.5, SciPy 1.17.0 and the Gmsh 4.13 shared library on Linux. The solver uses the 32-bit index interface of libcholmod.so.5 when available, otherwise SciPy's sparse direct solver. Run with assertions enabled. The finer meshes need several GB of memory. Use a fresh parts directory after changing any geometry or meshing input because the solver reuses existing meshes.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 carriage.py
python3 screen.py 3.0 straight s18 s20 s21 s22 p22 p26 p28 p30 p32 w24 w26 w27 w28
for h in 2.1 1.65 1.35
do
  python3 screen.py "$h" straight s22 p32 w28
done
```

The first command exports and reimports each STEP solid. The following commands write meshes and JSON records into `parts/`. Compare with [results.csv](results.csv), which contains the full sweep and three refinements of the leading design per family and the reference. Small mesh changes may occur between installations. Rank by the larger magnitude of the two load-weighted axial deflections. Use the exact solid volume for the volume constraint. Only the four finalists were refined.

## Profile keys

The screw centre on the motor face is the origin. Positive Y points along travel towards the pump. Positive Z points up. All bodies use 24 mm depth, 28 mm head width and the same pin, rod, guide and nut details. The original 30 mm deep assembly is outside this comparison.

| Key | Outline | Remaining web across X | Slot across Y |
| --- | --- | --- | --- |
| straight · A | Old outline at 24 mm depth | Solid | None |
| s · B is s22 | Tapered | Solid | None |
| p | Tapered | 14 mm | 12 mm |
| w · C is w28 | Tapered | 20 mm | 10 mm |

The number is the half-width before blending at Z = 21. The taper meets the head at Z = 55. Slot length is 28 mm overall. The pockets are milled from the sides. The tapered profiles also change the lower corners and blend radii. The study compares whole profiles, so no change in movement can be assigned solely to the pockets.

## Model limits

The script applies ±100 N in Y over the loaded half of the pin holes in both ears. It adjusts area weights to centre the resultant at X = 0 and Z = 65. The nut recess floor is restrained in Y. The four end bands of the guide seats are restrained in X and Z. Each band occupies 6 mm of depth. The nut restraint can carry pitch moment. This differs from the guide-only free-body example in Section 2.54. No applied screw torque, acceleration, preload, gaps, contact redistribution or shaft bending is included.

First-order tetrahedra use E = 70 GPa and Poisson ratio 0.33. The solver checks rigid motions, uniform strain energy, free residuals, force and moment equilibrium and work consistency. Pin movement is external work without the half factor divided by force magnitude. These checks establish numerical consistency. No absolute stress, fatigue life, load limit or optimum across untested shapes follows from these estimates.
