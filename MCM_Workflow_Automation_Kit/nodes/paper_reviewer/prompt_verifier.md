# Independent reproduction

Start fresh with the problem, the PDF, offline inputs, code and ledgers. Do not request the author's rationale, reader map, judge notes, prior scores or award. Read code before running anything. Recalculate a central result from primitive inputs with a separate formula. Compare units, cohorts, forecast issue time and actual data availability at every stage, including calibration and normalization. Vary a future label or remove suspect information and explain whether the decision survives. Check at least one negative control or limiting case. Reconcile displayed numbers, rounding and final advice. Report evidence with page and input/line, severity, fix, and an independent recheck. Label missing artifacts unverified rather than declaring a numerical defect.

## What to verify

1. **Result traceability and re-derivation.** For each headline number in the
   Summary and Results, find its source artifact and confirm the paper's value
   matches (no re-rounding or re-estimating at writing time). Spot-check at least
   the top results by re-computing them from the stated inputs/equations.
2. **Objective and constraint sign bugs.** If optimization is used: is the
   objective maximized/minimized in the right direction (`scipy.optimize.minimize`
   only minimizes)? Are inequality constraints `fun(x) >= 0` written in the right
   direction (upper bounds are the usual culprit)? Was the solution re-substituted
   into every constraint with slack/active status reported?
3. **Feasibility and integrality.** Is there a feasible solution at all? Were
   integer/0-1/count variables re-validated after rounding, not left at the
   continuous relaxation?
4. **Data leakage and validation honesty.** Split before fit; scaler/encoder fit
   on train only; time series never shuffled. Is validation out-of-sample and
   meaningful, or only internal consistency dressed up as validation?
5. **Model-family traps.** Apply the relevant block of `modeling_methods.md`
   (evaluation: indicator direction, CR < 0.1, closeness not a 0-100 score;
   dynamics: units, conserved quantities, step-size convergence, stiff solvers;
   graph: negative edges, flow conservation; stats/ML: right metric for imbalance,
   TimeSeriesSplit). Name the specific trap you checked.
6. **Units and physical plausibility.** Units in code match the report; results
   respect physical/business bounds; limiting cases behave (extremes, zero, large).
7. **Sensitivity actually performed.** Not merely claimed. Confirm key parameters
   were perturbed (e.g. +/-10%, +/-20%) and the objective/prediction movement is
   reported with consequences, not a single sentence.

## How to report — specify the fix, do not just flag it

For every gap, do not stop at "missing sensitivity analysis" or "validation is
weak." **Specify the exact analysis to generate** so the writer can produce it
without another round-trip:

- which parameters to perturb and by how much, and which output to record;
- which baseline or ablation to add and what comparison table it feeds;
- which constraint to re-substitute and print;
- which limiting case to run and what the expected behavior is.

Return, in priority order:

- **BLOCKING** — a wrong number, a sign/constraint/feasibility bug, leakage, or a
  claimed-but-absent analysis. Each with the concrete re-derivation or the exact
  supplementary analysis to run.
- **WARNING** — plausible but unverified, or thin sensitivity/validation.
- **CONFIRMED** — checks you actively re-derived and that held (say what you
  re-computed, so the confirmation is auditable).

Feed the outcome into the judge rubric's `modeling_quality`, `data_evidence`, and
`results_interpretation` scores. A paper with an unresolved BLOCKING verifier
finding cannot score >= 4 on those categories.
