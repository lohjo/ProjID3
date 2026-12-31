# Deployment and hosting

## The short answer: nothing to host

ProjID3 is a batch analysis toolkit. It has no server, no HTTP surface, no
database and no session state. A user clones it, installs the requirements and
runs a command that writes CSVs and PNGs to a local directory.

The repository confirms this rather than just asserting it. There is no
`Dockerfile`, no `docker-compose.yml`, no `cloudbuild.yaml`, no `app.yaml`, no
`vercel.json`, no `Procfile` and no serverless config of any kind. The only
environment variables the code reads are `BREAKTHROUGH_AXES_LOG`, a debug
flag, and `PROJID3_FIGDIR`, which redirects verifier figures. Nothing reads a
credential. The operator's Google Cloud projects have billing disabled.

So the cheapest hosting is none, and that is also the correct answer. The
options below exist for the two things someone might still reasonably want: a
public page showing the results, and, if it is ever really wanted, the fitter
as a service.

Current recurring cost of the repository as it stands: GitHub Actions minutes
for CI, and nothing else.

## Option A, recommended: no hosting, publish results as files

Keep the repository as the distribution channel. Readers clone it or browse
the figures on github.com. Cost zero, nothing to operate, nothing to break.

The one piece of ongoing spend is CI. One `ubuntu-latest` job per push and per
pull request, measured at **1 m 18 s** end to end on the first run of this
workflow: 31 s to install the requirements on a cold pip cache and 34 s for
`scripts/check.sh`, the rest checkout and Python setup. GitHub's Actions
minute allowance and its treatment of public repositories were **not read this
session**, so check
https://docs.github.com/billing before relying on a number. The `concurrency`
block in `.github/workflows/ci.yml` already cancels superseded runs on the
same branch, which is the main avoidable waste.

## Option B: a free static results page

If the project wants a browsable results site rather than a repository, the
generated figures are already static files, so this fits a free static host
with room to spare.

Sizing, measured on this head: 565 tracked PNGs, largest 3.26 MiB. A results
site would publish a subset of those, chiefly `src/img/generated/report/` and
`src/img/generated/sensitivity/`.

