# Problem Playbook — Track A–F Empirical Profiles, Task Matrices, Assumptions & Innovation

Use this file in **Hours 0–6** (right after the human fills `turns_on` and `expected` in `reports/requirements.csv`) to match the mathematical architecture, data strategy, validation suite, and deliverable structure to the specific COMAP track and sub-problem type.

Every track profile below is synthesized from the Kit's **188-paper O-award corpus (2018–2026)** and a full-text audit of all **41 rebuilt 2026 Outstanding papers** across Tracks A–F (`reports/award_corpus_measurements.md`).

---

## 1. Empirical Track Benchmarks (188 O Papers, 2018–2026)

Medians from `reports/award_corpus_measurements.md` (see `award_patterns.md` for full distributions):

| Track | Domain | Corpus n (2026) | Counted pp | First model p. | Figs/pp | Tables | Words/pp | Summary nums |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** | Continuous / Physical | 31 (6) | 23.0 | 4.0 | 0.69 | 4.0 | 279 | 13.0 |
| **B** | Discrete / Engineering Systems | 24 (6) | 23.0 | 5.0 | 0.52 | 3.5 | 290 | 19.5 |
| **C** | Data Insights | 50 (19) | 24.0 | 5.0 | 0.64 | 5.0 | 279 | 16.0 |
| **D** | Operations Research / Networks | 28 (3) | 22.0 | 4.0 | 0.57 | 4.0 | 296 | 11.0 |
| **E** | Sustainability | 24 (3) | 23.0 | 5.0 | 0.47 | 4.0 | 285 | 17.5 |
| **F** | Policy / Socio-Technical | 25 (4) | 24.0 | 5.0 | 0.49 | 3.0 | 322 | 10.0 |

Notice the spread: **Track A and C** are the most figure-dense (`0.64–0.69` numbered figures/page), **Track B and E** pack the densest quantitative summaries (`17.5–19.5` numbers on Page 1), and **Track F** carries the highest prose density (`322` words/page) while still anchoring every policy prescription to explicit quantitative signals.

---

## 2. COMAP Track A–F Playbooks

### Track A — Continuous / Physical Modeling

- **Core winning paradigm:** Mechanistic continuous-time ODE/DAE/PDE modeling grounded in first-principles physics, paired with **1–3 memorable named physical mechanisms** threaded from Title/Summary through Model, Sensitivity, and Recommendations (e.g., *Tail Energy Trap / Voltage Cliff / Cold Double Punch*, *Functional Depletion / Thermodynamic Masking*, *Low-SOC Avalanche*, *Saddle-Node Voltage Collapse*).
- **Mathematical architectures that win:**
  - *Progressive modular ablation ladder* (M0 baseline → M1..Mk coupling one physical effect per rung) OR *coupled multi-physics state-space* (e.g., 4–6 ODE electro-thermal / 2RC / kinetic systems) with stiff solvers (`Radau`/`BDF`) justified by characteristic timescales.
  - Explicitly justify why you rejected both overly microscopic unidentifiable PDEs and black-box ML/PINNs, then prove your chosen model order via a **structural assumption ablation** (e.g., 2RC vs. Rint pulse error, linear vs. nonlinear state law).
  - Include a **Physical-Consistency Gate** before results: dimensional homogeneity, physical bounds, conservation checks, asymptotic/degenerate limits, and literature bounds on fitted physical constants.
