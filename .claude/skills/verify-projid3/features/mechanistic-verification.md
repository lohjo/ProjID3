# Verify the mechanistic model's closed-form limits

## Sub-features

- Gate A: a linear advection-diffusion solve against the analytic erfc
  solution, asserting L² error under 1 %.
- Gate B: Rankine-Hugoniot adsorption shock speed against the numerical front
  speed, plus a first-moment check on stoichiometric time.
- Travelling-wave profile against the exact implicit solution from the
  derivation's part D.8.
- A mass-balance drift check across the whole integration.
- A non-isothermal Toth demonstration, adiabatic and with a wall heat transfer
  coefficient.
- The psi-quadrature consistency proofs: start-up deficit, sup-norm bounds
  against the PDE, and a two-front plateau bound.
- A reproduction of Danilov et al. 2019 figure 1, and a three-way isothermal
  Langmuir comparison.

## How to get to it (user POV)

A reader of `src/docs/mechanistic-model.md` wants to know the derivation is
not just algebra on a page. Each verifier re-derives the paper's claims
numerically and prints the measured error next to the stated bound, so the
document and the code check each other.

## Driving it

Both run inside `scripts/check.sh`. To run them alone:

```bash
PROJID3_FIGDIR=/tmp/figs-mech python src/solver/mechanistic_verify.py
PROJID3_FIGDIR=/tmp/figs-psi  python src/solver/psi_quadrature_verify.py
python src/solver/psi_quadrature_proof_checks.py
```

Measured on a clean head, Python 3.13.9 with SciPy 1.17.1:

| Check | Value | Bound | Wall clock |
|---|---|---|---|
| Gate A, L² error at N = 4000 | 0.1679 % | under 1 % | 69 s total |
| Gate B, front speed | `v_RH` 2.7028e-04 vs `v_num` 2.7034e-04 m/s, 0.020 % | within 10 % | |
| First moment vs `t_st` | 777.0 s vs 777.0 s, 0.000 % | | |
| Mass-balance drift | 4.63e-05 relative | | |
| Travelling wave, RMS profile deviation | 0.296 % | | |
| Psi-quadrature vs PDE, sup norm | 0.0061 | | 75 s |
| Psi-quadrature proofs | `ALL CHECKS DONE` | | |
| Danilov reproduction and Langmuir comparison | exit 0 | | 35 s |

All three exit 0.

## Gotchas

- **They overwrite committed figures unless you redirect them.**
  `mechanistic_verify.py` writes four PNGs into
  `src/img/generated/mechanistic/` and `psi_quadrature_verify.py` writes three
  into `src/img/generated/psi_quadrature/`. Matplotlib does not reproduce
  byte-identical output, so a plain run leaves seven modified files in
  `git status`. Set `PROJID3_FIGDIR` when verifying.
  `psi_quadrature_proof_checks.py` writes nothing and is safe to run bare.
- **Gate C is not here.** The Stampi-Bombelli 2024 benchmark at 400 ppm is
  asserted by no script in the repository. The Toth parameters it needs are
  marked `??` in `AGENTS.md` as deliberate unknowns, so it cannot be
  implemented without a real value from the lab.
- **The psi-quadrature feedback mode reports `t_BT = 0`, and that is the
  finding, not a bug.** The quasi-steady-solid energy shortcut has no bed
  thermal capacitance, so it suppresses the equilibrium loading and leaks feed
  through a clean bed. The script prints this conclusion. Do not "fix" it.
- **The solver scaffold and the live derivation disagree on temperature.** The
  scaffold carries two temperatures, `T_g` and `T_s`; the derivation uses a
  pseudo-homogeneous single-temperature balance. `AGENTS.md` flags this as an
  open reconciliation. Neither verifier resolves it.
- **These are slow locally but not on CI.** 179 s for the three together on
  this Windows machine, against 34 s for the whole check on `ubuntu-latest`,
  same commit, gate numbers bit-identical. Suspect the local SciPy or BLAS
  build rather than the scripts. Run the unit tests alone during a tight loop
  and the full check before pushing.
- **`pde_mol.py` is a scaffold and is not runnable.** It is excluded from the
  verifiers on purpose. Only the compile step touches it.
