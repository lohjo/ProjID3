---
name: verify-projid3
description: Launch, drive and verify the ProjID3 CO2 breakthrough fitter and its mechanistic verifiers. Use when checking that a change to the solver, the fitter, the statistics or the generated figures still works, or when capturing evidence that a run reproduces committed results.
---

# Verify ProjID3

ProjID3 is a batch analysis toolkit, not a service. There is no server, no
port and no UI. "Driving it" means running the command line fitter against a
committed measured run and comparing what comes out against what is committed.

Everything below runs from the repository root unless a step says otherwise.
Use Git Bash on Windows.

## Launch

There is nothing to start and nothing to leave running.

```bash
python -m venv .venv
source .venv/Scripts/activate     # .venv/bin/activate on Linux and macOS
pip install -r requirements.txt
```

Confirm the fitter imports and the registry is intact before anything else:

```bash
cd src/solver && python -c "from breakthrough_fit import models; print(len(models.REGISTRY), 'models')"
```

Expect `24 models`.

## Doctor

Run these in order and stop at the first failure.

```bash
bash scripts/check.sh
```

Expect exit 0 and `all checks passed`. Measured at 34 s on Linux CI and
4 m 55 s on a Windows machine, same commit, identical results. The six steps
are: compile, 41 unit tests, sensitivity write-up numbers, psi-quadrature
proofs, mechanistic gates A and B, psi-quadrature against the mechanistic
model.

If it fails, the failing step prints what to fix. The common causes, in the
order they actually happen:

- **No working Python 3 on PATH.** On Windows, `python3` is often a Microsoft
  Store shim that exists, exits 0 and prints an advert. The script probes by
  running each candidate, so this is reported rather than silently mangled.
- **A missing dependency.** `pip install -r requirements.txt`. Nothing on the
  system PATH is guaranteed to have SciPy.
- **`verify_sensitivity_doc.py` mismatches.** The prose in
  `src/docs/sensitivity-analysis.md` drifted from
  `src/docs/sensitivity_anova_tables.xlsx`. The workbook is authoritative.

Confirm the tree is still clean afterwards:

```bash
git status --short
```

Expect no output. The check redirects the two figure-writing verifiers through
`PROJID3_FIGDIR` into a temporary directory, so committed PNGs are never
touched. If you see modified PNGs, something ran a generator directly.

## Drive

Fit one committed measured run and inspect the result. This exercises the
whole stack: parser, model registry, optimiser, statistics, performance
metrics, figures.

```bash
cd src/solver
python -m breakthrough_fit.main \
    --data "data/newest runs/2026-07-03-conc5-flow0.10.csv" \
    --mass 8.0 --column-diameter 0.85 --column-length 21.0 \
    --out /tmp/projid3-verify
```

Takes about a minute. Expect on stdout:

- the interpreter and library versions,
- `=== 2026-07-03-conc5-flow0.10  (D)  n=413  C0=50010.0 ppm ===`,
- a 24-row table ranked by AICc, with `M24  Parallel two-component sigmoidal
  (Blagojev)` first at AICc `-3891.7` and `M11  Fractal Error-Function
  (Hu 2024)` second,
- six nested F-tests,
- `Performance: t_b=639.0s  t_E=6693.8s  t50=1567.1s  q_dyn=0.9548 mol/kg
  L_MTZ=11.50 cm  psi=0.276`.

`n=413` matters: the parser despikes, so a different row count means the
parser changed. `(D)` means format D, which auto-extracts geometry from the
CSV's own header block.

To prove a change is numerically inert, run the same fit before and after and
diff the results CSV. It is deterministic at a fixed seed on a fixed SciPy:

```bash
diff before/<run>/results_<run>.csv after/<run>/results_<run>.csv
```

Byte-identical is the bar. Do not accept "close enough" without saying what
moved and why.

## Evidence

Save to a directory outside the working tree, so the run leaves no churn
behind. `evidence/` at the repository root works and is gitignored; so does
any scratch directory your reviewer agreed on.

Capture these five:

- `check-final.txt`: full stdout of `bash scripts/check.sh`, including the
  exit code.
- `drive-<date>.txt`: full stdout of the Drive fit.
- `results_<run>.csv`: the fitted table the Drive step wrote.
- `P1_<run>.png`: the overlay figure, as proof that plotting ran headless.
- `git-status-after.txt`: output of `git status --short`, to show the run
  left the tree clean.

Quote exact numbers from stdout. A statement that the fit "looks right" is not
evidence.

## Cleanup

```bash
rm -rf /tmp/projid3-verify
git status --short      # expect no output
```

If a generator was run directly and overwrote committed figures, restore them
rather than committing the churn:

```bash
git checkout -- src/img/generated
```

Do not run that if you meant to regenerate figures.

## Helpers

| Need | Command |
|---|---|
| Model registry contents | `cd src/solver && python -c "from breakthrough_fit import models; [print(m.code, m.p, m.name) for m in models.REGISTRY]"` |
| One model's bounds | `cd src/solver && python -c "from breakthrough_fit.models import get_model; print(get_model('M11'))"` |
| Unit tests alone, fast | `python -m unittest discover -s tests` |
| Statistics without figures | add `--no-plots` to the Drive command |
| Measured run counts and provenance | `python -c "import json;d=json.load(open('src/docs/experiments_passport.json'));print(d['campaign'], d['n_records'], 'logged', d['n_included'], 'included', d['n_excluded'], 'excluded')"` |
| Verifier figures elsewhere | `PROJID3_FIGDIR=/tmp/figs python src/solver/mechanistic_verify.py` |

## What this skill does not verify

Stated rather than faked:

- **Gate C**, the Stampi-Bombelli 2024 benchmark at 400 ppm, is implemented by
  no check in the repository. The Toth parameters it needs are deliberate
  unknowns in `AGENTS.md`.
- **The report tooling** under `src/docs/review/_source/` needs the Final
  Report `.docx` and Microsoft Word closed. `citation_crosscheck.py` fails at
  this head with `could not locate the References heading`, which predates
  this skill.
- **`new_runs_pipeline.py` and the other generators** write into committed
  output trees. They are not driven here, because doing so would rewrite
  committed results.
- **The bench rig itself.** No hardware is reachable from a checkout.
