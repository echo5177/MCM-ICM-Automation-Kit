# 工作日志

倒序记录（最新在上）。每条只写**做了什么、为什么、有什么后果**，细节看 commit。

写作约定见本文件末尾《给 Agent 的写入要求》。

---

## 2026-12-28 · 参考 2026 O 奖范文实现 Letter/Memo 独立模板、审稿提示词与题面触发式交付检查（Closes #10）

此前 `paper_standards.md` 与 `requirement_checker.py` 仅对交付物展示公式和数字偏少做基础提醒，缺少独立版式模板、真实受众/二选一收件人检查、PDF 实测页数与计入 25 页位置校验、以及与 `reports/key_results.csv` 共用信源的数字漂移和方向颠倒定位：

- **范文对照与实验依据（`reports/executive_deliverable_study.md`）**：对照 2026 B/C/D/E/F 官方题面，逐页拆解 6 篇本地全文 2026 C 题 O 奖 Memo（`2601410`/`2602555`/`2602848`/`2611034`/`2618925`/`2621467`）及 B/D/E 跨题型 O 奖结构特征，明确区分“题面硬要求（缺交、错收件人/二选一违规、超页、置于 AI 报告之后、数字漂移/方向颠倒）”与“可读性提醒（展示公式、缺 Memo 字段、缺行动/权衡词、`\thispagestyle{empty}` 丢页眉）”。
- **独立模板与专项审稿提示词**：新增 `templates/letter_executive.template.tex`（1 页独立信件）、`templates/memo_executive.template.tex`（1–2 页独立备忘录）与 `MCM_Workflow_Automation_Kit/nodes/paper_reviewer/prompt_deliverable_reviewer.md`（含仅看信件的 4 项队友盲测复述卡）；同步更新 `paper_main.template.tex`、`skill/references/paper_standards.md`、`skill/SKILL.md` 与 `checklists/NEW_PROBLEM_CHECKLIST.md`。
- **题面触发式交付门禁（`deliverable_checker.py`）与回归测试**：接入 `orchestrator.py`、`v2_gate.py` 与配置模板（`deliverables` 字段，默认空列表且可自动从 `requirements.csv` 的 `kind=deliverable` 行解析页数上限与 `either X or Y (not both)` 规则），无交付要求（如 2026 F 题）零误报；共用 `reports/key_results.csv`（兼容旧版及议题 03 结构化列与 `\resval`/`\claimval`），并增补对外信件泄露内部仓库路径（如 `reports/key_results.csv`）的硬检查。新增 2026 B（1 页实编译 PDF）、2026 C（2 页实编译 PDF）、2026 E（二选一）、2026 F（负例）及 6 类故意缺陷回归测试（`tests/test_deliverable_checker.py`）。
- **干净上下文 Subagent 盲审协议与对抗小实验**：在 `prompt_deliverable_reviewer.md`、`skill/SKILL.md`、`skill/references/paper_standards.md` 中固化“任务完成后派生空白上下文 Subagent 做 5 点盲审 + 主动构造绕过正则的对抗缺陷小实验”机制，并在 `reports/executive_deliverable_study.md` 记录 A/B/C 三组盲审实测（不仅 100% 抓出 7 项绕过正则的隐蔽逻辑雷，还当场抓出并修复了初版 2026 B 样例中的真实 3 倍运力算术差与表注路径泄露）。

## 2026-12-26 · 去 AI 味视觉体系（反方框/去顶标/去图标）与跨子轴渲染碰撞检查

结合 44 篇近两届 O 奖视觉拆解与 2025 MCM C 题 5 组同数据原型人工评估，明确“到处画四面圆角方框、数据图上方加杂志大标题与卡通图标”是最重的 AI 生成痕迹，据此将审定后的高颜值图表主体与无框排版规则沉淀入 Kit（流程图保持开放，不强塞盒式模板）：

