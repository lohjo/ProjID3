# Sensitivity analysis and write-up checking

## Sub-features

- Cluster ANOVA over the 3x3 flow by concentration grid, apportioning variance
  in `t_b`, `q_dyn`, `L_MTZ` and `psi` between flow, concentration and
  replicate error.
- Standardised regression coefficients for empirical-parameter sensitivity.
- Identifiability analysis on the fractal-kinetic parameters.
- A workbook of tables at `src/docs/sensitivity_anova_tables.xlsx` and figures
  under `src/img/generated/sensitivity/`.
- A verifier that re-reads every number in the prose write-up and checks it
  against the workbook.

## How to get to it (user POV)

The conclusions a reader cares about are in
`src/docs/sensitivity-analysis.md`. The point of the verifier is that those
sentences cannot drift from the workbook without a check failing, so the prose
is the interface and the workbook is the source of truth.

## Driving it

Verification is cheap, safe and part of `scripts/check.sh`:

```bash
python src/docs/verify_sensitivity_doc.py
```

Measured on a clean head:

```
numeric tokens in document : 746
workbook claims checked    : 341
mismatches                 : 0

>>> ALL CHECKS PASSED
```

Exit 0, 7 s, writes nothing.

Regenerating the analysis is a different matter. `src/solver/sensitivity_anova.py`
rewrites the workbook and the committed figures, so it is not driven by the
check and should not be run to "verify" anything.

## Gotchas

- **Do not run the generator to verify.** `sensitivity_anova.py` overwrites
  `src/docs/sensitivity_anova_tables.xlsx` and ten committed PNGs. Run the
  verifier instead. The generator also has uncommitted operator edits at the
  time of writing.
- **The verifier is a one-way check.** It proves the prose matches the
  workbook. It does not prove the workbook matches the data. If the underlying
  results CSVs change, the verifier will keep passing while both drift
  together.
- **`q_dyn` conclusions are withdrawn.** 78.4 % of its variance is pure
  replicate error and replicates differ up to 3.04x, so the earlier
  "concentration sets capacity" claim does not stand. The acquisition endpoint
  needs fixing (run to C/C₀ = 0.98) before any capacity conclusion. The
  verifier does not and cannot catch a claim that is merely unwarranted.
- **M10 and M11 `k0` and `h` are not independently identifiable**, with rank
  correlations 0.984 and 0.971. Report the combination `kappa = k0 * tau0^-h`,
  not `k0` alone.
- **Do not pool the five older runs with the grid.** Bed length and inner
  diameter differ systematically between the two campaigns and every eta²
  falls when they are pooled. The basis is n = 16 for the grid, n = 21 pooled,
  and inference uses the grid.
- **`2026-07-22-conc10-flow0.10.csv` is mis-named** and the write-up and the
  committed artefacts disagree about which flow it was fitted at. The document
  says 0.15 lpm "throughout", the artefacts show 0.10 because the parser reads
  the numeric cell. Reconcile before quoting its capacity numbers. Three
  further files have the same prose-versus-cell conflict.
