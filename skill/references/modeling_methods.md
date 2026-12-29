# Modeling Methods — Anti-Error, Audit Ladders, Statistical Reporting & Robustness

A defensive and audit-driven checklist for Hours 6–64. This is **not** a model-selection mandate — choose the mathematical structure from the problem (`problem_playbook.md`), then apply this reference to prevent silent bugs, prove provenance, enforce honest statistical reporting, and design sensitivity/robustness studies that can actually overturn weak choices.

---

## 1. Core Modeling Discipline

- **Re-verify the problem source:** PDF copy errors in formulas, sub/superscripts, units, and constants silently corrupt every downstream model. Log all statement constants in `reports/param_ledger.csv`.
- **Map each sub-problem explicitly:** State its inputs, outputs, decision variable or inference target, objective metric, binding constraints, and dependencies.
- **Tie every assumption to an equation:** Assumptions must be necessary, justified, and referenced where used (see the 5-category checklist and Over-Idealization Test in `problem_playbook.md`).
- **Mechanism outranks fit:** Physical, operational, and economic constraints override a higher $R^2$. Never delete a core nonlinearity for solver convenience.
- **Check responsiveness:** If adding a constraint, shock, or policy lever in a later task barely moves the output, audit base assumptions — something is likely miswired or non-binding.

---

## 2. Coding Pitfalls (Verify Before Trusting Any Output)

- **`scipy.optimize.minimize` only minimizes:** To maximize, negate the objective and restore the positive sign before writing results.
- **`scipy` inequality sign (`fun(x) >= 0`):** Write `C - x >= 0` for `x <= C` and test boundary points explicitly.
- **Never trust `result.success` alone:** Re-substitute `x*` into every constraint and log each constraint's value, bound, slack, and active status.
- **Discrete / integer feasibility:** Continuous relaxations rounded blindly often violate constraints. Re-check feasibility after rounding or use an explicit MILP solver / repair heuristic.
- **Zero data leakage:** Split first (chronologically for time series — never shuffle), fit scalers/encoders on train only, transform validation/test, and never tune hyperparameters on the test set.
- **Reproducible stochastic runs:** Fix explicit seeds (`random_state=42`, never `None`), run $\ge 5$ independent seeds (or $\ge 10,000$ trials for Monte Carlo), report mean + spread/CI, and cross-check heuristics against an exact small-scale solution whenever possible.
- **Unit & symbol lock:** Units and symbols in code must match `Notation` and `param_ledger.csv` verbatim (guard against missing `3600` s/h, `1000` kg/t, or `%`-vs-decimal conversions).

---

## 3. Anti-Error by Model Family (Traps Only)

- **Evaluation / MCDA (AHP / Entropy / TOPSIS / CRITIC / Fuzzy):** Unify indicator direction first (benefit vs. cost); weights sum to 1. AHP requires $\le 9$ criteria and $\text{CR} < 0.1$. Entropy correctly gives weight `0` to a constant column. TOPSIS needs $\ge 2$ alternatives and standardization; closeness $C = D^-/(D^+ + D^-)$ is not a 0–100 score. Check collinearity (PCA/VIF) to prevent double-counting. Prefer weighted-average fuzzy operators over max-min. Skip MCDA altogether when a mechanistic physics/economic equation exists (Tracks D/E).
- **Forecasting / Time Series / Regression:** Chronological splits only. ARIMA requires verified stationarity (ADF) and $\ge 30$ points; choose $p, q$ via ACF/PACF and AIC/BIC. Grey GM(1,1) suits only short, positive, near-monotone series. Regression: check VIF ($>10$ flags collinearity), residual normality, homoscedasticity, and autocorrelation; declare extrapolation risk and clip to physical bounds.
- **Optimization:** Feasibility precedes optimality. Normalize or generate a Pareto frontier for multi-objective problems — never add raw different-unit objectives. Heuristics (GA/SA/PSO) never prove global optimality without multi-start stability or exact comparison. Routing (TSP/VRP) requires subtour elimination (MTZ/lazy constraints) and capacity/time-window verification.
- **Differential Equations / Dynamics / Simulation:** Every state variable carries explicit units, ICs, and BCs. Use stiff integrators (`solve_ivp(method='Radau'|'BDF')`) when characteristic timescales differ by orders of magnitude. Verify conserved quantities (mass, energy, $S+I+R=N$) and step-size convergence (halving $\Delta t$ changes key outputs by $<1\%$). Markov chains require row-stochastic matrices; steady-state claims require irreducibility and aperiodicity.
- **Graphs / Networks:** State directed vs. undirected. Dijkstra forbids negative edges (use Bellman–Ford). Max-flow enforces flow conservation at interior nodes and non-negative capacities (undirected edges split into opposing arcs). Avoid $O(V^3)$ Floyd–Warshall for $V > 1000$.
- **Statistics / Causal / ML:** Use three-way splits or nested CV (`TimeSeriesSplit` for temporal data, grouped CV for panels/entities). Imbalanced classes require PR-AUC / F1, not raw accuracy. Prefer TreeSHAP over biased impurity-based `feature_importances_`. Use LMM (ICC/VPC) for nested groups and DML/IV/PSM when selection bias threatens causal claims.