- **跨子轴渲染碰撞门禁（`figure_render_qa.py`）**：在 `_check_text_collisions()` 补齐跨子轴 / `inset` 嵌入式子图与主画布/图级文字的全局包围盒碰撞检查，解决单轴内检漏掉跨轴标题压字的问题。
- **高颜值去 AI 味图表主体库（`templates/figure_style.template.py`）**：新增 `add_zebra_stripes`、`add_open_callout`（`top_rule`/`left_bar`/`underline` 三种无框细色条开放标注，替代刻板圆角方框）、`label_line_ends`（零图例防撞末端直标）、`plot_stacked_interval_bars`、`plot_diverging_lollipop`、`plot_polar_small_multiples`（统一径向刻度 + 开放顶栏细线，无卡片外框）与 `plot_narrative_regime_panel`，默认零顶部大标题、零卡通图标、无边框图例。
- **Skill 视觉规范升级（`figure_standards.md` & `chart_types.md`）**：固化反方框与数据图禁顶标/禁卡通图标铁律、开篇情境图“无字 AI 扁平插画 + 去方框矢量标注”工作流，并补齐 `tests/test_figure_render_qa.py` 跨子轴碰撞与全部新图表助手的渲染 QA 回归测试。

## 2026-12-24 · 基于 2025 MCM C 题端到端全流程实战演练的门禁、渲染质检与模板修复

用上下文干净的子代理从零跑通 2025 MCM Problem C（官方 5 份 CSV + 25+1 页 LaTeX + Visual QA + 多角色评审 + 发布包），结合人工监督逐页审查 PDF 与执行轨迹，集中暴露并修复了 12 处实战盲区与误报：

- **门禁脚本鲁棒性与盲区补齐**：`data_auditor.py` 增加 `utf-8-sig -> cp1252 -> latin-1` 编码回退并记录编码（修复 COMAP 官方 cp1252 CSV 崩溃）；`paper_qa.py` 捕获全部 `^! ` 致命 TeX 报错；`submission_checker.py` 识别多页目录稀疏尾页，避免误判 AI 报告页码导致正文页数归零；`mcm_format_checker.py` 修复 `\%` 被误当注释截断触发堆叠图误报；`paper_hygiene_checker.py` 将参考文献后的 AI 报告排除出正文 `.py` 词条检查，并新增 LaTeX 正文 Markdown 反引号/加粗残留检测；`source_role_checker.py` 豁免官方赛题数据集的开源协议告警；`result_checker.py` 归一化 `$-$6.11` 与 Unicode 负号。
- **渲染期配图质检升级（`figure_render_qa.py` & `visual_qa_packet.py`）**：跳过 `ax.axis("off")` 隐藏坐标轴刻度消除架构图误报；用 2D SAT 旋转包围盒取代轴对齐包围盒消除热力图斜标签误报；新增 `text_collisions` 实测抓出真实图内瑕疵（图例遮挡数值标签、标注撞上坐标轴标题、标注互撞）并接入 `visual_qa_packet` 汇总。
- **模板、导出器与文档路径对齐**：`scripts/export_ledger_tables.py` 收紧列宽与 `\tabcolsep=4pt` 适配 US Letter 12pt 版心；移除默认 `release_artifacts` 中脚手架未生成的 `requirements-lock.txt`；模板与 `paper_standards.md` 补齐 `tocloft` 保留第 2 页页眉提示；统一 `skill/` 与 `NEW_PROBLEM_CHECKLIST.md` 中的 `reports/data_source_manifest.csv` 与 `reports/external_data_needs.md` 路径。

## 2026-12-20 · 移植渲染期 matplotlib 三查与顶刊配图判据

借鉴国赛侧《顶刊配图对标》与《图表能力测试》的实证结论（静态源码检查永远抓不到 `□□` 缺失字形、文字出界与刻度重叠，而 2026 美赛 O 奖自身也出现过缺失字形豆腐块与量程压扁问题），为美赛 Kit 补齐渲染期可复现质检闭环：

- 新增 `MCM_Workflow_Automation_Kit/mcm_workflow_kit/figure_render_qa.py`：在内存 PNG/PDF 渲染阶段捕获缺字形告警（`Glyph ... missing from` 判 `fail`）、`window_extent` 文字出界、相邻刻度标签重叠及线性纵轴有效信号占比过低（`<5%` 判 `warn`），并读写 `<stem>.render_qa.json` 回执。
- 联动 [templates/figure_style.template.py](templates/figure_style.template.py) 与 `visual_qa_packet.py`：`save_figure()` 默认输出 `.pdf` + 300-DPI `.png` + `.render_qa.json` 回执，`figure_at_width()` 支持 `"full"`/`"standard"`/`"half"` 预设与 `PALETTE["infeasible"]` 中性色；`visual_qa_packet` 自动汇总全部渲染回执（缺字形直接阻断）并在自检清单补入“诊断图是否暴露未建模分群”。
- 同步更新 `skill/references/figure_standards.md`、`chart_types.md` 与 `pyproject.toml`（`dev` 补 `matplotlib` 让 CI 跨平台实测），补齐“分析不降级且升级=替换”“量程占比”“缺失区退出色标”规范与 `tests/test_figure_render_qa.py`（7 项测试）。

