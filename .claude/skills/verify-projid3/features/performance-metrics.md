# Derive column performance metrics

## Sub-features

- Breakthrough time `t_b` at C/C₀ = 0.05, exhaustion time `t_E` at 0.95 and
  half time `t50` at 0.50, each by linear interpolation between the two
  samples that straddle the level.
- Dynamic capacity `q_dyn` in mol/kg, by trapezoidal integration of
  `1 - C/C₀` from 0 to `t_E`.
- Mass-transfer-zone length `L_MTZ` in metres, from the `t_b` and `t_E` pair.
- Stoichiometric efficiency `psi` as `t_b / t*`, with `t*` the full integral
  of `1 - C/C₀`.
- Equilibrium loading `q0` back-calculated from the Yoon-Nelson half-time, as
  an independent cross-check on `q_dyn`.
- ppm to mol/m³ conversion on the ideal gas law.

## How to get to it (user POV)

These are the numbers that go into the report, so a researcher reads them off
the last two lines of a fitting run rather than invoking anything separately.
They are computed from the raw curve, not from any fitted model, so they do
not depend on which model won.

## Driving it

The metrics come out of the same Drive command as fitting. On
`2026-07-03-conc5-flow0.10.csv` with `--mass 8.0 --column-diameter 0.85
--column-length 21.0`:

```
Performance: t_b=639.0s  t_E=6693.8s  t50=1567.1s  q_dyn=0.9548 mol/kg  L_MTZ=11.50 cm  psi=0.276
q0 from YN tau : 0.8074 mol/kg
```

The unit tests pin the arithmetic independently of any data file, on a ramp
where every answer is exact:

```bash
python -m unittest discover -s tests -k TestPerformance -v
```

Seven tests. The ramp is `t = [0, 10, 20]`, `y = [0, 0.5, 1.0]`, giving
`t_b = 1.0`, `t50 = 10.0`, `t_E = 19.0`, `t* = 10.0`, `psi = 0.1`,
`L_MTZ = 0.2` m at `L_bed = 0.38` m, and `q_dyn = 30.0` mol/kg at flow 2,
C₀ 3, mass 1.5.

## Gotchas

- **`q_dyn` carried a stray factor of 1000 until May 2026.** Values were a
  thousand times too low. `test_dynamic_capacity_has_no_stray_factor_of_1000`
  pins it at exactly 30.0 mol/kg on the ramp above; reintroducing the divisor
  makes that test report `0.03 != 30.0`, which was checked. If you touch
  `q_dyn_trapz`, that test is the tripwire.
- **`q_dyn` is currently not measurable on this rig.** The sensitivity
  analysis found 78.4 % of its variance is pure replicate error and replicates
  differ by up to 3.04x. Treat a single `q_dyn` as indicative only, and read
  the standing flags in `AGENTS.md` before drawing a capacity conclusion.
- **`L_MTZ` has a hard floor of half the bed length.** The formula
  `[1 - (t_E - t_b) / (2 t_E)] * L_bed` cannot go below `0.5 * L_bed`, so its
  effects are never physically large. Measured CV is about 4 %.
- **Missing crossings return NaN, not an error.** A curve that never reaches
  0.05 gives `t_b = nan`, which propagates into `L_MTZ` and `psi`. Check for
  NaN rather than assuming a number came back.
- **`t_E` truncates `q_dyn` but not `t*`.** `q_dyn` integrates to `t_E`, `psi`
  integrates over the whole trace. A run cut short before saturation therefore
  biases the two differently.
- **The gas constant is hardcoded as 8.314.** Not `scipy.constants.R`. Fine
  for three significant figures, worth knowing if you ever chase a last-digit
  difference against another tool.
