# Fit a breakthrough curve against 24 models

## Sub-features

- Parse a run CSV, auto-detecting one of four layouts (A, B, C, D) and
  despiking the concentration trace.
- Extract geometry, mass, flow and inlet concentration from the file's own
  embedded header, for format D files only.
- Fit all 24 registered models with `curve_fit`, falling back to L-BFGS-B,
  over 10 starts at seed 42.
- Score every fit: R², adjusted R², RMSE, reduced chi², AIC, AICc, AICc
  weight, average absolute deviation.
- Rank by AICc and run six nested F-tests between the model pairs that differ
  by exactly one parameter.
- Write `results_<run>.csv` and seven diagnostic figures, P1 to P7, headless
  at 300 dpi.

## How to get to it (user POV)

A researcher has a CSV from the bench rig and wants to know which kinetic
model the curve prefers. They run one command and read the ranked table.

There is no UI and no server. The entry point is
`python -m breakthrough_fit.main`, run from `src/solver`, and the package is
importable as `breakthrough_fit` only from that directory.

## Driving it

```bash
cd src/solver
python -m breakthrough_fit.main \
    --data "data/newest runs/2026-07-03-conc5-flow0.10.csv" \
    --mass 8.0 --column-diameter 0.85 --column-length 21.0 \
    --out /tmp/projid3-verify
```

Checkable assertions on a clean head:

| Expect | Value |
|---|---|
| Format and row count | `(D)  n=413` |
| Inlet concentration | `C0=50010.0 ppm` |
| Best model by AICc | `M24  Parallel two-component sigmoidal (Blagojev)` |
| Best AICc | `-3891.7` |
| Second | `M11  Fractal Error-Function (Hu 2024)`, AICc `-3664.89` |
| Nested F-tests printed | 6 |
| Files written | `results_<run>.csv` plus `P1`..`P7` PNGs |

A `--no-plots` pass on this run measured 61 s wall clock, almost all of it in
the optimiser rather than in rendering, so skipping figures saves less than it
looks like it should.

To check the registry without fitting anything:

```bash
python -m unittest discover -s ../../tests
```

41 tests, under a fifth of a second.

## Gotchas

- **`--mass` is not optional in practice.** Without it `q_dyn` prints as `nan`
  and the isotherm back-calculation is skipped silently. Format D does not
  supply mass to the CLI even though the file carries it.
- **The CLI's geometry defaults are not this rig.** `--column-diameter`
  defaults to 3.37 cm and `--column-length` to 32.5 cm. The measured column is
  0.85 cm by 38.6 cm with a bed near 21 cm. Omitting them produces a confident
  wrong `L_MTZ` and `psi`.
- **M18 and M19 return NaN statistics.** The Chern-Chien pair is implicit and
  solved by `brentq`; it fails to converge on this data and lands at the
  bottom of the table with `nan` R². That is the committed behaviour, not a
  regression.
- **M22 can return a negative R².** `n-Order Bohart-Adams` fits worse than the
  mean. Also committed behaviour.
- **Per-run failures do not stop the run.** `main` catches exceptions per file
  and prints `!! <path>: <error>` to stderr, then carries on. A glob over many
  files can therefore exit 0 with some runs missing. Count the output
  directories.
- **Four committed CSVs disagree with themselves about flow rate.** The prose
  header and the numeric cell differ; the parser reads the numeric cell. See
  `AGENTS.md`. Any `q_dyn`, `L_MTZ` or `psi` for those four is provisional.
- **The default `--out` is `breakthrough_out`**, a committed tree. Always pass
  `--out` to somewhere disposable when verifying.
