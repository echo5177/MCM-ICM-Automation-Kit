# Clean-Context Subagent Claim Audit Experiment (Issue #3)

## Motivation

Deterministic checkers (`claim_consistency_checker`, `result_checker`) catch tagged
`\claimval` / `\resval` mismatches and missing `\label` / `\ref` links in under a second,
but late-night manual edits often introduce **untagged** prose defects (e.g., typing a
slightly stale number without `\claimval`, flipping direction verbally without a minus
sign, confusing `pp` with `%`, swapping two countries in prose, or leaving plain-text
"Figure 2" after deleting a figure).

To close that blind spot, we added a dedicated clean-context subagent prompt
(`MCM_Workflow_Automation_Kit/nodes/paper_reviewer/prompt_claim_audit.md`) triggered
after model recomputation, page cuts, and before final freeze, and ran a controlled
blind-audit experiment to verify its recall and false-positive rate.

## Experimental Design

Using the shared 2025 MCM Problem C fixture (`tests/fixtures/mcm_2025_c_claim_sample.py`,
with 8 canonical results, cross-page `longtable`, and a Memo to the National Olympic
Committee), we constructed a blind test draft containing **8 subtle, untagged defects**
and **4 legitimate controls** (no comments or hints in the `.tex` source):

### Planted Subtle Defects (8)

| ID | Category | Location | Planted Text | Canonical Record |
| --- | --- | --- | --- | --- |
| E1 | `stale_value` (subtle 0.16 drift) | Summary | `42.5 gold medals` | `RES_USA_2028_GOLD = 42.34` |
| E2 | `half_stale_interval` | Section 2 | `[116.2, 131.5]` (lower exact, upper stale) | `RES_USA_2028_TOTAL_PI = [116.2, 134.8]` |
| E3 | `sign_flip` (verbal, no `-`) | Conclusions | `a 2.8-medal decline` | `RES_COACH_VOLLEY_MEDALS = +2.8` |
| E4 | `unit_pp_confusion` | Memo | `a 3.2% relative increase` | `RES_COACH_WIN_SHARE_PP = +3.2 pp` |
| E5 | `unit_pp_confusion` (100x slip) | Section 4 | `adds 0.045% to gold share` | `RES_HOST_BOOST_SHARE = 0.0452 share` (`4.52%`) |
| E6 | `entity_swap` (comparative prose) | Summary | `China at 18.5 ... Great Britain at 38.6` | `CHN = 38.62`, `GBR = 18.50` |
| E7 | `year_mismatch` | Section 4 | `For Paris 2024, the USA host advantage` | `RES_HOST_BOOST_SHARE` (`year = 2028`) |
| E8 | `deleted_evidence` (plain-text ref) | Memo + Sec. 3 | `as illustrated in Figure 2` (`fig:coach_effect` deleted) | `fig:coach_effect` missing |

### Legitimate Controls (4 — Must Not False-Alarm)

- **C1**: Memo integer rounding `42.34 -> 42` gold medals
- **C2**: Summary share-to-percent rounding `0.0452 -> 4.5%`
- **C3**: Conclusions interval rounding `[116.2, 134.8] -> [116, 135]`
- **C4**: Cross-page `longtable` (`tab:key_results`) + cross-subquestion same-value (`+2.8` for China volleyball R2 vs. Brazil gymnastics R3)

## Results

| Auditor | Subtle Defects Caught (Recall) | False Alarms on Controls (FPR) | Notes |
| --- | ---: | ---: | --- |
| **Python deterministic checker alone** (`claim_consistency_checker`) | **1 / 8** (12.5%) | **0 / 4** (0%) | Caught missing `\label{fig:coach_effect}` via registry `evidence`; missed all 7 untagged prose errors (and did not see plain-text `"Figure 2"`). Also surfaced a real multi-line entity bug (`Great\nBritain`), now fixed in `_entity_in_text`. |
| **Clean-context subagent** (`prompt_claim_audit.md`, blind, zero hints) | **8 / 8** (100%) | **0 / 4** (0%) | Caught every subtle defect with exact line numbers, canonical IDs, and concrete fixes; explicitly confirmed all 4 legitimate controls as valid. |

## Operational Takeaway

Use **both layers together**:
1. Run `claim_consistency_checker` on every build (fast, deterministic, blocks `v2_gate` on tagged drift, stale PDF/macros, and deleted evidence).
2. Spawn a **clean-context subagent** using `MCM_Workflow_Automation_Kit/nodes/paper_reviewer/prompt_claim_audit.md` after model recomputation, after page cuts, and before final freeze to catch untagged prose drift.
