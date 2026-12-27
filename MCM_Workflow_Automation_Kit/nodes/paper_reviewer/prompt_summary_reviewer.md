# Summary Reviewer Prompt

Review only the Summary Sheet (Page 1), cross-checking every quantitative claim against `reports/key_results.csv` and the paper body.

> **Non-Threshold Principle:** Word count, substantive number count, page-fill ratio, bold ratio, and 90-second skim time are experimental diagnostics only — **never** treat them as official COMAP grading thresholds.

## 1. Format & Visual Hierarchy Checklist

- **Official header & heading:** Three-column COMAP header (`Problem Chosen` / `<Year> MCM/ICM Summary Sheet` / `Team Control Number`), specific results-forward title **above** a centered **Summary** heading (not `Abstract`, never omitted).
- **Single-page discipline:** Fits cleanly on Page 1 at `>= 12pt` with ~15–25% clean breathing room and zero spill onto Page 2.
- **Scannable task mapping:** Opening 2–3 sentence problem framing, followed by explicit task-ordered paragraphs (`Task 1 ... Task k` or `For Task 1 ...`) matching `reports/requirements.csv`.
- **Selective bolding:** Bold only short task anchors and 1–2 headline numbers/mechanisms per task; flag both zero-bold walls of text and over-bolded clutter (>24 bold spans).
- **Standalone hygiene:** Zero forward references to internal floats (`"as shown in Figure 8"`, `"Table 13"`), zero raw LaTeX/quote typos, and a bottom `Keywords:` line mixing domain object + key methods.

## 2. Content & Decision-Readiness Checklist

For each required task, verify the Summary states:

1. **Core problem / what it turns on** (one plain sentence on the binding constraint or trade-off).
2. **Method justification** (concise clause explaining *why* this model fits the problem — not a shopping list of buzzwords).
3. **Quantified conclusion with units** (excluding years, team control numbers, and task indices).
4. **Explicit baseline or comparison** (e.g., `from X to Y`, `+Δ%` vs. baseline).
5. **Uncertainty / interval / regime bound** (e.g., `95% PI [a, b]`, `p`-value, sensitivity band).
6. **Actionable recommendation & practical interpretation** (with operational trigger, plus mention of Executive Letter/Memo if requested).
7. **Honest operating boundary / limitation** stated once (no apologetic hedging).

## 3. Traceability Audit (Aligned with Issue #3 `key_results.csv`)

- Verify every substantive Summary number traces verbatim (or via declared precision rounding) to `reports/key_results.csv` **and** appears with data support in the paper body.
- Flag any number present on Page 1 whose supporting table/figure/prose in the body was deleted, altered, or left out.
- Flag vague qualitative promises (e.g., `"improves fairness"`, `"maintains stability"`) that lack numeric backing.