- **Data & parameter grounding:** Zero invented constants. Pair open laboratory datasets or real telemetry with triangulated authoritative benchmarks (engineering datasheets, test suites). When scaling lab cells/specimens to target devices, write the explicit physics scaling law (e.g., $R \propto 1/k,\; C \propto k$) and disclose any geometry/shape-factor mismatch in Limitations.
- **Signature validation & stress tests:**
  - Hold-out trajectories or multi-device benchmark matrices reporting $R^2$, RMSE, and MAPE with CIs — **never hide $>10\%$ outliers**; split into High-Confidence vs. Low-Confidence regimes and diagnose the physical root cause of every failure region.
  - Run at least **two** of: (1) Morris → Sobol global variance decomposition separating intrinsic/uncontrollable variance from user-controllable variance; (2) **Dual-Regime Sensitivity** (normal vs. extreme condition proving a physical regime switch); (3) **Synergy/Interaction Heatmap**; (4) Stochastic usage Monte Carlo with VaR/CI envelopes; (5) **Explicit Assumptions Stress-Testing Table**.
  - Aim for one **"judge-stopper" analytical/phase-space artifact** (closed-form stability/bifurcation criterion, Safe Operation Area phase diagram, or intervention efficiency in physical units such as h/W).
- **Deliverables & recommendations:** Separate User-Level, System/OS/Operator-Level, and Cross-System Generalization (distinguishing invariant physical core from swappable load modules). Rank actions quantitatively by $S_T$ or marginal derivatives, include at least one **counter-intuitive / myth-busting rule**, and write Weaknesses as structured **Limitation / When It Matters / Mitigation** triplets plus explicit quantitative **Edge Cases**.
- **2023→2026 bar jump & rush traps:** Uncalibrated textbook ODEs + qualitative sensitivity ("from the figure it is robust") no longer clear O. Guard against missing unit-conversion factors (`3600` s/h), Summary claims missing from the body, and table-footer vs. row-error arithmetic drift.

### Track B — Discrete / Engineering Systems & Logistics

- **Core winning paradigm:** Multi-stage systems optimization coupled to real physical/engineering constraints, stochastic failure physics, and dynamic operational control. Even when zero dataset is shipped, top papers build a transparent, literature-backed engineering parameter pipeline.
- **Mathematical architectures that win:**
  - **Magnitude & Dominance Check before Model 1:** Open with a 1-equation back-of-the-envelope bound proving why naive single-mode or greedy heuristics fail.
  - **Interrogate hidden physics in the prompt:** Check conservation of energy/momentum, mass ratios, and capacity bottlenecks. Solve the prompt's baseline settings *first* for strict compliance, then—if a physical bottleneck exists—add a dedicated **Model Extension / Beyond-the-Prompt** section proposing the engineering fix.
  - **Defensible multi-objective selection:** Replace arbitrary `(0.5, 0.5)` linear sums with Pareto frontiers ($\varepsilon$-constraint, exact analytical frontier, or grid sweep) paired with **Minimax Regret**, **Convex Quadratic Normalized Pain Index**, **Shadow Price $dC/dT$**, or **Knee-Point / Feasibility Boundary** selection.
  - **Asymmetric / orthogonal risk physics:** Do not apply uniform noise to distinct subsystems. Match discrete destructive failures to Bernoulli / Negative Binomial / Beta-NB mixtures (capturing **cost tail risk / CVaR**) and continuous infrastructure downtime to CTMC / Poisson / Gamma / kinematic rescue models (capturing **schedule variance**), then re-optimize decisions under risk.
  - **Dynamic operational sub-tasks & environmental hysteresis:** Upgrade static arithmetic sub-tasks into dynamic inventory/survival control (MILP seasonal arbitrage, chance-constrained $P_{\text{alert}} \le 5\%$ buffers, graded rationing) and upgrade linear emission sums into residence-time ODE hysteresis, altitude/lifecycle multipliers, or closed-loop payback models—actively testing for counter-intuitive synergies (e.g., green caps lowering total cost).
- **Data & parameter grounding:** Mandatory **Parameter & Evidence Table** (`Symbol | Baseline | Sensitivity Range | Primary Source or First-Principles Derivation`) backed by empirical regressions (historical launch/cost/grid data), engineering datasheets, and order-of-magnitude literature cross-checks. Explicitly resolve prompt ambiguities as defended assumptions.
- **Signature validation & stress tests:** Sensitivity must discover and name at least **two structural phenomena** backed by 2D heatmaps or phase curves: *Knee Points*, *Capacity Walls* (invariance to one lever under a binding constraint), *Decoupling Points*, *Orthogonal Risk Pathways* ($\partial^2 T / \partial p \partial \lambda \approx 0$), *Survival Cliffs*, or *Technology-Switching Thresholds*.
- **Deliverables & rush traps:** Place a full-width **"Our Work"** roadmap on pp. 3–4; design the 1-page Executive Letter as a standalone decision brief with phased calendar milestones, over-provisioned safety margins (stepping back from cliffs), operational alert triggers, and an embedded executive trade-off table or phased callout boxes. Guard against placeholder strings (`team xxx`), decimal-shift typos (`8.15T` vs. `81.54T`), and duplicate captions.