## 2026-12-20 · 开源基建（MIT / CI / pyproject.toml）与 v2 文档、配置模板对齐

此前仓库作为公开 GitHub 项目缺少开源许可证、自动化 CI、标准 `pip`/`uv` 打包入口；子目录 `MCM_Workflow_Automation_Kit/README.md` 与 `Workflow_Node_Map.md` 仍停留在 7 节点 v1 描述且引用已不存在的脚本；`templates/workflow_config.template.json` 落后于正式配置漏掉 `judge_review_file` 等字段，`new_problem.py` 文档里还残留个人本机路径。

- 开源与打包基建：新增 MIT `LICENSE`、`.github/workflows/ci.yml`（Ubuntu + Windows × Python 3.10 / 3.12 自动跑 `pytest` 与 CLI 冒烟测试）、`pyproject.toml` 与 `mcm_workflow_kit/cli.py`，提供 `mcm-gate`、`mcm-release-packet`、`mcm-import-flowchart` 命令行入口。
- 配置同步与去个人路径：对齐 `workflow_config.json` 与 `templates/workflow_config.template.json` 并新增防漂移回归测试 `tests/test_oss_and_config_parity.py`（同时校验 Skill 链接完整性与零断链）；清理 `scripts/new_problem.py` 个人路径示例。
- 文档全面升级至 v2：重写 `README.md`、`MCM_Workflow_Automation_Kit/README.md` 与 `docs/Workflow_Node_Map.md`，补齐 20 个门禁节点全览、新 CLI 参数、Skill 10 文档图谱、`install_skill.py`、`export_ledger_tables.py`、CI/License 徽章及终端输出示例。

## 2026-12-20 · 基于 188 篇 O 奖实测（含 41 篇 2026 A–F）与国赛经验重构方法论

原 `skill/` 方法论停留在半年前的 147 篇语料与早期规范，缺少分题型 A–F 实战指南和图表选型规范，同时存在图密度底线自相矛盾（`0.60` vs `0.30`）、评审量表与 `judge_review_gate.py` 键名不对齐、统计口径与官方数据深审缺失、以及国赛 Kit 剩余核心经验尚未移植等问题。

- 语料扩容与实测：`scripts/measure_award_corpus.py` 扩展为自动发现全部 41 篇 2026 重建 O 奖（A 6 / B 6 / C 19 / D 3 / E 3 / F 4），移除个人硬编码路径并新增 A–F 分题型中位数表；刷新 `reports/award_corpus_measurements.md` 至 **188 篇**（2018–2026），确认现有门禁阈值（图密度 `0.30`、首模型页 `7`、摘要数字 `3`、团队痕与横排页）全量成立。
- 新增 `skill/references/problem_playbook.md` 与 `skill/references/chart_types.md`：沉淀 41 篇 2026 A–F 题 O 奖全量源码与图表的核心范式（如 A 题机理命名与双工况切换、B 题物理量级校验与非对称风险、C 题反问题与防循环验证、D 题结构非线性与闭式 KKT/二阶段随机规划、E 题第一性原理物理耦合淘汰 AHP/TOPSIS、F 题任务级分解与可审计决策信号），并移植国赛五类子任务适用条件、五类假设清单/过度理想化测试、五级创新阶梯/删除测试与 20 类声明-图表选型图鉴。
- 全量重构其余 8 份参考文档与 `skill/SKILL.md`：确立 10 文件单一信源（SSOT）分工（`award_patterns.md` 独占 188 篇实测数据，`competition_operations.md` 独占 COMAP 规则预检）；补齐官方数据深审与多 Sheet Excel/防前视/精确键连接规范、L0–L3 参数溯源与 L1–L3 审计深度阶梯、统计报告完整口径、四类稳健性验证、连续物理页码与零漂移单信源纪律、AI 概念图务实边界；`judge_rubric.md` 严格对齐 6 个机读 `SCORE` 键并增补条件性机理/推导严格性检查；清除断链 `[[...]]` 与 `paper_main.template.tex` 的 `.png` 硬编码。

## 2026-12-20 · 终端诊断、配置防呆、pypdf 兜底、全页 Contact Sheet 与打包闭环

