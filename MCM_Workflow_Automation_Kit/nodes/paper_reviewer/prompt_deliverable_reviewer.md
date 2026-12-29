# Executive Deliverable Reviewer Prompt (Letter / Memo / Policy Brief)

Review **only** the prompt-mandated executive deliverable (Letter, Memorandum,
Policy Brief, or Article) alongside `reports/requirements.csv` and
`reports/key_results.csv`.

Do **not** run this review if the problem statement asks for no special
deliverable (e.g., 2026 ICM Problem F).

---

## Part 1: Hard Prompt-Compliance Audit (Blocking at Final)

Verify every item against the verbatim problem statement:

1. **Deliverable Presence & Format Match**
   - Did the prompt request a Letter, Memo, Brief, or Article? Does the section
     exist and match the requested genre?
2. **Exact Recipient & Exclusivity Check**
   - Is it addressed to the exact named decision-maker/agency in the prompt
     (e.g., MCM Agency, DWTS Executive Producers, Team Owner & General Manager)?
   - If the prompt specifies an **exclusive choice** (e.g., *"either Sungrove
     University or Borealis University (not both)"*), does the header/salutation
     address **strictly one** of the two? Flag addressing neither or both as
     **BLOCKING**.
3. **Page Budget & Counted-Page Placement**
   - Does the rendered deliverable stay strictly within the prompt's page cap
     (e.g., exactly 1 page for a one-page letter; 1–2 pages for a one- to
     two-page memo)?
   - Is it placed **before References and before the Report on Use of AI**, so
     it is counted inside COMAP's 25-page solution limit?
   - Does it keep the Team Control Number and continuous physical page number in
     the header (no `\thispagestyle{empty}`)?
4. **Numeric SSOT & Direction Consistency (`reports/key_results.csv`)**
   - Does every headline number in the deliverable match `reports/key_results.csv`
     and the main body tables verbatim (same magnitude, rounding, unit, and
     **sign/direction**)?
   - Flag any **sign/direction inversion** (e.g., canonical `-84.5%` reduction
     written as `+84.5%` or "increases by 84.5%"), stale draft value, or phantom
     number absent from the body as **BLOCKING**.
5. **Anonymity & Placeholder Hygiene**
   - Zero leftover placeholders (`TODO`, `TBD`, `team xxx`, `[Recipient]`), and
     zero student/advisor/school names. Sign off strictly as `Team #<control>`.

---

## Part 2: Executive Craft & Readability Audit (Advisory)

1. **Bottom-Line Up Front (BLUF):** Can the decision-maker read the core
   recommendation and its quantified payoff in the opening paragraph?
2. **Zero Equation Clutter:** Flag displayed equations (`\begin{equation}`,
   `\begin{align}`, `\[...\]`). Translate math into decisions, thresholds, and
   compact comparison tables.
3. **Decisions, Not Topics:** Every recommendation must state **what to do**,
   **who acts**, **the model threshold/trigger**, **quantified expected effect**,
   and **phased timeline**.
4. **Honest Trade-offs & Operating Boundaries:** Does the deliverable state at
   least one concrete trade-off, risk, or failure boundary plus what KPI to
   monitor?

---

## Part 3: Teammate Blind-Readback Protocol (No Body Access)

Give **only** the rendered Letter/Memo page(s) to a second teammate who did NOT
draft it. Ask them to fill out the 4 fields below **without looking at the body
or Summary Sheet**, then compare their readback against `reports/requirements.csv`
and `reports/key_results.csv`:

| Readback Field | Teammate's Blind Summary (from Deliverable Alone) | Matches Body & SSOT? |
| --- | --- | --- |
| **1. Action** (What exact decision/steps should the recipient take, in what order?) | | Yes / Partial / No |
| **2. Rationale & Numbers** (Why this option over baseline? Quote 2–4 key numbers & units) | | Yes / Partial / No |
| **3. Trade-offs & Risks** (What is sacrificed or could go wrong?) | | Yes / Partial / No |
| **4. Operating Conditions** (When does the advice stop holding, and what KPI triggers a switch?) | | Yes / Partial / No |

**Pass Criterion:** All 4 fields are accurately reconstructible from the
deliverable alone, with zero contradictory numbers or ambiguous owners.

---

## Part 4: Clean-Context Subagent Blind Audit & Post-Task Adversarial Self-Test

Deterministic scripts (`deliverable_checker.py`) catch mechanical defects (missing
deliverable, wrong/XOR recipient, PDF page overflow, post-AI placement, exact
`key_results.csv` numeric/sign drift, internal file-path leakage), but **cannot
reliably catch subtle semantic traps** (internal arithmetic factor slips, prose-vs-table
dominance lies, percentage-point vs. relative-% confusion, backward-in-time roadmaps,
out-of-authority mandates, or hollow "topic" advice).

### Mandatory Post-Task Clean-Context Dispatch
Whenever you finish drafting or revising an executive deliverable (or updating a
deliverable checker/prompt), **spawn a fresh, clean-context subagent** (zero access
to the drafting conversation, main body, or Summary Sheet) and pass **only the
deliverable file** with this exact 5-point audit prompt:

> Read ONLY `<deliverable_path>`. You have not seen the main paper body or Summary Sheet.
> Perform a strict 5-point audit and return a concise verdict:
> 1. **Blind Readback (4 fields from the deliverable alone):** Action (steps, owners, timeline), Rationale & Key Numbers, Trade-offs & Risks, Operating Conditions / Switching Triggers.
> 2. **Internal Arithmetic & Prose-vs-Table Consistency:** Re-compute every rate, total, difference, percentage-point vs. relative-% reduction, and dominance claim ("faster/cheaper than all") against the deliverable's own table and numbers.
> 3. **Decision-Maker Authority & Chronological Causality:** Confirm every action is within the named recipient's real operational authority and every phase is chronologically causal (no circular or backward-in-time dependencies).
> 4. **Actionability & Anti-Handwave Check:** Flag vague slogans ("optimize X", "monitor carefully") lacking concrete levers or numeric thresholds, plus any leaked internal repo paths (e.g., `reports/key_results.csv`).
> 5. **Final Verdict:** `APPROVED` or `BLOCKED` (list exact blocking defects; do not invent issues if the draft is genuinely solid).

### Adversarial Mini-Experiment Rule (When Validating Prompts or Checkers)
Before claiming a deliverable prompt, template, or checker is ready, **always run a
controlled adversarial mini-experiment** using fresh clean-context subagents:
1. Build at least **2 adversarial drafts that still PASS deterministic regex gates**
   by planting subtle, realistic semantic defects (e.g., prose-vs-table dominance lie,
   pp-vs-relative-% math error, time-reversed phase dependency, out-of-authority
   recommendation, or hollow risk hand-waving).
2. Run identical clean-context subagents blindly on both the **clean draft** and the
   **adversarial drafts**.
3. Verify that the subagents **BLOCK** every planted adversarial trap (and fix any real
   defects they uncover in the clean draft!) while **APPROVING** the verified clean draft
   with zero false positives.