### Track C — Data Insights & Statistical / Inverse Modeling

- **Core winning paradigm:** Forensic data auditing → principled statistical/inverse modeling with explicit uncertainty quantification → causal or hierarchical attribution → Pareto-justified mechanism/policy redesign.
- **Mathematical architectures that win:**
  - **Inverse problem over naive imputation:** Whenever key quantities are latent, censored, or unobserved, write the explicit **forward data-generating mechanism** (likelihood or feasibility polytope) and invert it via Bayesian state-space/SMC/MCMC, MaxEnt ecological inference, or differentiable soft-rank optimization—never invent a linear proxy formula.
  - **Baseline → Enhanced progression with anti-circularity guardrails:** Always compare against a simple baseline (e.g., uniform simplex or group-mean prior) and prove quantitative gain. Explicitly separate **internal feasibility consistency** from **true out-of-sample / pre-update predictive validation** (leave-one-period-out, leave-one-group-out, pre-update prior consistency, or external ground-truth calibration).
  - **Uncertainty quantification as a first-class deliverable:** Compute entity-period uncertainty (CI/HPD width, entropy, polytope width) and prove **structural heterogeneity** (e.g., boundary vs. safe cases, pool-size scaling, regime identifiability differences).
  - **Attribution beyond plain OLS:** Use **Linear Mixed Models (ICC/VPC)** for nested hierarchies, **Dual-Target Trees + TreeSHAP** or **SUR + Interactions** for competing stakeholder outcomes, and **DML (CATE), IV, or PSM** when selection bias or endogeneity threatens causal claims.
  - **Pareto mechanism redesign + adversarial stress test:** Define non-circular metrics for competing objectives (e.g., Fairness vs. Excitement), sweep parameters to locate the Pareto knee, test both famous controversies and unfairly penalized high-performers (Type I vs. Type II errors), and stress-test against extreme/adversarial shocks (e.g., 10× ballot stuffing).
- **Data & parameter grounding:** Run a **Forensic Data Audit before Equation (1)**: reshape wide-to-long, separate structural zeros from true missingness, catalogue anomalous events (withdrawals, missing rounds, multi-event rounds, finales), flag raw CSV typos and ceiling/inflation drift, and enforce **strict anti-lookahead alignment** on any external data (Google Trends, viewership, market indices).
- **Deliverables & rush traps:** Write the 1–2 page Producer/Executive Memo with zero equation clutter, crisp visual packaging (header/callout box), punchy executive translation, concrete **operational/UX hooks** (phased multi-season rollout, live graphic/dashboard, pairing/allocation playbook), and candid structural weaknesses (Lucas critique / behavioral adaptation under rule changes, unobserved confounders). Guard against entity copy-paste typos across case studies and duplicate headings in the AI report.

### Track D — Operations Research / Network Science