围绕赛时体验与防呆做了一轮工程化升级：原来跑 `run_workflow.py` 终端零输出、改一处要重跑 20 个节点、无 Poppler 直接报错、拼错配置键被静默吞掉、视觉 QA 只渲前 4 页不拼全页缩略图、发布包不校验门禁也不导出 `<控制号>.pdf`。

- `run_workflow.py` / `orchestrator.py` / `config.py` / `v1_gate` / `v2_gate`：默认终端打印带详细摘要的节点表，新增 `--only`、`--stage`、`--json`、`--quiet`；未显式传 `--config` 时优先读项目自身配置，运行日志落到项目 `runs/` 并防同秒覆盖；`config` 检测未知配置键与非法 `release_stage`；`v2_gate` 去除 `v1_gate` 冗余失败项。
- `pdf_text.py` / `paper_qa.py` / `mcm_format_checker.py` / `paper_hygiene_checker.py`：为页数、文字层、元数据、横排页加上 `pypdf` 纯 Python 兜底与进程内缓存；页数检查统一优先采用实测的 AI 报告前页数。
- `visual_qa_packet.py` / `release_packet.py`：清理旧 `page*.png`、用 Pillow 自动拼全页 `contact_sheet.png` 并把 `origin: user` 流程图纳入关键图；打包默认校验 `release_stage=final` 且 `v2_gate` 为 `NO KNOWN DEFECTS`（`--allow-draft` 可跳过），自动导出 `<控制号>.pdf` 并写入 SHA-256 与 v2 清单。
- `data_auditor.py` / `source_checker.py` / 模板与工具：支持 `.tsv`/`.xlsx`/`.json`/`.parquet` 与通用低基数分组（不再写死 DWTS 的 `season`/`week`），缺文件优雅报 `fail`；`source_checker` 同步扫描 `.tex`/`.bib` 中的讨论站 URL；新增 `data_source_manifest` / `external_data_needs` / `figure_style` 模板与 `scripts/export_ledger_tables.py` 一键导出 `booktabs` 表格。

## 2026-12-20 · 修复 P0 门禁逻辑漏洞、模板坑与同步漂移

全量代码审计暴露出一批实赛会踩雷的误报与漏报（`hyperref` 边框规则写反、短数字子串假阳性与 `\%` 漏匹配、空来源清单绕过参数台账、默认 10pt 模板放行、中文拼音姓氏匿名误报、`sync_kit` 漏拷 `import_flowchart.py` 等），集中修补并补齐回归测试：

- `mcm_format_checker` / `tex_source` / `result_checker` / `param_ledger`：`hyperref` 改为认可 `hidelinks`/`colorlinks=true`/`pdfborder={0 0 0}` 并拒掉 `colorlinks=false`；注释剥离兼容 `\\` 后接 `%`；数值匹配加数字边界并兼容 `\%`、`\num{}` 与省略后缀的 `\includegraphics`；参数台账不再因来源清单或参考文献为空而静默放行。
- `submission_checker` / `ai_use_checker` / `experiment_audit` / `paper_hygiene_checker` / `model_ladder_checker`：拦住省略字号的默认 10pt `\documentclass`；检查 AI 报告页眉控制号；匿名项与 AI 工具名按拉丁词边界匹配（避免 `Li`/`DeepL` 误伤），摘要页学校名扫描收窄到抬头区；修蒙特卡洛均值循环误判并扩展到 `linspace`/`arange` 与 `random_state=None`；修同页参考文献被跳过、孤立词 `Kit` 误杀及阶梯重复 rung/方向冲突。
- 模板与脚本：`paper_main.template.tex` 改为连续物理页码（补目录页页码、去 `\setcounter{page}{1}`、补 `\headheight` 与空 `pdfauthor`），`new_problem.py` 同步替换年份；`sync_kit.py` 补拷 `import_flowchart.py` 与 `build_ai_report.py`；CSV 统一 `utf-8-sig`、`orchestrator` 用 `sys.executable`、`install_skill.py` 补 `~/.agents/skills` 并清掉钩子里的 `[cumcm-kit]` 残留。

## 2026-12-20 · 按 2026 O 奖实测校准 AI 报告定位与摘要声称告警

补量 2026 年 O 奖重建稿（26 篇）后发现两条旧规则会误伤：三篇 O 奖因正文改用缩写（MCMC）或换词（uncertainty intervals）触发了旧版“摘要声称两项以上判 fail”；F 题本身讨论 AI，正文句子曾被误认成 AI 报告起点，且有 O 奖把 AI 报告紧接参考文献同页起排。