---

## 4. Two Maturity Ladders (Provenance & Audit Depth)

Score every critical parameter and verification step against these explicit ladders (ported from the CUMCM Kit post-mortem):

### Parameter Provenance Ladder (L0–L3)
- **L0 — Assumed with sensitivity:** Chosen by domain plausibility or convenience; **must** carry an explicit sensitivity range and justification.
- **L1 — Estimated from residuals / fit:** Fitted empirically to data or literature regressions with reported fit uncertainty.
- **L2 — Identified from data structure:** Isolated by experimental/data design (e.g., technical replicates separating measurement vs. biological variance, panel fixed effects, hierarchical ICC, or exact inverse polytope bounds).
- **L3 — Derived from mechanism & falsifiably tested:** Computed from conservation laws, physical equations, or first principles and cross-checked against independent literature or held-out measurements.

### Audit Depth Ladder (L1–L3)
- **L1 — Empirical contrast:** Comparing error metrics across candidate models or baselines on held-out data.
- **L2 — Structural decomposition:** Decomposing pooled behavior to expose hidden bias (e.g., within-entity vs. between-entity slopes exposing selection bias; separating intrinsic vs. controllable variance via Sobol; separating cost tail risk vs. schedule variance).
- **L3 — Falsifiable mechanistic signature:** Deriving a non-trivial signed prediction, phase transition, or negative control from the mechanism (e.g., wrong-climate backfire, regime-flip under cold temperature, shock-timing strategy reversal) and testing it explicitly.

---

## 5. Audit Actions That Can Overturn Your Own Choice

A check that can only confirm the current plan is not an audit. Every action below is **explicitly empowered to overturn an already-built model**:

### A. Alignment & Problem-Structure Audits (CUMCM 2026 Post-Mortem)
1. **Screen predictors for every forecasted quantity:** Correlate the target against every variable known at decision time and benchmark against two naive baselines out of sample (grouped mean + simple regression). Any decision-relevant predictor with $|r| > 0.8$ discovered in a diagnostic *must* be re-evaluated for the model, even late in the contest.
2. **Find and name planted structure:** Contest datasets often encode day-type classes, cross-file identities, or era shifts. Name every discovered structure explicitly (*"Fridays and Saturdays form one class"*) — judges will not infer it.
3. **Treat prompt-stated values as the reference baseline:** Solve with the exact initial states and constants given in the prompt first; place any improved alternative in a comparison or extension section.
4. **Eliminate implicit future data:** In rolling or pre-event decisions, any statistic computed over the full evaluation window (full-year mean, retrospective "typical day", post-broadcast external search volume) is future leakage. Restrict strictly to prior history or validate on a held-out window.
5. **Convert asymmetric penalties into explicit quantiles:** When shortfall costs $c_u$ extra and surplus costs $c_o$, optimal provisioning sits near the newsvendor critical ratio $c_u / (c_u + c_o)$. State the ratio explicitly and report realized coverage.
6. **Report full reliability distributions for every contrasted strategy:** Never compare strategies only by totals; report bad-period share, worst-case tail (CVaR/VaR), and cross-seed spread for *every* task.
7. **Audit what each decision variable is legally/physically allowed to do:** Verify constraints never permit an unstated shortcut (e.g., emergency purchases recharging storage when forbidden).
8. **Sanity-check every headline table via an independent identity:** Recompute one physical/accounting identity directly from printed table columns ($P = V \cdot I$, mass/energy balance, row sums, unit electricity cost).
9. **Ablate the main component downward:** Run the model *without* its most elaborate component and log both rungs in `reports/model_ladder.csv`. Keep complexity only when it wins.