- **Core winning paradigm:** Couple real-world **empirical estimation** (econometrics, valuation, spatial/demand modeling) directly into a **formal OR/network decision engine** anchored on a sharp **structural nonlinearity or binding constraint** (tax apron cliff, relegation cliff, binding stadium/network capacity, eligibility threshold, bipartite slot cap).
- **Mathematical architectures that win:**
  - **Structural nonlinearity as protagonist:** Reject linear AHP/TOPSIS weighted sums. Identify the binding kink, cliff, or capacity constraint in Section 1 and build the math around it.
  - **Two valid winning archetypes:** (1) *Visual systems engineering* (bilevel optimization, two-stage stochastic programming with recourse, maximum-weight bipartite matching ILP, spatial potential fields — 9–13 figures), OR (2) *Sparse-visual analytical clarity* (as few as 3 figures, winning via an **exact closed-form Kuhn–Tucker / break-even theorem** that cleanly exposes regime boundaries). Never over-engineer when exact KKT/LP/DP structure exists.
  - **Counter-intuitive, economically defensible decisions:** O winners consistently overturn naive "buy more / maximize output" intuition (e.g., strategic retrenchment saving $164M, loaning a backup as tail-risk insurance rather than buying a star, prioritizing traffic/equity leverage over raw payroll).
- **Data & parameter grounding:** Anchor at least one intermediate output against an observed market price or accounting figure (e.g., real ticket price, tax bill error ~3%). When public proxies limit identification (weak empirical fit $\rho \approx 0.11$), disclose the fit honestly and write the **Proprietary-Data Upgrade Equation** the decision-maker can run on internal records.
- **Signature validation & stress tests:** Run at least two of: (1) **Parameter-to-Regime Phase Boundary** (capacity-binding table or sigmoid tipping curve); (2) **Strategy Dominance Sweep** across preference weights; (3) **Temporal / Shock-Timing Stress Test** showing how *when* a shock hits flips the optimal policy; (4) **Exact Break-Even Threshold Derivation**. Always report explicit **Delta vs. Status Quo / Naive Strategy**.
- **Deliverables & rush traps:** Use decision-native OR visuals (4-quadrant portfolio scatters, split efficiency bars, spatial potential contours, capacity-capped Sankey flows, swimlane governance flowcharts, crisis decision trees). Address the 1-page Executive Letter to the named decision-makers with dated action triggers and dollar-quantified payoffs. Guard strictly against **substring-join data bugs** (e.g., matching `"Seth Curry"` to `"Stephen Curry"` or plotting `"Team Totals"` as an entity) and figure-vs-prose numeric drift.

### Track E — Sustainability

