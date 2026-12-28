#!/usr/bin/env bash
# Every check this repository has, in ascending cost order. Runs on Linux CI
# and on Windows under Git Bash. Measured at 34 s on Linux CI and 4 m 55 s on
# a Windows machine, same commit, identical results; most of the local time is
# in the two numerical verifiers.
#
#   bash scripts/check.sh
#
# Needs the packages in requirements.txt and nothing else. No network, no
# secrets, no Word, no GPU.

set -u

cd "$(dirname "$0")/.."

# Probe by running, not by existence: Windows ships a python3 shim on PATH that
# exists, exits 0 and only prints an advert for the Microsoft Store.
PY=""
for candidate in python3 python py; do
    if [ "$("$candidate" -c 'import sys; print(sys.version_info[0])' 2>/dev/null)" = "3" ]; then
        PY="$candidate"
        break
    fi
done
if [ -z "$PY" ]; then
    echo "!!! no working Python 3 on PATH. Install Python 3.10+ and pip install -r requirements.txt." >&2
    exit 1
fi
printf 'python: %s (%s)\n' "$PY" "$("$PY" -c 'import sys; print(sys.version.split()[0])')"

# The two figure-writing verifiers would otherwise overwrite committed PNGs and
# leave the working tree dirty. Send them somewhere disposable instead.
FIGTMP="$(mktemp -d 2>/dev/null || echo "${TMPDIR:-/tmp}/projid3-figs.$$")"
mkdir -p "$FIGTMP"
trap 'rm -rf "$FIGTMP"' EXIT

failed=0

run() {
    local name="$1" fix="$2"; shift 2
    printf '\n=== %s\n' "$name"
    if "$@"; then
        printf 'ok: %s\n' "$name"
    else
        printf '!!! %s FAILED. %s\n' "$name" "$fix"
        failed=1
    fi
}

run "compile" \
    "A source file has a syntax error. The traceback above names the file and line." \
    "$PY" -m compileall -q src tests

run "unit tests" \
    "The statistics, unit conversions, performance metrics or model registry changed behaviour. Fix the code, or change the test if the new behaviour is intended and documented." \
    "$PY" -m unittest discover -s tests

run "sensitivity doc numbers" \
    "A number in src/docs/sensitivity-analysis.md no longer matches src/docs/sensitivity_anova_tables.xlsx. Rerun src/solver/sensitivity_anova.py, then update the prose to match the workbook." \
    "$PY" src/docs/verify_sensitivity_doc.py

run "psi-quadrature proofs" \
    "A closed-form claim in src/docs/psi-quadrature-consistency-proof.md no longer holds numerically. The failing bound is printed above." \
    "$PY" src/solver/psi_quadrature_proof_checks.py

run "mechanistic model gates A and B" \
    "A validation gate in src/docs/mechanistic-model.md regressed: gate A is L2 error < 1%, gate B is Rankine-Hugoniot front speed within 10%. The measured values are printed above." \
    env PROJID3_FIGDIR="$FIGTMP/mechanistic" "$PY" src/solver/mechanistic_verify.py

run "psi-quadrature vs mechanistic model" \
    "The travelling-wave comparison in src/solver/psi_quadrature_verify.py changed. Compare the printed RMS deviations against src/docs/psi-quadrature-consistency-proof.md." \
    env PROJID3_FIGDIR="$FIGTMP/psi_quadrature" "$PY" src/solver/psi_quadrature_verify.py

if [ "$failed" -eq 0 ]; then
    printf '\nall checks passed\n'
else
    printf '\nsome checks failed\n'
fi
exit "$failed"
