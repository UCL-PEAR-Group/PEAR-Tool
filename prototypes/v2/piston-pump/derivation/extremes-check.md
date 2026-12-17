# High-rate capability check

17 December 2026 · [Decision 18](../DOCKET.md) · [Section 2.22](extremes.tex) · [Calculation note, pp. 84–86](pump.pdf)

Preserve the option to command 7 L/min at 180 beats/min. Screen every candidate for this combination and report each mode separately. Do not claim loaded capability from a speed rating or an unloaded run. The 7 L/min at 40 beats/min comparison tests travel. Both paired load cases still require agreement.

## What gets checked

| Case | Why retain it | Evidence still needed |
| --- | --- | --- |
| Approved cases across 2–7 L/min and 40–180 beats/min | Required operation. Check 2, 5 and 7 L/min where compatible and retain 100, 120 and 180 beats/min in the rate programme. | Matched rate, flow, pressure and waveform for each case. Include lower flows if their loads reduce the drive margin. |
| 7 L/min at 180 beats/min | Design stress check. At fixed effective area and split, fast reversal raises acceleration and the rate of torque change. | Demonstrate actual net flow at an agreed load and duration in each mode. Record unresolved or failed checks before choosing the hardware. |
| 7 L/min at 40 beats/min | Long-travel comparison. Net volume rises from 38.89 to 175 mL per beat. | Check limits of travel, both clearances, measured efficiency, filling and stop margin under the matched load. |
| Pressure and thermal extremes | Peak torque, braking, peak terminal voltage and repeated thermal loading may occur at different instants or in different cases. | Simultaneous chamber pressures, actuator traces, supply demand, liquid condition, temperatures and duty duration. Keep fault stops separate. |

For each comparison, evaluate all three timing splits with systole first. Modes I and III use advance followed by return in one beat. Mode II uses a move and hold per beat, alternating the delivering face. Mode III requires a periodic inventory balance, including a source for the rod displacement deficit.

## Reproduce the voltage comparison

The model in (F2.219) keeps only the rotor inertia, back EMF, resistance and inductance. Its dimensionless ordinate uses the peak back EMF for that motion. A value of 1.135 means a predicted voltage 13.5% above peak back EMF. It does not mean a 13.5% increase in the supply or a design reserve. The real motor may have less voltage available than the command requires.

For each torque constant, solve the cubic derivative of the voltage polynomial and compare all interior stationary points with the one-sided endpoint values. Independently evaluate the differentiated expression on increasingly fine time grids. The script verifies the arithmetic and the predicted timing under these assumptions. No measured data enter it.

```python
import numpy as np
from numpy.polynomial import Polynomial as Poly

J, R, L = 0.214e-4, 7.8, 5.0e-3
ke = 10.3 * 60 / (1000 * 2 * np.pi)
G = Poly([0, 0, 0, 10, -15, 6])
assert np.isclose((7000/40)/(7000/180), 4.5)
assert np.isclose((15/8)*7/0.4, 32.8125)
assert np.isclose(G(1) - G(0), 1)

for xi in (0.4, 0.5, 0.6):
    T = xi / 3
    for kt in (0.090, 0.098):
        c = J / (ke * kt)
        phi = (8/15) * (G.deriv() + c * (
            R/T * G.deriv(2) + L/T**2 * G.deriv(3)))
        roots = phi.deriv().roots()
        pts = [0, 1] + [r.real for r in roots
                        if abs(r.imag) < 1e-10 and 0 < r.real < 1]
        peak = max(pts, key=phi)
        assert abs(phi.deriv()(peak)) < 1e-10
        for steps in (100, 1000, 10000, 100000):
            u = np.linspace(0, 1, steps+1)
            h = u*(1-u)
            ref = 16*h**2 + 32*c*(R/T*h*(1-2*u) + L/T**2*(1-6*h))
            assert np.max(abs(ref - phi(u))) < 1e-12
            assert abs(u[ref.argmax()] - peak) <= 1/steps
            assert abs(ref.max() - phi(peak)) < 10/steps**2
        print(f"{xi:.2f} {kt:.3f} {peak:.4f} {1000*T*peak:.1f} {phi(peak):.3f}")
```

| Moving fraction | Torque constant (N·m/A) | Fraction at maximum | Time from start (ms) | Peak voltage / peak back EMF |
| ---: | ---: | ---: | ---: | ---: |
| 0.40 | 0.090 | 0.3752 | 50.0 | 1.135 |
| 0.40 | 0.098 | 0.3833 | 51.1 | 1.115 |
| 0.50 | 0.090 | 0.3960 | 66.0 | 1.089 |
| 0.50 | 0.098 | 0.4032 | 67.2 | 1.076 |
| 0.60 | 0.090 | 0.4112 | 82.2 | 1.063 |
| 0.60 | 0.098 | 0.4177 | 83.5 | 1.053 |

## Loaded acceptance remains open

Record the pressure and signed-flow traces at the declared planes. Use synchronised motor terminal voltage, armature current, shaft speed, plunger position, both chamber pressures, supply current, actual fluid properties and temperatures. Confirm calibration, timing uncertainty and directional limits. Refine the time grid near reversals and valve events until the limiting margins and times are stable against the measurement uncertainty.

Measure delivered volume over complete mechanical cycles. At 7 L/min require the absolute mean-flow error plus expanded uncertainty to be no greater than 0.14 L/min. Check pressure tracking, flow timing, filling, pulse spacing and thermal duty separately. The PDS does not prescribe a numerical extra reserve. Use separate data to calibrate the loss model and to validate its predictions at the declared loads.

## Basis

- [12] PEAR, PDS-PUMP-001, PDS_Pump.pdf, pp. 1, 3 and 5. The instantaneous systemic outlet peak, systemic mean port ranges and protective limits serve different purposes. The 5 A limit applies to the shared supply.
- [39] [RS 263-5995, V10751, p. 2](https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf) and [58] [McLennan M66, pp. 2–3](https://www.mclennan.co.uk/datasheet/1455). Both list the same rotor inertia, terminal resistance, inductance and voltage constant. Their torque constants differ. See the [motor comparison](motor-check.md).
- [59] [Nguyen Thanh et al., 2023, equations 3–4](https://doi.org/10.32985/ijeces.14.10.10) for the electrical and torque equations. The timings and curve in Figure 27 are derived here from the project's quintic reference.
