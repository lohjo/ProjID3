# ProjID3: CO₂ adsorption breakthrough in packed-bed columns

Fits measured CO₂ breakthrough curves from a packed-bed adsorption column
against 24 closed-form models, ranks them by corrected AIC, and derives the
column performance metrics (breakthrough time, dynamic capacity, mass-transfer
zone length, stoichiometric efficiency). Alongside the fitter sits a
mechanistic 4-PDE model of the column with numerical verifiers for its
closed-form limits.

Built as a Year-3 design project (April 2026 semester, supervisors Prof. Erik
Birgersson, NUS, and Dr. Prapatsorn Borisut, SUTD). It is a research
workspace, not a packaged library: the derivation, the data, the figures and
the code that links them all live here together.

![Sixteen measured breakthrough curves overlaid on a flow by concentration grid](src/img/generated/report/R2_grid_overlay.png)

## Who it is for

Anyone fitting fixed-bed breakthrough data who wants more than a single
Yoon-Nelson fit: the model set spans logistic, Clark, dose-response,
Wolborska, Gudermannian, error-function, Gompertz, Weibull, Klinkenberg,
Chern-Chien and fractal-kinetic families, so you can see which family the data
actually prefers rather than assuming one.

## What is here

- `src/solver/breakthrough_fit/`: the fitter. `models.py` holds the 24-model
  registry with bounds and initial-guess strategies, `fit.py` runs curve_fit
  with an L-BFGS-B fallback over 10 starts at a fixed seed, `stats.py` scores
  them, `performance.py` derives the column metrics, `plots.py` draws P1 to P7.
- `src/solver/data/new runs/` and `src/solver/data/newest runs/`: the 21
  measured bench runs. These are the only real data in the repository.
- `src/solver/`: the mechanistic model and its verifiers
  (`mechanistic_verify.py`, `psi_quadrature_verify.py`).
- `src/docs/`: the derivation, the proofs and the results write-ups.
  `mechanistic-model.md` is the source of truth for the model maths and
  `experimental-results.md` for the measured basis.
- `src/img/generated/`: figures, written headless at 300 dpi.

The `*ml_*g.csv` and `May-*.csv` files under `src/solver/data/` are synthetic
validation placeholders, not measured data. Two files in `newest runs/` are raw
sensor logs with no embedded geometry and are excluded from the fits rather
than filled in. `src/docs/experiments_passport.json` records the provenance,
SHA-256 and flags of every run.

## Quickstart

Needs Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/Scripts/activate     # Git Bash on Windows; .venv/bin/activate elsewhere
pip install -r requirements.txt

cd src/solver
python -m breakthrough_fit.main \
    --data "data/newest runs/2026-07-03-conc5-flow0.10.csv" \
    --mass 8.0 --column-diameter 0.85 --column-length 21.0 \
    --out /tmp/projid3-demo
```

That fits all 24 models to one measured run and prints the ranked table, the
nested F-tests and the performance metrics, then writes
`results_<run>.csv` and figures P1 to P7 under `--out`. It takes about a
minute. Pass `--no-plots` for the statistics alone.

To refit the whole measured basis, use the pipeline entry points described in
`AGENTS.md`. They write into the committed output trees, so run them only when
you mean to regenerate committed results.

## Configuration

Geometry and flow come from the command line, or from the CSV's own embedded
header where the file carries one (parser format D).

| Setting | Where | Default | Meaning |
|---|---|---|---|
| `--data` | CLI, required | none | CSV path or glob |
| `--c0` | CLI | from the file | inlet concentration in ppm, overrides the file |
| `--flow` | CLI | from the file | volumetric flow in mL/min |
| `--mass` | CLI | none | adsorbent mass in grams; without it `q_dyn` is NaN |
| `--column-diameter` | CLI | `3.37` | column inner diameter in cm |
| `--column-length` | CLI | `32.5` | packed-bed length in cm |
| `--temperature` | CLI | `298.0` | operating temperature in K |
| `--pressure` | CLI | `101325.0` | operating pressure in Pa |
| `--bed-void` | CLI | `0.37` | bed void fraction |
| `--rho-b` | CLI | `700.0` | bulk density in kg/m³, used by Chern-Chien only |
| `--out` | CLI | `breakthrough_out` | output directory |
| `--top-n` | CLI | `8` | models overlaid in figure P1 |
| `--no-plots` | CLI | off | statistics only, no figures |
| `BREAKTHROUGH_AXES_LOG` | environment | unset | when set, logs axis-origin snapping decisions |
| `PROJID3_FIGDIR` | environment | per script | redirects verifier figures, used by the check script |

The defaults for diameter and length are the CLI's own fallbacks, not this
rig's geometry. The measured column is 38.6 cm long with an 8.5 mm inner
diameter and a bed of roughly 21 cm, so pass the per-run values.

## Checks

```bash
bash scripts/check.sh
```

One command. It took 34 s on Linux CI and 4 m 55 s on a Windows machine, on
the same commit and with identical results, so budget by platform. It
compiles every source file, runs 41 unit tests over the CSV parser, the
statistics, the unit conversions, the performance metrics and the model
registry, re-verifies the numeric claims in the sensitivity
write-up against its workbook, and runs both numerical verifiers for the
mechanistic model and the psi-quadrature limit. Each step prints what to fix
when it fails. The same command runs in CI.

Gate A (linear advection-diffusion, L² error under 1 %) and gate B
(Rankine-Hugoniot front speed within 10 %) are asserted by
`src/solver/mechanistic_verify.py` and pass. Gate C, the Stampi-Bombelli 2024
benchmark at 400 ppm, is not asserted by any check in this repository.

## Contributing

See `CONTRIBUTING.md` for the workflow and `AGENTS.md` for the domain rules
that no check can enforce, in particular the rule against presenting the
synthetic placeholder runs as measured results.

## Licence

MIT, see `LICENSE`.

The licence covers the code and the written analysis. It does not cover the
third-party journal PDFs under `src/docs/`, which are redistributed copies of
other people's papers, nor the ANSYS Fluent case files under
`src/solver/1_Flat_Entrance/`, whose authorship within the project team is not
recorded. See `CONTRIBUTING.md` for what is still unresolved.