- `paper_hygiene_checker`：`check_summary_claims` 降级为 `warn` 并扩充 MCMC / uncertainty intervals 等同义匹配，结构性删塌仍由空标题与 `requirement_checker` 的证据标签判 `fail`；同步更新 README。
- `submission_checker`：新增 `ai_report_location` 与 `pages_before_ai_report`，只认参考文献后的独立标题行并区分顶行/页中起排；补充 `tests/test_ai_report_location.py`。
- `scripts/measure_award_corpus.py`：新增 `--root-2026` 与 2018–2025 vs 2026 对比表，回刷 `reports/award_corpus_measurements.md`。

## 2026-11-15 · 端到端：新题骨架从零跑一遍，修两处

用 `new_problem.py` 新建骨架，编译模板论文，草稿与定稿各跑一遍整套门禁（20 个节点）。草稿期四张台账
只报“还只有模板行”；切到定稿后 `requirement_checker`、`model_ladder`、`param_ledger` 判 fail，
v2 结论为 DEFECTS FOUND；由台账生成的 AI 报告被 `ai_use_checker` 认出。跑的过程中修了两处：

- 骨架里只有模板行的模型阶梯被判成 pass（“0 条要求的阶梯成立”）。改为：要求表里确实没有建模类要求
  才算不需要阶梯，否则提示先填第 0 级。这是我写节点时漏掉的空表情形。
- 模板里 AI 报告的占位文字写了脚本文件名，触发了论文卫生节点的“程序日志式措辞”提醒；改掉占位文字。

## 2026-11-15 · 参数台账、AI 使用台账、赛时联网规则

三件事都来自实赛：2026 A 题列了七个数据源，却说不清哪个参数、哪张图来自哪里，功率表和编的数分不开；
国赛的 AI 声明与记录有三处对不上；COMAP 对赛中访问讨论赛题的网站可判 Unsuccessful，并对同题论文两两比对。

- 新增 `param_ledger`：`reports/param_ledger.csv` 登记每个给定参数的值、单位、来历与出处。定稿时缺单位、
  数据集出处不在来源清单、文献出处不在参考文献判 fail；假设值没有被任何灵敏度分析改动、过半参数是假设报 warn。
  国赛那份台账查的是“题面常量抄没抄错”，美赛题面给的数少、要自己找，所以这里查的是来历，没有移植代码扫描。
- 新增 `ai_use_checker` 与 `scripts/build_ai_report.py`：边做边记 `reports/ai_use_log.csv`，报告由台账生成，
  定稿时台账里有而报告里没有的工具判 fail；没版本、没核验说明、参考文献里没有报 warn。
- `source_checker`：来源 URL 落在赛题讨论与成品交易平台（CSDN、知乎、B 站等）判 fail，提示改找一手来源。
- `competition_operations.md` 加《Contest-window rules》，写明这些规则同样约束 Agent 的检索；
  SKILL.md 加四张台账一览（谁写、门禁查什么）。

## 2026-11-15 · 模型阶梯节点：基线先行，赢了才留

两次复盘的结论相同：2026 美赛 A 题没有基线，模型喂不进数据只好编；国赛 C 题 20 组消融没有一组
去掉 MPC，而去掉它问题二便宜 5%。Kit 里“基线”只是赛程表上的一行字和评审清单里的一问。

- 新增 `model_ladder`（v2 质量节点）：读流水线写的 `reports/model_ladder.csv`，第 0 级是朴素基线，
  逐级加组件、同一指标。定稿时建模类要求没有基线，或论文保留的那一级输给更简单的一级且没写理由，判 fail；
  基线的数没出现在论文里报 warn（评委看不到代码）。没有基线可言的要求须显式登记 n/a 并写理由。
- 测试用的是国赛问题二对照实验的三个数（1371.60 / 1390.62 / 1467.57）：提交版那样的阶梯会被判 fail。
- `competition_operations.md` 加《The model ladder》，35% 节点改为“每条要求都有基线”；
  `modeling_methods.md` 审计动作加第 9 条“把主组件拿掉”。

## 2026-11-15 · 逐条要求对照节点；空标题与“摘要声称而正文没有”

COMAP 用“是否回应全部要求”定义 S 与 H 的分界，评委建议写的是“让人看得出答案在哪”；Kit 只查了
每篇论文都有的章节。2026 A 题实赛稿删页后留下空标题、摘要仍声称做了 LHS-Monte Carlo；国赛那篇
问题二的证据散在四章，全文没说这一问在权衡什么。

