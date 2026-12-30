# Judge-Style Review — Problem [X] ([short title])

Read MCM_Workflow_Automation_Kit/nodes/paper_reviewer/README.md. Freeze the problem map before showing the paper. Collect four separate passes in independent_review.json. Recheck every serious finding on the current PDF and obtain a teammate ruling for disputes before approving. Keep previous IDs. The gate checks records, not the honesty of the reviewers.

PAPER_SHA256: <sha256 of the paper PDF you reviewed; judge_review_gate_report.md prints it>
EVIDENCE_SHA256: <sha256 of independent_review.json after the rechecks>
RELEASE: BLOCKED

SCORE format_presentation: 0
SCORE problem_fit: 0
SCORE modeling_quality: 0
SCORE data_evidence: 0
SCORE results_interpretation: 0
SCORE originality_insight: 0

## Justification
- **Format & presentation (?).** [Official template? Title-first summary? Full pages, no
  half-empty pages (verified by contact sheet)? Captions below + width-limited? Page count?]
- **Problem fit (?).** [Are all required tasks answered, plus sensible extensions?]
- **Modeling quality (?).** [Is the model physically/mathematically grounded and derived?]
- **Data & evidence (?).** [Real/cited data; calibration; out-of-sample validation; cross-checks.]
- **Results & interpretation (?).** [Headline numbers prominent and traceable; figures carry argument.]
- **Originality & insight (?).** [A reframing or insight beyond the obvious approach.]

## Residual risks (disclosed, not blocking)
- [Honest caveats.]

## Verdict
[When ready: set every SCORE to its real value (>= 4 to pass) and RELEASE: APPROVED.]