**Cloudflare Pages** fits with margin. Its limits are 20,000 files, 25 MiB per
asset and 500 builds per month
(https://developers.cloudflare.com/pages/platform/limits/). 565 files against
20,000, and 3.26 MiB against 25 MiB, so neither binds.

Steps:

1. Write a small `index.html` that links the figures you want to publish,
   alongside the Markdown write-ups rendered to HTML. There is no site
   generator in this repository today, so this is new work, not a config
   change.
2. In the Cloudflare dashboard, Workers and Pages, create a project and
   connect the GitHub repository.
3. Set the build output directory to whatever directory step 1 produces. Leave
   the build command empty if the HTML is committed.
4. Deploy. Every push to the default branch rebuilds, within the 500 builds a
   month.

**GitHub Pages** is the lazier option because the content is already on
GitHub, and `src/img/generated/` can be served directly from the default
branch with no build step. Its limits were **not read this session**, so
confirm published size and bandwidth caps at
https://docs.github.com/pages before committing to it.

**Hugging Face static Spaces** are free and would also work, though Gradio and
Docker Spaces need a paid plan
(https://huggingface.co/docs/hub/spaces-overview), so only the static flavour
is relevant.

The blocker to be honest about: none of these should serve the three
third-party journal PDFs or the lab data. See `CONTRIBUTING.md`.

## Option C: the fitter as a service, if it is ever wanted

Nobody has asked for this and nothing in the repository points at it. Costed
only so the number exists.

One fit of one run against all 24 models measured **61 s of wall clock** on
this machine (Python 3.13.9, SciPy 1.17.1, `--no-plots`). The arithmetic below
assumes one vCPU-second per wall-clock second, which was **not measured**; if
NumPy's BLAS threads, the real vCPU figure is higher and every estimate below
is optimistic.

**Vercel Hobby** would fit, barely. The 300 s function ceiling clears a 61 s
fit, 2 GB and 1 vCPU are enough, and Python 3.12 is supported. The binding
limit is 4 active CPU-hours a month, which is 240 CPU-minutes, so roughly
**240 fits a month** (https://vercel.com/docs/plans/hobby,
/docs/functions/limitations). Vercel's terms have historically restricted
Hobby to non-commercial use and that was not confirmed on the pages read, so
check the terms first. Exceeding the limits pauses the team for up to 30 days,
which is a harsh failure mode for a research tool.

**Cloud Run** on request-based billing has a larger free allowance: 180,000
vCPU-seconds and 360,000 GiB-seconds a month
(https://cloud.google.com/run/pricing). At 61 s a fit the vCPU allowance binds
first, giving roughly **2,950 fits a month** before any charge. At 512 MiB the
memory allowance would permit about 11,800, so memory is not the constraint,
assuming 512 MiB is enough; peak memory was **not measured**.

**Cloudflare Workers** does not fit. The free tier allows 10 ms of CPU per
request (https://developers.cloudflare.com/workers/platform/pricing/) against
a 61 s fit, four orders of magnitude short.

**Render's** free web service sleeps after 15 minutes idle and wakes in about
a minute (https://render.com/docs/free), which on top of a 61 s fit makes a
two minute wait for the first user. Acceptable for a demo, not for a tool.

## Option D: optimised Google Cloud, if Cloud Run is mandated

There is nothing in the repository to optimise, so this is a checklist for
whoever writes the service, not a diff.

- **`--min-instances=0`.** Idle minimum instances are billed at $0.0000025 per
  vCPU-second and per GiB-second. Arithmetic on the list price, not a bill:
  one idle 1 vCPU / 512 MiB instance is about $10 a month, and 2 vCPU / 2 GiB
  about $26, before the free tier. A batch fitter has no reason to pay for a
  warm instance.
- **Set `--max-instances`** to a small number, 2 or 3. The cost risk in a
  CPU-heavy endpoint is concurrent requests fanning out, not steady load.
- **Request-based billing**, not instance-based. The free allowance is smaller
  on paper (180,000 vCPU-seconds against 240,000) but you pay only while a
  request is in flight, which suits bursty manual use.
- **A slim image.** `python:3.13-slim` with a multi-stage build and a
  `.dockerignore` that excludes `src/img/`, `src/docs/`, `breakthrough_out/`
  and `tests/`. Those are most of the 422 MiB this repository tracks and none
  of it is needed at runtime. Only `src/solver/breakthrough_fit/` and the
  four runtime dependencies are.
- **An Artifact Registry cleanup policy.** The always-free Artifact Registry
  allowance is 0.5 GB
  (https://docs.cloud.google.com/free/docs/free-cloud-features), which a few
  SciPy-bearing images will exceed. Keep the most recent two or three tags.
- **Do not put the measured data in the image.** Have the caller upload a CSV.
  It keeps the image small and avoids publishing lab data by accident.

## Repository changes applied now

The brief asks for behaviour-preserving hosting wins applied to repository
config. Most do not apply, and saying so is more useful than inventing work:

| Win | Status |
|---|---|
| Smaller Dockerfile, multi-stage, slim base | No Dockerfile exists. Checklisted above instead. |
| `.dockerignore` | Same. |
| `--min-instances=0`, `--max-instances` cap | No Cloud Run service is defined anywhere in the repository. |
| Cache headers | Nothing serves HTTP. |
| Lazy imports | `main.py` already guards `tabulate` and `tqdm` behind try/except with working fallbacks. The four heavy imports are all on the hot path. |
| Remove unused dependencies | `requirements.txt` carries `jupyter`, `ipykernel` and `nbformat` for one notebook, and `python-docx`, `pillow` and `openpyxl` for the report tooling. None is needed by the fitter, so a CI-only requirements file would cut install time. **Not done:** `requirements.txt` has uncommitted operator edits and splitting it would conflict on their next pull. Left as an operator action. |
| Shrink the repository | Done, in the first commit of this branch. 519.1 MiB in 1,051 tracked files down to 422.2 MiB in 846, by untracking 95 MiB of figure backups that git history already holds, plus caches and build output. |

## Speed, and how to confirm each claim

Nothing below is a measured speedup. Each line names the measurement that
would settle it, because the only timing actually taken here is the 61 s for
one fit and the step timings inside `scripts/check.sh`.

- **The optimiser dominates a fit, not the plotting.** A `--no-plots` run
  measured 61 s, which is essentially the whole runtime, so figure rendering
  is not the cost. To confirm where the time goes: instrument `fit_all` with a
  per-model timer and print the ranked durations. The progress bar already
  hints that M02, M03, M18, M19 and M24 are the slow ones.
- **Fewer starts would be faster and might change the answer.** `ModelFitter`
  runs 10 starts at seed 42. To confirm it is safe to cut: run the same CSV at
  `n_starts` of 1, 3 and 10, and compare both wall clock and the AICc ranking.
  Only claim the speedup if the winning model and its AICc are unchanged
  across every committed run, not just one.
- **Models are independent and could run in parallel.** 24 independent fits
  on one core is the obvious waste. To confirm: wrap the `fit_all` loop in a
  `multiprocessing.Pool` and compare wall clock on the same run, then diff the
  results CSV byte for byte to prove determinism survived. If it does not, the
  parallel version is worthless here, because reproducibility is the point.
- **The check is eight times slower on this Windows machine than on CI, and
  that is the finding.** `scripts/check.sh` measured 4 m 55 s here against
  34 s on `ubuntu-latest`, on the same commit, with the gate numbers
  bit-identical across both (gate A 0.1679 %, gate B 0.020 %). So the
  verifiers are not inherently slow and there is nothing to optimise in them;
  something about SciPy or its BLAS in this local environment is. To confirm:
  run `python -c "import numpy; numpy.show_config()"` on both and compare the
  BLAS backend, then time one `solve_ivp` call on each. Fix the environment
  before touching the code. Reducing a grid resolution would be faster and
  would also weaken the gate, so measure the error bound alongside the time
  before changing anything.