- 新增 `requirement_checker`（v2 质量节点）：读 `reports/requirements.csv`，每条要求登记在权衡什么、
  预期、答案、所在章节、证据图表。定稿时未答、章节不存在、证据标签已被删判 fail；答案数字不在摘要页、
  有正文章节没有任何要求指向（附页数）报 warn。`turns_on` 与 `expected` 两列由人在建模前写，Skill 写明 Agent 不代写。
- `paper_hygiene_checker` 加两条：标题下完全没有内容判 fail；摘要点名的分析在正文出现不足两次，
  一项 warn、两项以上 fail。回放 139 篇 O 奖：前者 0 篇，后者 8 篇各一项、无两项；实赛稿两条都中。
- 返工两处：空标题起初按 80 字符判，Kit 自己的模板夹具就中了，改为“完全没有”；Word 论文的空标题
  起初只看相邻两行，把表格里的“3 Europe / 4 Asia”当成标题（2/139），改为两行都要在目录里对得上。
- 论文模板改为每个任务一节（在权衡什么、数据与参数、模型、结果、检验）；清单与 Skill 第 1 步加人工先读。

## 2026-11-15 · 回改现行规则：先量语料，有一条和我的预判相反

国赛 2026 复盘里，内部 88 分与实际落在最低一档的落差来自门禁和自评从未对照过真实评分；
美赛 Kit 的结论却还写着 CONTEST-READY。另外怀疑页数底线和图密度下限在逼人凑数，逐条回放：

- v2 结论改为 NO KNOWN DEFECTS / DEFECTS FOUND，报告写明它不是奖项预测，并打印
  `award_base_rate_note` 里登记的基数。
- 页数底线**不动**。我原以为 22 页会误伤 O 奖（到参考文献为止的页数 P25 是 21）；按门禁同一口径
  量总页数，2021 年起 70 篇 O 奖最少 22 页、51 篇正好 25 页，误伤 0 篇。只改提示语：找答得薄的要求，不凑页。
- 图密度下限 0.60 → 0.30。0.60 来自 6 篇论文的嵌入图片数；按门禁实际数的带编号图，113 篇 O 奖
  中位 0.58、P10 0.29，59 篇低于 0.60。提示语不再叫人加图。
- 新增「建模从第几页开始」（`paper_structure` 读目录）：107 篇 O 奖中位第 4 页、P95 第 7 页、最晚
  第 9 页，过第 7 页提醒；国赛那篇是第 11 页。上传上限取官方两处说法里小的 20 MB；摘要配方改成先答后法。
- 顺带量了国赛五个文字特征的英文对应，只作诊断：模拟稿的转折词并不少（ProbC 高于语料最大值），
  “零转折”没有带到英文稿；ProbA 的分号是语料 P90 的两倍。

## 2026-11-15 · 环境文件补上 pypdf，合并前把测试跑绿

在 `mcm` 环境里跑全量测试是 109 过、2 败：`import_flowchart.py` 用 pypdf 裁边、清文档属性、
量字号，而 `environment.yml` 没列它。9 月那一轮是在另一套解释器里跑的测试，所以没发现。

- `environment.yml` 的 pip 段加 `pypdf`；按该文件建的环境现在 111 项全过。

## 2026-09-28 · 端到端：新题骨架从零跑一遍，修三处

用 `scripts/new_problem.py` 新建一个题目骨架，从零跑门禁、编译模板论文再跑，最后切 `final` 再跑。
新增节点在模板论文上只报预期的项（占位控制号、摘要没有数字、页数不足）；切到 `final` 后
占位控制号、未绑定的评审都变成 fail，v2 判 NOT READY。跑的过程中修了三处：

- `result_checker` 在还没有 `reports/key_results.csv` 时直接抛 `FileNotFoundError`，门禁只显示
  「raised an exception」；改为明确报 fail「Key results file missing」。这是分支之前就有的问题。
- 骨架脚本把年份写死成 2026（目录前缀与 README 标题）；改为默认取下一届赛事的年份，
  `--year` 可覆盖。
- 占位控制号时，上传文件名提示不再建议命名成 `1111111.pdf`。

另外，新题清单（会复制进每个骨架）补上：控制号只在 `\Team` 设置、队员流程图导入、
第一版起的对齐审查、删页分级、`final` 阶段的评审绑定与提交完整性检查。