### B. Generative & 2026-O Empirical Audits
10. **Measure before choosing:** Compute ICC (justifying LMM vs. OLS), VIF (collinearity), class imbalance, and stationarity *before* selecting the model family — let diagnostics dictate architecture.
11. **Audit label/target contamination & anti-circularity:** Separate *internal feasibility* (satisfying constraints in-sample) from *true out-of-sample / pre-update predictive validation* (leave-one-period-out, pre-update prior fidelity, or external ground-truth checks). Check for censoring, truncation, and survivorship bias.
12. **Prove structural properties before heavy solvers:** Check convexity, concavity, monotonicity, or separability first — exploiting closed-form KKT, exact DP, or LP relaxation often beats black-box metaheuristics and exposes exact regime boundaries.
13. **Use an exact ceiling to validate the true lever:** If an exact optimal solution on a sub-problem improves the objective by $<1\%$, pivot effort to the structural lever that actually moves the needle.
14. **Dual realization of ambiguous prompt terms:** When a prompt phrase admits two reasonable mathematical definitions (e.g., TLI vs. surface payload; smooth vs. threshold penalty), implement both and report how conclusions shift.
15. **Run a Physical-Consistency Gate before reporting results:** Check dimensional homogeneity, boundary/asymptotic limits ($x \to 0$, saturation, no-intervention limit), and conservation laws before generating downstream figures.
16. **Diagnose failure regions & report modest/unfavorable results honestly:** Never conceal $>10\%$ error pockets or weak empirical fits ($\rho \approx 0.11$). Split High-Confidence vs. Low-Confidence regimes, explain the physical/data root cause, and retain rejected routes concisely in `model_ladder.csv`.
17. **Embed audit nodes and real rework loops in the workflow diagram:** Show validation and diagnostic branches visually in Figure 1 so judges see self-correction built into the architecture.
18. **Freeze stochastic and external steps with hashes:** Pin seeds, save intermediate CSV/JSON outputs, and record file hashes in `data_source_manifest.csv` so every figure and table compiles deterministically.

---

## 6. Statistical Reporting Completeness

Before reporting a gain, emit `reports/experiment_protocol.json` as described in `MCM_Workflow_Automation_Kit/docs/experiment_protocol.md`. Use identical evaluation keys and weights, units, scoring rules and pool policies. For each forecast fold record when training labels, calibration data, features and postprocessing inputs were actually available. Use past folds for stacking. Hide future labels and perturb their values to check prediction invariance.

A CI on a mean cannot be used as a PI on one future case. When searching over breaks or models, rerun the complete search under the null and compare the same aggregate. Define the eligible family before screening. Report effect size, uncertainty and the identification limit. For ODEs check each term, initial and boundary conditions, and the decision under step halving. For integer programs verify both integrality and original constraints after export. See `reports/experiment_validity_2025c.md` for the replay and its limitations.

Every statistical claim in prose, tables, or captions must satisfy all four rules:

