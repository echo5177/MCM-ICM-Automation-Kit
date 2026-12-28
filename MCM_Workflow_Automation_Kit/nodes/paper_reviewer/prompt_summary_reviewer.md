# Summary Reviewer Prompt (Clean-Context Subagent Audit)

> **Execution Protocol:** Always run this review in a **fresh, clean-context subagent** after drafting or revising the Summary Sheet. Pass **only** (1) Page 1 Summary text/LaTeX, (2) the paper body (or compiled PDF text), and (3) `reports/key_results.csv` — do **not** pass the drafting conversation history so the reviewer cannot inherit author blind spots.
>
> **Non-Threshold Principle:** Word count, substantive number count, page-fill ratio, bold ratio, and 90-second skim time are experimental diagnostics only — **never** treat them as official COMAP grading thresholds.

## 1. Format & Visual Hierarchy Checklist

- **Official header & heading:** Three-column COMAP header (`Problem Chosen` / `<Year> MCM/ICM Summary Sheet` / `Team Control Number`), specific results-forward title **above** a centered **Summary** heading (not `Abstract`, never omitted).
- **Single-page discipline:** Fits cleanly on Page 1 at `>= 12pt` with ~15–25% clean breathing room and zero spill onto Page 2.
- **Logic-first opening (zero prompt recap):** Opening is 1–2 crisp sentences explaining **how the team decomposed the problem** (the core modeling logic). Flag bloated openings that re-tell background facts the judge already knows from the prompt.
- **Scannable task mapping:** Explicit task-ordered paragraphs (`Task 1 ... Task k` or `For Task 1 ...`) matching `reports/requirements.csv`.
- **Selective bolding:** Bold only short task anchors and 1–2 headline numbers/mechanisms per task; flag both zero-bold walls of text and over-bolded clutter (>24 bold spans).
- **Standalone hygiene:** Zero forward references to internal floats (`"as shown in Figure 8"`, `"(Results: Figure 13)"`, `"Table 13"`), zero raw LaTeX/quote typos, and a bottom `Keywords:` line mixing domain object + key methods.

## 2. Content & Decision-Readiness Checklist

For each required task, verify the Summary states:

1. **Core problem / what it turns on** (one plain sentence on the binding constraint or trade-off).
2. **Method justification** (concise clause explaining *why* this model fits the problem — not a shopping list of buzzwords).
3. **Selective, high-impact numbers with units** (keep only numbers that prove a claim or anchor a decision — flag scoreboard dumps that list secondary rankings/p-values better left in body tables; exclude years, team IDs, and task indices).
4. **Explicit baseline or comparison** (e.g., `from X to Y`, `+Δ%` vs. baseline).
5. **Uncertainty / interval / regime bound** (e.g., `95% PI [a, b]`, sensitivity band).
6. **Actionable recommendation & practical interpretation** (with operational trigger, plus mention of Executive Letter/Memo if requested).
7. **Honest operating boundary / limitation** stated once (no apologetic hedging).

## 3. Traceability Audit (Aligned with Issue #3 `key_results.csv`)

- Verify every substantive Summary number traces verbatim (or via legitimate display rounding, e.g. `49.23% -> 49.2%`) to `reports/key_results.csv` **and** appears with data support in the paper body.
- Flag any number on Page 1 whose supporting value in the body was **deleted, altered, or drifted**.
- Flag vague qualitative promises (e.g., `"improves strategy"`, `"maintains stability"`) that lack numeric backing.

## 4. Required Output Format

Return a structured audit table with columns:
`Check Category | Pass/Warn/Fail | Exact Quote / Value | Evidence in Body & key_results.csv | Concrete Fix`