## 2026-09-28 · skill 文档：国赛复盘的建模审计与对齐审查，语料实测的写法基准

国赛 2026 赛后拿官方评阅要点逐版对照，结论是查错式审查抬不高要点吻合度；美赛 2026 A 题复盘
（最后半小时超 10 页、第 6 节被删成空标题而摘要仍声称做了灵敏度分析）说明删页是论文最容易
塌的地方。这一批把这些经验写进 skill，数字全部回到来源核对过。

- `modeling_methods.md`：新增「能推翻自己选择的审计动作」八条（预测因子筛查、出题人埋的结构、
  题面给定值即参考口径、隐含使用未来数据、非对称罚则写成临界分位数、每种策略的可靠性、
  决策变量的语义、拿已知恒等式核对结果表）；COMAP 规则块换成 2026-09-28 核对的 2027 版原文要点
  （25 页含附录与代码、AI 报告不计、≥12 pt、每页顶部控制号与页码、`<控制号>.pdf` 小于 25 MB、
  不交代码与数据）。
- `judge_rubric.md`：新增「两类复审」：第一版起就做参考解法假设审查；本地 UMAP 期刊里的
  Judges' Commentary 作标定材料；删页与观感轮次不许删证据；格式分加上提交完整性与卫生两条上限。
- `paper_standards.md`：147 篇 O 奖实测的写法基准表（标题、摘要数字、每页字数、免责语、
  图题长度），图题改为「给图命名，解读放正文」；不许靠缩字号、缩行距压页数。
- `award_patterns.md` 指向全量语料报告；`competition_operations.md` 新增删页分级与 draft/final 切换；
  `SKILL.md` 第 9 步加对齐审查；论文模板注明控制号只在 `\Team` 一处设置、示例图题改成命名式。

## 2026-09-28 · 队员自己画的流程图：导入工具与回执驱动的框架图门禁

国赛那边，队员后半程交来 PowerPoint 流程图，导入时 PowerPoint 挂死、整页被转成横向后被否、
门禁一直查旧图。美赛 Kit 的框架图门禁同样只认 Kit 的 JSON 规格，对队员的图无从检查。

- 移植 `import_flowchart.py`（导出、裁白边、清文档属性、量缩放后字号，写导入回执、打印竖排
  figure 片段），尺寸按本 Kit 的 letter 模板（正文宽 17.1 cm）。
- `diagram_sources` 支持 `origin: user`：源文件导入后改过判 fail，回执里的问题报 warn。
- 实测：当天第一次调 PowerPoint 150 秒超时（PowerPoint 根本没起来），看门狗干净收场；
  一分钟后重跑约 15 秒导出成功。导出改为超时后自动重试一次。

## 2026-09-28 · 论文卫生节点：国赛的十一条写法意见，语料说行的才搬

国赛 2026 C 赛时用户逐条指出的写法问题（写给队员看的话、程序日志式的话、带破折号的长标题、
逐段限定、文字过密……）都进过送审稿。搬到美赛前逐条过了 147 篇 O 奖论文。

- 搬过来的：写给队内的话与工具痕迹（fail，0/147）；毫秒耗时、求解器参数、脚本名；防御性
  限定语（≥5 处且 >3/万词，0/147；“note that”是正常数学英语，不计）；标题带破折号或超 20 词；
  摘要页数字少于 3 个（4/147）；每页词数中位超过 490（O 奖最大 484）；横排页（0/147）。
- 没搬的：图题只命名（O 奖 13% 的图题超过 40 词）、评价节不许编号列表、优缺点 2:1
  （可解析的 8 篇中位 1:1）、摘要缩写下限（四分之一的 O 奖摘要至多一个）、摘要缩写在正文
  出现（55/147 篇有例外，多为连字符断行或全称）。
- Word 写的论文没有 LaTeX 源，改读 PDF 文字层；测量脚本改为 import 节点里的规则。
- 返工两处：目录续页上单独一行“References”被当成参考文献开头，ProbA 正文只剩两页；
  ProbA 的标题在官方页眉之上，没取到。

## 2026-09-28 · 提交完整性节点；先量 O 奖语料，再定规则

2026 A 题实赛稿的复盘把头号原因归给提交层面：摘要页一个控制号、每页页眉另一个。
Kit 对此只有发布清单上一句“人工核对控制号一致”。国赛 Kit 的匿名与提交包门禁在美赛这边
缺位，而 COMAP 的规则（每页页眉控制号与页码、不得出现姓名与学校、字号不小于 12 磅、
AI 报告放在最后且不计页、PDF 以控制号命名并小于 25 MB）大多能机械核对。