1. **Hypothesis tests:** Name the exact test (e.g., paired Wilcoxon signed-rank, Welch's $t$, Mann–Whitney $U$, ADF, Hausman), test statistic, sample size $n$, $p$-value, and explicit null hypothesis $H_0$.
2. **Correlations:** Always specify **Pearson $r$** (linear) vs. **Spearman $\rho$** (monotone/rank) vs. **Kendall $\tau$** — never write an unlabeled "correlation = 0.72."
3. **Error bars & uncertainty bands:** Always label whether spread represents **SD**, **SEM** ($\text{SD}/\sqrt{n}$), **IQR**, **95% CI** (parameter/mean uncertainty), or **95% PI** (individual forecast uncertainty).
4. **Error & comparison metrics:** Report at least **two complementary error metrics** (e.g., RMSE + MAE or MAPE + $R^2$) alongside **percentage improvement over the Rung-0 baseline** and exact perturbation magnitudes for every sensitivity number.

---

## 7. Sensitivity, Error Propagation & Four Robustness Tracks

Sensitivity analysis is mandatory and must go far beyond *"we varied $\pm 10\%$ and the model is robust."*

### Separate Two Distinct Analyses
- **Parameter sensitivity:** How model outputs respond to structured perturbations of input/policy parameters (e.g., $\pm 5\%, \pm 10\%, \pm 20\%$, Sobol $S_1/S_T$, or continuous 1D/2D sweeps). Report dimensionless **elasticity** $S = (\Delta \text{Out} / \text{Out}) / (\Delta \text{In} / \text{In})$: as a rule of thumb, $|\Delta \text{Out}| < 5\%$ under $\pm 10\%$ perturbation indicates local stability, while $>15\%$ flags a high-leverage parameter demanding closer calibration or active monitoring.
- **Measurement-error propagation:** How input data noise (sensor error, survey variance, proxy uncertainty) propagates into output confidence intervals via analytical Taylor/Delta-method propagation or Monte Carlo draws.

### Four Concrete Robustness Tracks (Include $\ge 2$ Appropriate to Your Track)
1. **Cross-algorithm / structural ablation agreement:** Compare qualitative conclusions across alternative solvers or model orders (e.g., 2RC vs. Rint; Bayesian MCMC vs. MaxEnt; linear vs. nonlinear link).
2. **Subsample / bootstrap resampling:** Re-estimate on repeated subsamples (e.g., 80% × 50 folds, Leave-One-Period-Out, or bootstrap 95% CIs) to verify rank/policy stability.
3. **Extreme, dual-regime & adversarial stress testing:** Test physical extremes (e.g., $-10^\circ$C vs. $25^\circ$C), wrong-climate negative controls, temporal shock-timing shifts, or adversarial shocks ($10\times$ ballot stuffing / $2\times$ failure rate) to locate **knee points, capacity walls, survival cliffs, or regime flips**.
4. **Constraint-interval & stakeholder-preference perturbation:** Sweep budget/capacity bounds or multi-objective preference weights to map **strategy-dominance regions** and show how priority shifts smoothly change policy levers.

**Mandatory closing rule:** Every sensitivity subsection must **end in a consequence or operating boundary** — explain *why* sensitivity is large or small mechanistically, and state what a practitioner must buffer, cap, or monitor as a result.

---

## 8. Writing Anti-Error Checklist

- Never leak internal worklog phrasing, script names (`.py`/`.m`), JSON paths, solver-option strings (`method="highs"`), or millisecond runtimes into paper prose (`paper_hygiene_checker` flags these).
- Every numeric claim must trace directly to a verified artifact (`results_manifest.json` / `param_ledger.csv` / `model_ladder.csv`). Never re-round or re-estimate in prose.
- Define every symbol at first use, introduce and interpret every figure/table in prose, tie every assumption to its equation, and verify every reference exists.

Related: `problem_playbook.md` (Track A–F architectures & task preconditions), `competition_operations.md` (official COMAP rules & model ladder), `model_semantic_audit.md` (construct validity), `data_standards.md` (data auditing & parameter tables).
