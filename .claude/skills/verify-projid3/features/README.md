# ProjID3 features

Five user-facing capabilities. Each file says what the feature covers, how a
user reaches it, how to drive it, and what bites.

| Feature | File | Driveable here |
|---|---|---|
| Fit a breakthrough curve against 24 models | `fitting.md` | yes |
| Derive column performance metrics | `performance-metrics.md` | yes |
| Verify the mechanistic model's closed-form limits | `mechanistic-verification.md` | yes |
| Sensitivity analysis and write-up checking | `sensitivity.md` | partly |
| Insert results into the Final Report .docx | `report-tooling.md` | no |

The first three are the product. The last two are the research workflow built
on top of it, and they are where the sharp edges live.

Driving order matters when you are checking a change end to end: fitting
first, because everything downstream reads the results CSVs it writes.