- 新增 `scripts/measure_award_corpus.py`：本地 147 篇 O 奖论文（2018 起，文字层可用）逐项
  量写法特征，报告存 `reports/award_corpus_measurements.md`，此后改阈值先过它。
- 新增 `submission_checker`（v2 质量节点）：控制号摘要页 vs 页眉 vs 配置、模板占位号
  （定稿 fail）、每页是否带控制号、AI 报告位置与实测页数、匿名（配置词表、摘要页与页眉的
  学校与邮箱、PDF 作者属性）、字号、上传文件名与大小、上传件是不是当前版本。
- 回放：实赛稿只报控制号不一致；ProbC 配置说 AI 报告 0 页、PDF 实为 1 页；ProbA 配置把
  占位号列表清空了，1111111 因此一直没被报——模板自带的占位号现在总会检查。
- 返工一次：匿名检查一度扩到每页最后三行，语料里 8/113 篇在那里引用大学名（参考文献、
  数据来源），实赛稿与 ProbA 都被误报；收回到摘要页与页眉前两行（0/113）。

## 2026-09-28 · 评阅记录绑定 PDF；草稿期不做定稿才需要的事

两个方向相反的问题。其一，评阅记录没有绑定它评过的那份 PDF：给早期草稿写的 APPROVED
在之后每一次重编后都照样放行——ProbA 的评阅记录至今没有绑定任何 PDF。其二，国赛 2026 C
前后出了八版，只交了一版，签收与评阅却在每一版上重做，绑定之后若不分草稿与定稿，同样的
浪费会在这里重演。

- 评阅记录新增 `PAPER_SHA256`；门禁报告打印当前 PDF 的散列，照抄即可。
- 新增 `release_stage`（draft / final）。定稿：未绑定、过期、未批准判 fail；草稿：只报 warn，
  v2 不给参赛就绪结论但列出定稿时会阻断的项。缺省为 final，旧项目照旧严格；模板写 draft。
- 兼容性：旧项目同步 Kit 后，定稿门禁会要求评阅记录补上 `PAPER_SHA256`。

## 2026-09-28 · 读全整篇论文；测试不再依赖 PYTHONPATH

这一轮把国赛 Kit（CUMCM-Automation-Kit）2026 年实赛与赛后复盘积累的经验搬到美赛 Kit。
第一步是两处地基：

- 格式、结果、论文 QA 三个检查器原来只读 `main.tex`。2026 ProbA 用 `\input` 引了十张
  结果表，放在分文件里的章节会被判“缺失”，表里的数字不算“被论文引用”。新增 `tex_source`：
  按 TeX 的规则展开本地 `\input`/`\include`（以主文档目录为准）与零参数宏，并去掉注释。
  回放 ProbA、ProbC：关键结果在正文里也写了，追溯结果不变；受益的是分文件写的论文。
- `pytest tests/` 原来在收集阶段就失败——测试直接 import `mcm_workflow_kit`，README 给的
  命令不设 PYTHONPATH 就跑不起来。补 `tests/conftest.py`。

---

# 给 Agent 的写入要求

## 什么时候写

每完成一批有意义的改动（新增或改变判定规则、改阈值、改文档里的规范、修一个误判）就写一条。
纯粹的排版调整、typo、依赖版本号变动不用单独记，并入下一条即可。

## 怎么写

在 `# 工作日志` 与第一条既有记录之间插入新条目，格式：

```markdown
## YYYY-MM-DD · 一句话主题

（一到两句交代**为什么做**——是什么问题、什么线索触发的。）

- 改动点一
- 改动点二
```

## 三条约束

1. **写为什么，不只写做了什么。**“新增 X 节点”没有信息量；“某条规则会误伤 O 奖论文，故改为 Y”才有。
2. **如实记录自己的错误与返工。**这份日志最有价值的部分是“上一轮做错了”的记录，不要把返工写成顺利推进。
3. **克制。**每条控制在十行以内，细节交给 commit message。

## 阈值纪律

改任何判定级阈值之前，先用 `scripts/measure_award_corpus.py` 在本地 O 奖论文语料上量一遍，
再拿真实项目（`Simulation_2026MCM-ICM_ProbA`、`ProbC`）回放。O 奖论文按定义是合格的，
任何一条 `fail` 打在它们身上都要先怀疑规则。
