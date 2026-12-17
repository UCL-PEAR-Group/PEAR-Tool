# Motor torque through the plunger sweep

17 December 2026 · [Section 2.21](motor.tex) · [Calculation note, pp. 80–83](pump.pdf) · [Moving mass](mass-check.md)

The two lines in Figure 26 answer a specific question. What electromagnetic torque would the motor develop at a fixed speed if the terminal voltage were 24 V and the current were steady? The amplifier rows give shaft ratings under their respective catalogue conditions. Neither curve has been validated for the PEAR drive.

## Inputs and provenance

| Source | What enters this calculation |
| --- | --- |
| [39. RS V10751, p. 2](https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf) | Supplied 263-5995 leaflet. At 24 V the rated and typical peak torques are 12 and 27 N·cm. The limiting continuous and peak entries are 14 and 36 N·cm. The torque constant is 9.0 N·cm/A. |
| [57. RS stock 263-5995](https://uk.rs-online.com/web/p/servo-motors/2635995) | Series and voltage check. Exclude the inconsistent 12 N·m stall field. |
| [58. McLennan M66, sheet 1501, pp. 2–3](https://www.mclennan.co.uk/datasheet/1455) | M66CE-24, reference amplifiers MSE421-30 and MSE421-60. Torque constant 9.8 N·cm/A. Both sheets give 7.8 Ω, 5.0 mH and 10.3 V per 1,000 rev/min. Supply limits differ across the sheets. No higher voltage is approved here. |
| [59. Nguyen Thanh et al., 2023, equations 3–4](https://doi.org/10.32985/ijeces.14.10.10) | Armature circuit, electromechanical conversion and rotor dynamics. The paper's test motor supplies no numerical PEAR inputs. |
| [60. Portescap, Brushed DC Motor Basics](https://www.portescap.com/en/products/brush-dc-motors/brushed-dc-motor-basics) and [61. Reliability Estimation of Coreless Brush DC Motors, p. 2](https://www.portescap.com/-/media/project/automation-specialty/portescap/portescap/pdf/whitepapers/wp_reliability_estimation_of_coreless_brush_dc_en.pdf) | General behaviour of losses and continuous versus intermittent operation. No motor-specific thermal duration is transferred. |

## Reproduce Figure 26 and the speed table

The following arithmetic uses revolutions per minute, volts, amperes and newton metres. Convert N·cm to N·m by dividing by 100. One constant terminal voltage gives a straight line for each torque constant. Zero-speed intercepts describe the model before current or thermal protection. They are unsuitable for specifying stall or braking duty.

```python
from math import isclose, pi, sqrt

R, L, U = 7.8, 0.005, 24.0
ke_rpm = 10.3 / 1000
kt = (0.090, 0.098)
n_ref = 1600
emf = ke_rpm * n_ref
assert isclose(emf + R * 1.3, 26.62)
assert isclose(emf + R * 1.0, 24.28)
assert round(0.12 * n_ref * 2 * pi / 60, 1) == 20.1
assert round(ke_rpm * 60 / (2 * pi), 5) == 0.09836
assert round(1000 * L / R, 3) == 0.641

for u in ((3 - sqrt(3)) / 6, (3 + sqrt(3)) / 6):
    assert isclose(16 * u**2 * (1 - u)**2, 4 / 9)
assert isclose(n_ref * 0.012 / 60, 0.320)

for n in (n_ref * 4 / 9, 1000, 1600, 1800, 2000, 2300):
    i = (U - ke_rpm * n) / R
    print(f"{n:7.2f} {i:.3f} {kt[0]*i:.4f} {kt[1]*i:.4f}")
```

At the upper reference rating, the voltage discrepancy is 2.62 V under the stated assumptions. Replacing the torque constant cannot resolve this discrepancy because it appears in the torque law alone. A positive brush drop would increase the necessary terminal voltage for the same current and speed. Neither the 24 V catalogue supply nor the driver input current establishes the quantities across and through the armature.

## Check the tracking calculation

For a prescribed load history, equation (F2.214) is linear in the complete moving mass. To restrict the [mass interval in Section 2.20](mass.tex), apply the same endpoint sorting to the two voltage inequalities. Use the coefficient of the moving mass in (F2.214). If the coefficient is zero, test the voltage directly. Repeat for the current limits in (F2.213). The boundaries can differ in forward motoring, braking and reverse motoring.

- With zero inductance the voltage test recovers the steady relation, even if the mechanical speed is changing.
- Mid-sweep acceleration is zero. The quintic jerk is finite and non-zero, so voltage can depend on the mass through the rate of change of current.
- During a stationary hold with constant pressure and load, both speed and jerk vanish. Sustaining a load can still require current. Treat static friction as a range at rest.
- A discontinuous demanded torque would require a discontinuous current. With finite voltage and inductance, integrate the current equation and assess tracking error through the event.

## Calibration and independent checks

1. Identify the motor revision and amplifier. Record supply sag, available signed terminal voltages, current protection, braking mode and the permitted repeated duty. Keep peak duration unresolved where the supplier gives no limit.
2. Measure differential motor voltage, armature current, speed, position and both chamber pressures on one clock. For a switching drive, resolve the switching waveform or use synchronised averages for the electrical balance. Retain the current ripple for heating estimates.
3. Compare matched steady points in both directions at recorded temperatures. Estimate back EMF and effective resistance using independent speed and load variation. Use calibrated shaft torque or a known reaction load to estimate the torque constant and drag. Voltage and current alone cannot separate them.
4. Reserve separate loaded sweeps for independent validation against measured signals. Compare current, torque, speed, plunger position and stopping time at both acceleration extrema, peak speed, reversals and valve transitions. Check sensor offsets, timing uncertainty, repeatability and sensitivity to the time step.
5. Compare the worst signed current and voltage margins over the approved operating combinations and repeated cycles. A peak-torque check alone cannot establish a thermal duty or a mass limit. Report the limiting point and its uncertainty before choosing a reserve.
