# Insert results into the Final Report .docx

## Sub-features

- Build report tables from committed results CSVs and the ANOVA workbook,
  refitting nothing (`report_stats_tables.py`).
- Insert the experiments section and the figure and statistics passes into the
  Final Report `.docx` (`insert_experiments_section.py`,
  `insert_figures_and_stats.py`).
- Verify the written report: 35 checks including roughly 12,148 table cells
  (`verify_figures_and_stats.py`).
- Cross-check citations in the prose against the references section
  (`citation_crosscheck.py`).
- Mirror the report back out to Markdown (`extract_report.py`).
- Downscale figures into a gitignored `_figcache/` without touching the
  committed PNGs.

## How to get to it (user POV)

The author writes in Word and these scripts keep the generated numbers and
figures in the document in step with the repository, rather than the author
retyping 12,000 table cells.

## Driving it

**Not driven in this environment.** It needs the Final Report `.docx`, which
carries uncommitted operator edits, and Microsoft Word must be closed because
it holds an exclusive write lock. Running these scripts would rewrite the
operator's in-progress document.

What was established without driving them:

| Script | Status at this head |
|---|---|
| `citation_crosscheck.py` | **exit 1**, `could not locate the References heading`. Pre-existing, predates this work. |
| `report_stats_tables.py` | not run, reads committed CSVs only, refits nothing |
| `insert_experiments_section.py` | not run, one-shot non-idempotent migration, already applied 2026-08-09 |
| `insert_figures_and_stats.py` | not run, same, already applied 2026-08-09 |
| `verify_figures_and_stats.py` | not run, needs the `.docx` |
| `extract_report.py` | not run, needs the `.docx` |

The safe way to exercise the insertion passes when you do have the document is
`--dry-run`, which stops before the copy-back.

## Gotchas

- **Word takes an exclusive lock.** A `~$2_PI05_Final_Report.docx` lock file
  under `src/` means Word is open and the scripts will fail. One such stale
  lock file was tracked in git and has been untracked; `.gitignore` now
  excludes the `~$` pattern.
- **Two of these are one-shot migrations, not tools.**
  `insert_experiments_section.py` and `insert_figures_and_stats.py` are
  non-idempotent and were already applied on 2026-08-09. Re-running them
  duplicates content. Write a new module rather than re-running or extending
  either.
- **`citation_crosscheck.py` fails at this head.** It cannot find the
  References heading. This is recorded as a pre-existing failure and is
  deliberately excluded from `scripts/check.sh`, because the check command
  contains only steps that pass. Fixing it needs the document.
- **Every script works on a copy and only overwrites the report once each step
  succeeds.** That is the design and it is worth preserving. Do not add a
  script that edits the report in place.
- **`verify_figures_and_stats.py` reads a backup docx.** It references
  `src/T32_PI05_Final_Report.backup-2026-08-09-prefigures.docx`, so that file
  is load-bearing despite looking like a stray backup. Both report backups
  were deliberately left tracked when the figure backup folders were
  untracked, for this reason.
- **The report is 43.7 MB.** It dominates the repository's tracked size. Any
  future size work has to start there, and it cannot be solved at the tip,
  because every past revision is already in the published history.