- **Core winning paradigm:** **First-principles coupled physics/ecology/economics** over full temporal cycles (e.g., 8,760 hourly steps/year) — **zero** reliance on arbitrary AHP / Entropy-Weight / TOPSIS sustainability indices.
- **Mathematical architectures that win:**
  - Couple **dynamic environmental forcing** (hourly solar kinematics, weather/TMY, hydrological/ecological inflows, IPCC CMIP6 projections) with **system state dynamics** (RC thermal-mass ODEs, radiative/optical/glare physics, fluid/ventilation balance) and **real engineering & human-factors constraints** (structural floor live-load limit, glare/comfort bounds, CAPEX/OPEX payback).
  - **Pareto optimization without arbitrary weights:** Use NSGA-II or swept differentiable scalarization + Pareto filtering; if climate/policy weights are used, anchor them explicitly to measurable bioclimatic indices (e.g., HDD/CDD ratio).
  - **Regime inversion & mathematical generalization:** Test real proxy locations across contrasting climates, include **same-latitude contrasting pairs** (hot-dry vs. hot-humid; continental vs. oceanic) and a **wrong-climate negative control** (proving applying Site A's design to Site B actively backfires), and distill **closed-form climate scaling laws** ($R^2 > 0.95$) or structural sensitivity hierarchies rather than stopping at isolated case tables.
- **Data & parameter grounding:** Ground in authoritative open environmental/climate repositories (ASHRAE, EnergyPlus/TMY, NOAA/NASA POWER, IPCC CMIP6, EIA). Run a mandatory **economic/energy unit-and-order-of-magnitude sanity table** (commercial electricity ~$0.10–0.15/kWh, carbon intensity ~0.4 kg CO$_2$/kWh, realistic EUI) so a decimal error never distorts payback by 20×.
- **Signature validation & stress tests:** Benchmark against physical/simulation standards or published ranges, test future climate morphing (RCP/SSP scenarios) with explicit **resilience metrics** ($\zeta = \partial Q / \partial \Delta T$, uncertainty fan charts), and run Monte Carlo Spearman rank sensitivity (e.g., 250+ samples) separating promoter vs. inhibitor directions from magnitude.
- **Deliverables & rush traps:** Pair spatiotemporal 2D heatmaps (Day-of-Year × Hour-of-Day on identical before/after colorbars), global climate maps with cross-section schematics, and thermal-buffering time series with a 1–2 page phased executive memo/letter (Pilot → Scale → Institutionalize + embedded Cost–Benefit table). Cover *every* prompt sub-question quantitatively in the body (do not relegate one sub-task to prose in the Letter), and run an automated cross-section check to kill Summary–Body–Conclusion–Memo drift and leftover template labels in diagrams.

### Track F — Policy / Socio-Technical Governance

- **Core winning paradigm:** **Kill the "Policy Essay Trap."** Reframe open-ended socio-technical prompts into an **auditable decision-signal pipeline**: `Empirical Sub-Unit Inputs → Dynamic Quantitative Model → Named Decision Signals → Signal-to-Policy Traceability Table → Enforceable Governance Blueprint`.
- **Mathematical architectures that win:**
  - **Two winning archetypes:** (1) *Unified Generalizable Engine* (one transferable mathematical core parameterized per sector — automatically answering generalization), OR (2) *Domain-Native Bespoke Mechanism Suite* (distinct physical/cognitive/market bottleneck equations per sector unified upstairs by a conservation/reallocation matrix).
  - **Decompose below the aggregate unit:** Never assign 1–10 scores to whole jobs, countries, or institutions. Decompose into sub-units (e.g., O\*NET task inventories via NLP/TF-IDF + dual-rater rubrics, or sector-specific reliability/bottleneck/Pareto equations).
  - **Justify case/entity selection objectively (or contrast strategically):** Either run a transparent mini-selection model (e.g., multi-criteria screening + Entropy-TOPSIS with $\pm 20\%$ stability proof) OR pick high-contrast, non-cliché entities backed by real institutional catalogs (exact course codes, credit counts, accreditation rules).
  - **Bake "beyond-primary-objective" tensions directly into the math:** Do not mention ethics, energy, water, attribution, safety, or equity only in Discussion prose. Encode them as explicit barrier terms, carrying-capacity limits, or penalty equations inside the objective/dynamics.
  - **Pair disruption policies with absorption & governance teeth:** Include adoption/reform lags, zero-sum resource/quota swaps ($\sum \Delta Q_i = 0$), adjacent absorption/bridging pathways, and concrete compliance rules (disclosure, verification, budget caps, grading/audit enforcement).
- **Data & parameter grounding:** Even with zero shipped data, ground in authoritative public databases (O\*NET, BLS OOH/OEWS, UNESCO, OECD, WEF, EIA, official institutional catalogs) and explicitly label ordinal/relative proxies as such (see `model_semantic_audit.md`).
- **Signature validation & stress tests:** Because policy futures lack ground-truth labels, deploy **Tripartite Validation**: (1) Asymptotic/theoretical consistency (no-intervention & saturation limits + named economic/systems theorems); (2) Historical analog or macro-report triangulation; (3) **Counterfactual + Rebound + Stakeholder-Reweighting Suite** — simulate (a) Organic baseline, (b) Naive/Extreme policy counterfactual (e.g., outright ban proving exogenous pressures still hit), (c) Rebound/unintended consequences (Jevons paradox, automation-bias skill atrophy, pipeline erosion), and (d) Stakeholder preference reweighting showing how priority knobs shift optimal levers without rewriting the model.
- **Deliverables & rush traps:** Use a **"Baseline Practice vs. Our Framework"** comparison diagram, 2D strategic quadrant matrices, analytical frontier scatters, counterfactual trajectory panels, and a **Signal-to-Decision Traceability Matrix**. Guard strictly against formula-sign vs. prose direction flips, plotted endpoints drifting from Summary numbers, missing-glyph boxes (`□□`), garbled text in AI-assisted diagram templates, and copy-pasted COMAP sample AI-report prompts.

---

## 3. Per-Subproblem Task Classification & Applicability

Regardless of Track A–F, classify each numbered sub-problem by what mathematical operation it actually demands, then check hard applicability preconditions before committing to a model family:

| Sub-problem task | Core output | Preferred families (check preconditions first) | Hard preconditions & common traps |
| --- | --- | --- | --- |
| **Optimization / Allocation** | Decision vector $x^*$, frontier, shadow price | LP / MILP / Convex NLP / Bilevel / Two-Stage SP / Dynamic Programming / NSGA-II | Prove convexity/separability/monotonicity *before* reaching for GA/PSO. Check exact DP for ordered 1D partitioning (never k-means). Always check feasibility & active constraints. |
| **Evaluation / Ranking / MCDA** | Interpretable score, tier, or portfolio choice | Coupled physical/economic index; Entropy-TOPSIS / CRITIC / DEA / PCA (only when justified) | AHP requires $\le 9$ criteria and $\text{CR} < 0.1$. Drop AHP/EWM completely if a mechanistic conservation/cost equation exists (especially Track D/E). Never double-count collinear indicators; verify construct validity (`model_semantic_audit.md`). |
| **Forecasting / Time Series** | Point trajectory + calibrated PI/CI | State-space/Kalman, Mixed-Effects/Panel, ARIMA/SARIMAX, Mechanistic growth/diffusion, Regularized ML + TimeSeriesSplit | ARIMA requires $\ge 30$ observations and verified stationarity (ADF). Grey GM(1,1) is valid *only* for short, positive, near-monotone series. Never shuffle time series; screen strong contemporaneous predictors first (`modeling_methods.md` Audit 1). |
| **Mechanistic / Dynamical** | Coupled state trajectories, phase boundaries, stability | ODE/DAE/PDE systems, Compartment/RC/Control-volume models, CTMC/Discrete-event simulation | Units and conservation laws mandatory; stiff systems require `Radau`/`BDF`; step-size convergence ($<1\%$ change on halving) and limiting-case checks mandatory. |
| **Inference / Causal / Clustering** | Latent estimates + UQ, causal effects, natural groups | Bayesian MCMC/SMC, MaxEnt inverse, LMM (ICC/VPC), DML/IV/PSM, Hierarchical clustering / GMM | Repeated entity measurements require LMM/FE, never pooled OLS. Imbalanced classes require PR-AUC/F1, never raw accuracy. Separate internal feasibility from out-of-sample validation. |

---

### Choose the challenge before fitting

Start with the decision that could change. Freeze a simpler alternative, the input snapshot, paired evaluation units, an operational tolerance and the rule for reversing a recommendation. Record rejected rungs and the reason in `reports/model_ladder.csv` under `note`. Twelve sourced designs are in the generated project's `MCM_Workflow_Automation_Kit/docs/robustness.md`. Choose by subtask, even when the contest letter differs.

| When the subtask involves | Minimum paired check | Go further when the result changes action |
| --- | --- | --- |
| A/E mechanisms or time dynamics | Check units, a boundary and a refined step. Vary a physical parameter, then remove one mechanism on the same trajectory. | Compare an analytic limit or independent integrator. Locate a threshold only inside a tested bracket. |
| B/D constrained plans | Tighten the binding resource. Delete a constraint or replace the controller and put the solution back through the original constraints. | Report unmet demand, smallest feasible integer repair and cost under interruption. |
| C prediction or inverse inference | Freeze the information horizon. Compare with the no-feature baseline on later groups. For inverse problems give two feasible explanations or a uniqueness argument. | Shuffle a proxy within eligible groups, vary inclusion rules and quantify partial identification. |
| D/F interventions or ranking | Test a simpler competing explanation. Vary weights, then remove one policy mechanism while preserving the inputs. | Check regret across stakeholders and a group excluded from fitting. State who should defer action. |

A useful result can be an unchanged choice, an infeasible plan or a discarded mechanism. Report the observed range and the strongest remaining counterexample. A single successful fit cannot establish a unique explanation.

## 4. Five-Category Assumption Completeness Checklist

Draft assumptions against five explicit categories so none are redundant boilerplate and none silently delete the core problem:

1. **Problem-Fidelity Assumptions:** Resolve ambiguities in the prompt (e.g., whether a stated capacity is per unit or system-wide; whether a payload figure is net or gross) and fix the baseline operating envelope.
2. **Simplifying / Structural Assumptions:** Justify reduced dimensionality, lumped states, smooth approximations, or omitted second-order couplings — each stating *what is omitted* and *why its magnitude is bounded*.
3. **Stationarity / Regime Assumptions:** Declare what is held constant over the horizon (e.g., static 2050 technology vs. Wright's Law learning curve; fixed institutional rules / Lucas critique boundary).
4. **Parameter-Origin Assumptions:** State how unmeasured or proxy parameters are calibrated, scaled, or bounded (mapped to L0–L3 in `modeling_methods.md`).
5. **Non-Interference / Boundary Assumptions:** Declare exogeneity, spatial/temporal independence, or closed-system boundaries (e.g., neglecting correlated regional shocks or inter-room gradients) — and revisit these exact items in Sensitivity and Weaknesses.

**The Over-Idealization Test:** For every major assumption, ask: *"If we remove this assumption, what is left of the problem — or did this assumption assume away the very trade-off the prompt asked us to solve?"* If an assumption eliminates the problem's core difficulty (e.g., assuming zero uncertainty in a risk question or linear additivity where a cliff defines the system), **reject or relax it** and test it explicitly in an assumption-ablation table.

---

## 5. Five-Tier Innovation Ladder & Deletion Test

Do not claim "novelty" in prose. Earn originality credit on one or more concrete tiers:

| Tier | Innovation mechanism | What makes it credible |
| --- | --- | --- |
| **Tier 1 — Controlled Multi-Model Comparison** | Benchmark a naive baseline against 2+ genuinely distinct model families on the same out-of-sample or counterfactual criterion | Recorded in `reports/model_ladder.csv`; simpler model wins if complex one adds no verified gain |
| **Tier 2 — Adaptive / Regime-Dependent Parameterization** | Replace static constants with data-driven or state-dependent laws (e.g., temperature-coupled Arrhenius resistance, HDD/CDD bioclimatic scaling, dynamic survival weights) | Parameterized from mechanism or data (L2–L3), not arbitrary curve shapes |
| **Tier 3 — Benchmarked Solver / Analytical Upgrade** | Exploit structural math (closed-form KKT, exact DP, differentiable soft-rank, preconditioned Langevin SDE, rolling MILP) and prove speedup or optimality gap vs. standard solver | Runtime, convergence, or optimality gap reported explicitly against baseline |
| **Tier 4 — Role-Separated Hybrid Fusion** | Couple distinct models where each owns a non-overlapping role (e.g., econometric/inverse estimator feeding a stochastic OR engine; physics ODE feeding Pareto multi-objective design) | Each module has its own validation metric; ablation proves removing either module degrades performance |
| **Tier 5 — Mechanism-Justified Cross-Domain / Beyond-Prompt Breakthrough** | Identify a structural physical/economic mechanism hidden in the system (e.g., mid-tether velocity-matched release, saddle-node bifurcation threshold, same-latitude climate inversion law) | Solves the prompt baseline *first*, then demonstrates the breakthrough with conservation/theorem proof and quantified payoff |

**The Deletion Test:** Read your "Innovation / Strengths" bullet list and ask: *"If we delete this claim, does a single equation, parameter, figure, or decision number in the paper change?"* If nothing changes, it is rhetoric — cut it or implement the mechanism in code.

Related: `competition_operations.md` (first-hour `turns_on`/`expected` and model ladder), `modeling_methods.md` (anti-error & L0–L3 audits), `model_semantic_audit.md` (construct validity), `chart_types.md` (track-aligned chart selection).
