# Model Semantic Audit — Does the Math Mean What You Say It Means?

`modeling_methods.md` catches errors *inside* the math: sign flips, constraint direction, leakage, infeasible rounding, and unit mismatches. This reference covers the failure it cannot see — **math that runs cleanly, converges, and still measures the wrong thing.**

This is the highest-value review a judge performs and the one deterministic checkers cannot do for you. A model can be dimensionally consistent, numerically converged, and conceptually meaningless.

---

## 1. The Case That Motivates This File

A real award-winning MCM paper (2023 Problem B, team `2316192`) set its AHP pairwise comparison weights for *Biodiversity*, *Environmental Quality*, *Economic Benefit*, and *Difficulty of Implementation* by counting **Google Scholar search hits** — *"Biodiversity"* returned ~47.7M results, *"Environmental Quality"* ~13.1M, and the ratio set the criteria weights.

Search-hit counts measure publication volume, phrase breadth, and indexing scope — **not** how much a criterion should matter to a conservation decision. The arithmetic was fine; the construct was invalid. Never assume this defect gets caught for you.

---

## 2. Pre-Modeling Construct Disentanglement

Before writing Equation (1), check whether a single word in the prompt actually hides **two distinct mechanisms** that behave oppositely under intervention:

- **Performance vs. Popularity** (Track C: judge skill vs. fan charisma/media pull — confounding them makes rule evaluation circular);
- **Automation Capability vs. Human-Value Need** (Track F: high AI capability does not imply job elimination if human oversight/authenticity remains indispensable);
- **Substitution vs. Augmentation / Infrastructure Pull** (Track F: technological progress simultaneously displaces routine tasks and expands elastic demand or upstream labor);
- **Expected Cost vs. Tail Risk / Schedule Variance** (Track B/D: destructive discrete failures drive financial CVaR while continuous downtime drives schedule slip);
- **Internal Feasibility vs. Out-of-Sample Predictive Accuracy** (Track C: satisfying elimination inequalities in-sample is an identity, not predictive validation).

If a concept splits cleanly into two orthogonal mechanisms, represent them as separate variables or paired diagnostic axes rather than collapsing them into one opaque score.

---

## 3. The 8-Item Construct-Validity Audit

Run this on every index, weight, score, utility, or composite quantity that stands in for a real-world concept (pairs directly with `nodes/paper_reviewer/prompt_construct_validity.md`):

1. **Construct validity.** Does this number represent the concept it is named after? Read aloud: *"X is a valid measure of Y because..."* If the real reason is *"it was available"*, declare it as a limitation rather than pretending it measures Y.
2. **Proxy validity.** What empirical or mechanistic evidence links proxy to target? Cite a source, validate on real data, or label it explicitly as an ordinal/relative proxy with sensitivity attached. Search volume, social media mentions, and raw word frequency are weak proxies for importance, quality, or priority (and often conflate scandal with positive support).
3. **Causal direction.** Does the model treat correlation as causation? If a recommendation proposes intervening on $X$ to move $Y$, justify why the relationship survives intervention (accounting for confounders, selection bias, and the Lucas critique / behavioral adaptation).
4. **Functional form & sign check.** Why *this* exact equation ($\sin\alpha$, exponential decay, logistic curve, softplus)? State its mechanistic meaning, verify that **every derivative's sign matches the prose claim** (even 2026 O papers occasionally flipped a sign in a dynamic reweighting formula so it moved opposite to the text!), and test at least one alternative form to prove conclusions are not artifacts of a convenient curve.
5. **Monotonicity & boundary behavior.** Push every input to its extremes ($0$, $\infty$, feasibility limits). Does the output stay finite, respect physical bounds, and move in the direction reality demands? Report limiting behavior explicitly.
6. **Scale & commensurability.** Quantities added, averaged, or weighted must share scale and units. Normalize explicitly before combining — never add raw dollars, tons, hours, and dimensionless ratios.
7. **Threshold provenance.** Every classification cut, tier boundary, or quadrant split (`high/medium/low`, `0.5` crosshairs, `VQI >= 0.75`) requires provenance: data-driven (quantile, changepoint, Pareto knee), engineering/policy standard, or an explicitly labeled modeling choice with boundary-distance sensitivity.
8. **Robustness to a reasonable alternative.** Swap the proxy or functional form for a defensible alternative and re-run. If the qualitative policy flips, the finding belongs to your modeling choice rather than the data — disclose that prominently.

---

## 4. Prose & Visual Domain Semantics

Verify that your narrative framing and visuals do not contradict the math:

- **Named mechanisms match equations:** Coined memorable names (*Voltage Cliff*, *Waste Zone*, *Survival Cliff*, *Green Cost Paradox*) earn high originality marks *only* when anchored to an exact mathematical threshold or sign result.
- **No semantic smuggling in charts:** Never interpret radar polygon area as a composite score (area depends on axis order); never draw one regression line across visibly separated clusters; never present an illustrative AI-rendered concept image as empirical evidence.

---

## 5. How to Report Audit Outcomes

Every construct that fails an item above receives one of three treatments:

1. **Fix it** (replace with a defensible mechanistic or data-backed measure);
2. **Promote it to an explicit assumption** in *Assumptions and Justifications*, referenced where used, paired with a sensitivity test quantifying how far conclusions can move; or
3. **State it as a specific limitation** naming the exact validity threat and directional bias.

Silence is the only unacceptable option. Judges reward candor about an imperfect proxy far more than they penalize having one; they penalize disguising a weak proxy as a ground-truth measurement.

Related: `modeling_methods.md` (mechanical error checklist & L0–L3 audits), `judge_rubric.md` (how Construct Validity maps into `modeling_quality` and `data_evidence` scores).
