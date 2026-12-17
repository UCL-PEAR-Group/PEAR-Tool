# Translating mass at maximum mean delivery

17 December 2026 · [Section 2.20](mass.tex) · [Calculation note, pp. 77–79](pump.pdf)

Decision 17 uses one measured translating mass. A single physical assembly must satisfy the torque limits in both directions on all required duties. This note checks the algebra and the unit conversions. No bore, efficiency, drive margin or compatible operating point has been selected.

## Definition and inputs

- PEAR, `PDS_Pump.pdf`, p. 1 (P01, P03, P09 and P10) and p. 5. The upper cycle-mean setpoint is $7\,\mathrm{L/min}$. The rate capability spans 40 to 180 beats/min. Approve combinations individually. The tracking tolerance is separate from design reserve. The specified mean is measured at the pump outlet over complete cycles.
- [Direct drive](inertia.tex), Decision 16 and [Ooznest TR12×12–2P](https://ooznest.co.uk/product/tr12x12-2p-lead-screw-cut-to-size/). Use the lead of 12 mm per turn. [RS leaflet V10751, p. 2](https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf) gives $J_m=0.214\,\mathrm{kg\,cm^2}$. The listed torque ratings do not determine either loaded torque margin.
- [Quintic reference](braking.tex), [timing](phase-cases.tex), [parallel dwell](parallel-duty.tex) and [delivery efficiencies](operating.tex). At equal geometry, moving fraction, flow and rate, use $A_Q=\eta_{v,c}A_c$ for cap delivery and $A_Q=(\eta_{v,c}A_c+\eta_{v,r}A_r)/2$ in parallel. Mode III requires periodic replenishment. Use the cap and annular areas separately for loads.

## Unit check and reverse calculation

Use $f_h=H/60$ in hertz for a numerical rate $H$ in beats/min. With $k_z=0.012/(2\pi)$ in metres per radian and $\overline Q_{\max}=7/60000$ in cubic metres per second, the table in (F2.200) uses

$$
C_7=\frac{\sqrt{3}\,\xi^2}{10 k_z\,\overline Q_{\max}\, f_h}
(10^{-4}\,\mathrm{m^2})(10^{-2}\,\mathrm{N\,m})
\simeq 46.640555\,\frac{\xi^2}{H}\,\mathrm{kg}.
$$

The area and torque factors convert square centimetres and newton centimetres to SI. Use full precision in decisions. The first term of (F2.199) has dimensions of mass since the denominator has units of $\mathrm{m^4/s^2}$ and the numerator has units of $\mathrm{kg\,m^4/s^2}$. The rotor alone consumes $J_m/k_z^2=5.86693\,\mathrm{kg}$ of the equivalent allowance. Count all the rotating parts once.

For a known complete moving mass, invert the peak test at the same operating condition.

$$
\overline Q\le
\frac{\sqrt{3}\, A_Q\,\xi^2 M_a}
{10 k_z f_h (m_{\rm CR}+J_{\rm rot}/k_z^2)} .
$$

This is a necessary condition at one peak. If torque, pressures or efficiency vary with the trial flow, evaluate them at that flow. The smallest full-cycle limit can occur away from either acceleration peak. Recheck lower flows with their own loads.

## Reproduce the timing table

This standalone arithmetic check uses the stroke and moving duration directly. It computes the mass corresponding to a unit torque per unit area for conversion purposes. It assigns no dimensions or torque ratings to the pump.

```python
from math import pi, sqrt, isclose
k = 0.012 / (2 * pi)
for rate in (40, 60, 70, 80, 100, 120, 180):
    beat = 60 / rate
    volume_ml = 7000 / rate
    coefficients = []
    for fraction in (0.40, 0.50, 0.60):
        time = fraction * beat
        area_times_accel = (10 / sqrt(3)) * (volume_ml * 1e-6) / time**2
        coefficient = 1e-6 / (k * area_times_accel)
        direct = sqrt(3) * fraction**2 * 1e-6 / (10 * k * (7/60000) * (rate/60))
        assert isclose(coefficient, direct, rel_tol=1e-12)
        coefficients.append(f"{coefficient:.5f}")
    print(rate, f"{volume_ml:.2f}", *coefficients)
```

## Limits and verification

- At equal efficiencies, taking the rod diameter to zero makes the mode-specific conversion areas equal. A different schedule can still change acceleration.
- At fixed mean flow, efficiency, geometry and moving fraction, doubling rate halves travel, preserves peak speed and doubles acceleration. At fixed torque headroom this halves the total equivalent allowance before subtracting rotary inertia.
- A positive acceleration makes the upper motor torque the active upper mass constraint. A negative acceleration makes the lower motor torque the active upper mass constraint. At zero acceleration, compare load directly against the attainable torque interval.
- The signed interval test holds for prescribed loads and instantaneous torque limits. In a time-domain drive model, preserve voltage and current dynamics, braking state and thermal history. Update any load that depends on the trial mass. Refine time resolution around changing valve states and reversals until the inferred margin is stable relative to its uncertainty.
- For hardware qualification, record the measured complete moving mass, both chamber pressures, actual plunger position, shaft speed, current, supply voltage and signed flow on a common clock. Compare predicted and measured stopping under independent loading conditions. Check pressure, filling, clearances, stroke, sustained duty and reserve separately.
