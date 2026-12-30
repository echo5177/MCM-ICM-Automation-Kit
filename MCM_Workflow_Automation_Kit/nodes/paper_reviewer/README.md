# 四轮独立盲审

一次评审只看一份冻结稿。整合人保管真实标签、原稿、原始输入和每轮回执。把每轮允许看的材料复制到独立目录，用没有继承写稿对话的上下文，禁止回读作者解释、历史分数、答题清单、奖项或其他轮次结论。清理 PDF 元数据、书签及队号时，保留页码和图表。校准用匿名副本，正式发布再对上传原件复核。

| 轮次 | 交给审查者 | 先独立写下 |
| --- | --- | --- |
| reader · [读题](prompt_problem_reader.md) | 原题及题给附件，在看论文之前 | 每问的对象、单位、时点、交付和反证条件，区分要求与偏好 |
| judge · [评委](prompt_harsh_judge.md) | 原题附件、PDF | 逐问定位、首页决策、可见证据、实际渲染与六维 0–5 整数评分 |
| verifier · [复算](prompt_verifier.md) | 原题、PDF、输入版本、代码、台账 | 从原始行另算关键量，检查可用时间和量纲，给可复现的反例 |
| challenger · [反方](prompt_challenger.md) | 原题、PDF、衡量替代方案所需的原始输入 | 更简单的方法、同口径差值、使建议翻转的条件和竞争解释 |

保留 [摘要](prompt_summary_reviewer.md)、[提交](prompt_submission_integrity_checker.md)、[构念](prompt_construct_validity.md) 检查表供对应角色使用。只有四轮各自交卷后才由整合人对照读题地图，合并重复发现。无证据的猜测标成待核，不直接作为错误计数。涉及关键结论且无法复验时保持阻塞。不要把缺少数据权限解释成计算出错。

## 如何记录和复验

1. 填写 `reports/workflow/independent_review.json`。四个角色各记录独立的 `session`、具体 `evidence` 与 `finding_ids`，无发现写空列表。后三轮另记其实际核对的 `paper_sha256`。同一问题可由多轮引用。
2. `findings` 以稳定 ID 为键。每项记录当前 PDF 的物理页、证据、修复建议、严重度（critical / major / minor）、状态（open / fixed / dismissed）和布尔值 `disputed`。重大问题即使修好也保留原 ID 和严重度。修订导致移页时更新当前页，原位置写在证据中。
3. 下例为虚构的修复记录格式。未关闭时使用 open，不预填复验。关闭必须有当前 PDF 的通过记录。存在争议或驳回时还要 `ruling`，由另一位真人独立填写，注明证据与裁决理由。模型不可代签。没有争议且正常修复时无需 `ruling`。

```json
{
  "F1": {
    "page": 2, "severity": "major", "state": "fixed", "disputed": false,
    "evidence": "图例遮住末柱的数值，文本层仍可检出。",
    "fix": "将图例移至数据区以外。",
    "retest": {"reviewer": "[复验人]", "result": "重渲染后四个柱值均能读出并与表格相符。",
               "passed": true, "paper_sha256": "[复验的 PDF 散列]"}
  }
}
```

争议项增加 `"ruling": {"teammate":"[独立队友]","independent":true,"reason":"[采信或驳回的具体依据]"}`。批准前逐项审查，不能通过删掉旧 ID 或降级清空问题。

4. 运行 `python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --stage draft --only judge_review_gate review_trajectory`。核对 `judge_review_gate_report.md` 中 PDF 与证据文件的散列。确认实物后填入 `judge_review.md` 的 `PAPER_SHA256` 和 `EVIDENCE_SHA256`，再签六项分数和 RELEASE。任何字节变化都要复核相关绑定，禁止自动复制散列使检查变绿。
5. 设置 `release_stage` 为 final 后跑完整工作流，再打正式包。旧的通过报告不能替代当前复核。旧工程启用时将 `independent_review_file` 指向同一 JSON，复制模板并补齐两处散列。不要手改历史 JSONL。草稿检查会提示缺件，正式打包校验当前证据与实际待交文件。独立性、签名真实性和审稿质量仍由团队负责。
