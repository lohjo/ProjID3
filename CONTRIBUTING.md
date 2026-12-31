# Contributing

## Setup

```bash
python -m venv .venv
source .venv/Scripts/activate     # Git Bash on Windows; .venv/bin/activate elsewhere
pip install -r requirements.txt
```

## Before you open a pull request

```bash
bash scripts/check.sh
```

One command, about five minutes, and the same one CI runs. It must exit 0. If
a step fails it prints what to fix.

Add a test for any change to the CSV parser, the statistics, the unit
conversions, the performance metrics or the model registry.
`tests/test_breakthrough_fit.py` and `tests/test_parse.py` use the standard
library's `unittest`, so there is no test framework to install. Assert what a caller can observe, not how the function is written.

## Rules a check cannot enforce

The domain rules live in `AGENTS.md` and are not restated here. The short
version is that this repository mixes 21 measured bench runs with a set of
synthetic placeholder runs, and the rules exist to stop the two being confused
in a figure or a write-up. Read `AGENTS.md` before touching anything under
`src/solver/data/` or `src/img/generated/`.

| Rule | Enforced by |
|---|---|
| Every source file parses | `scripts/check.sh`, compile step |
| Statistics, conversions and metrics keep their behaviour | `tests/test_breakthrough_fit.py` |
| Every CSV format still parses into a usable run | `tests/test_parse.py` |
| `q_dyn` carries no stray factor of 1000 | `tests/test_breakthrough_fit.py::test_dynamic_capacity_has_no_stray_factor_of_1000` |
| All 24 models evaluate in-bounds without raising | `tests/test_breakthrough_fit.py::test_every_model_evaluates_in_bounds_without_raising` |
| Numbers in the sensitivity write-up match its workbook | `src/docs/verify_sensitivity_doc.py` |
| Gate A, L² error under 1 % | `src/solver/mechanistic_verify.py` |
| Gate B, Rankine-Hugoniot front speed within 10 % | `src/solver/mechanistic_verify.py` |
| Psi-quadrature error bounds hold | `src/solver/psi_quadrature_proof_checks.py` |
| Build output and figure backups stay untracked | `.gitignore` |
| Shell scripts keep LF endings | `.gitattributes` |
| Synthetic runs are never presented as measured | nothing. Reviewer judgement, see `AGENTS.md` |
| Gate C, Stampi-Bombelli benchmark at 400 ppm | nothing. Not implemented |
| Figures in a report come from the measured basis | nothing. Reviewer judgement |

The last three rows are the honest gaps. A rule with no check is a rule that
will be broken eventually, so if you implement one of them, move its row.

## Licence and ownership, unresolved

This was a team project with academic supervisors, and some of what is
committed here was not written for release:

- The MIT `LICENSE` names "ProjID3 contributors". Every team member and the
  institution should agree to that before the repository is promoted as open
  source. Nobody has recorded that agreement yet.
- Three committed PDFs are other people's copyrighted papers, not project
  work: `src/docs/hu2024.pdf`,
  `src/docs/literature/lecturer-references/hu2024__MAIN.pdf` and
  `src/docs/archive (DO NOT OPEN)/1-s2.0-S2214714424002976-main_unlocked.pdf`.
  The MIT licence does not cover them. They are already in the published git
  history, so deleting them from the tip would not undo their publication.
  The `_unlocked` suffix on the third suggests its access restrictions were
  stripped, which is worth checking before the repository is promoted.
- `src/solver/1_Flat_Entrance/` holds ANSYS Fluent case files and
  `everyudf.c`. Nothing in the repository references them and no author is
  recorded. Their licence cannot be established from what is here.
- The measured data under `src/solver/data/` was taken on institutional lab
  equipment. Whether it may be published is the institution's call.

None of this is licensed silently. Resolve it before treating the repository
as released.

## Reporting a vulnerability

See `SECURITY.md`.
