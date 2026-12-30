# 如何选一个能改变建议的检验

把题目拆成动作。下表每次只选适用于当前子问的一行。检查物理量用 A 或 E，分配有限资源用 B 或 D，估计隐藏量用 C，比较干预或利益权衡用 D 或 F。只要输入、评估窗或单位不一致，先修正比较。不要先跑几十种扰动再挑最戏剧化的一个。

在已有 `reports/model_ladder.csv` 的 `note` 上写一条可核验的记录，长证据用项目相对路径指向运行报告。保留被放弃的梯级并将 `kept` 设为 no。无需另建一份台账。

> 运行前填写「任务 ID ／ 假设 ／ 相同输入版本与种子 ／ 简单方案 ／ 仅改参数 ／ 删掉哪个结构 ／ 衡量单位和改变决策的条件」。运行后追加「范围与失败例 ／ 保留或删除的理由 ／ 谁在何种条件下执行哪一步 ／ 证据位置」。结论没有反转时写清测试范围，不能外推到范围之外。

## 12 个有出处的试验设计

题目来自 2026 年原题。锚点列给出题号、原题页、队号和对应的重建 PDF 物理页，包含首页。成绩单首页可核对队号。后两列是本 Kit 设计的反证和取舍，不代表原作者做过这些检验。重建稿适合定位内容，排版应回看原件。

| 题号、来源和问题 | 可推翻的假设、必要数据 | 同输入对照、指标和行动条件 |
| --- | --- | --- |
| **A1** 原题 pp.1–2，2604991 p.8 端电压关机 | 理想电量模型足以判断能否完成一小时任务。需给定初始 SOC、容量、负载、内阻和截止电压 | 只改内阻，再去掉内阻压降。比较首次截止时间（小时）和步长减半误差。若理想值过线而任一合理内阻下不足一小时，保留截止机制并准备备用电源 |
| **A2** 原题 p.2，2608346 p.15 间歇负荷 | 平均功率能代表脉冲负荷。需电流时间序列、电压记录和相同初始温度 | 同总能耗改变脉冲间隔，再删除瞬态极化支路。核对最低电压、提前关机和留出轨迹时间误差。仅在脉冲触发关机且实测支持时改用限峰，未改善则删去额外支路 |
| **B1** 原题 pp.1–2，2605749 pp.12、23 运量约束与吞吐假设 | 港口提升量等于月面到货量。需两段年运力、直接发射上限、单次载重和到货目标 | 扰动可用率和载重，再去掉第二段上限。把求出的整数发射方案代回两段约束。缺口大于零则补直达发射，超过上限改报不可行并给出扩容量 |
| **B2** 原题 p.2，2621057 p.16 回收启动与补给储备 | 年供水总量达标即可保证不断水。需十万人每日净耗水、循环回收曲线、到货批量和初库存 | 改回收率，再删掉启动滞后，用同一批停运日重放逐日库存。若最低库存为负，首批至少前置最大累计缺口（吨），重检运输峰值和成本 |
| **C1** 原题 pp.2、4–5，2602555 p.7 估计不确定性 | 重现淘汰就能唯一恢复票份额。需真实赛制、当周评委份额、在赛名单和淘汰者 | 改并列容差，再去掉先验平滑。给出同一赛果允许的最低与最高票份额。可行区间有宽度时报告识别范围，缺总票时不得报唯一票数 |
| **C2** 原题 pp.2、4–5，2601410 pp.9、22 合票与精度检查 | 加入上周表现能提高下一次淘汰判断。需有序赛季、相邻两周分数和独立赛果 | 改代理权重，再删掉历史项并在周内打乱代理。按后续赛季算并列折算命中率。未胜均匀份额基线和打乱对照，退回简单规则。数据子集改变时重验 |
| **D1** 原题 pp.2–3，2610917 p.7 负债与收入 | 动态杠杆可以安全增加球队价值。需利息、偿债期限、现金流和工资帽或税制 | 同一赛程下提高融资成本，再换成固定杠杆。比较期末价值、最低现金余额与违约次数。碰合同红线即限制融资，动态策略没有净收益则维持固定上限 |
| **D2** 原题 pp.3–4，2615887 p.17 核心球员受伤 | 无论伤停多久都值得交易替补。需缺阵分布、球员可用性、交易成本及名单规则 | 改伤停周数，再删掉即时交易动作，与内部轮换比较。求增量净收益过零的最短缺阵期，未达到或名单不合规时只轮换。没有交点就报覆盖期内同一选择 |
| **E1** 原题 pp.1、3，2603456 p.8 有效采光 | 仅按正午太阳高度就能选好遮阳尺度。需同一朝向、逐时气象、占用时段和采光要求 | 扫遮阳深度，再用正午近似替换逐时遮挡。比较学年冷暖负荷和合规采光小时。若节冷被冬季供暖抵消或采光不达标，退回可调遮阳或减小深度 |
| **E2** 原题 p.3，2604153 p.14 蓄热体厚度 | 同纬度可沿用同一蓄热设计。需至少两组不同气温日较差、相同几何和材料参数 | 每组分别改厚度，再去掉热容项并复算同一热浪。比较冬季供热量和过热度时。若夜间不能放热且舒适界限被突破，改用夜间通风或缩减蓄热体，按地点给方案 |
| **F1** 原题 pp.1–2，2609232 p.6 任务暴露与自动化压力 | 任务暴露排序就能决定招生增减。需三类职业的任务时长、采用情景、岗位需求和培养周期 | 扰动采用速度，再删除人工复核和任务互补机制。比较毕业年度供需缺口的方向。若跨情景变号，维持名额并滚动复评，不据单点估计扩招或缩招 |
| **F2** 原题 pp.1–2，2604045 p.20 课程重构与招生 | 三类学校都能沿用就业率最优课程。需分专业就业、学时预算、实践底线与归因风险 | 调整目标权重，再移除归因和资源约束。按原约束复查课表与最差情景损失。失去必修实操或无法满足归因标准时排除该方案；课程顺序改变则分别给三校建议 |

## 查证入口

[A 题](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_A.pdf) · [成绩](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/2026_MCM_Problem_A_Results.pdf)　[B 题](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_B.pdf) · [成绩](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/2026_MCM_Problem_B_Results.pdf)　[C 题](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_C.pdf) · [成绩](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/2026_MCM_Problem_C_Results.pdf)　[D 题](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_ICM_Problem_D.pdf) · [成绩](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/2026_ICM_Problem_D_Results.pdf)　[E 题](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_ICM_Problem_E.pdf) · [成绩](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/2026_ICM_Problem_E_Results.pdf)　[F 题](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_ICM_Problem_F.pdf) · [成绩](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/2026_ICM_Problem_F_Results.pdf)

在 Kit 源仓库参见 `reports/robustness_protocol.md` 和 `reports/robustness_results.md`。A1、B1、C1、C2 有配套可运行示例。其余为可执行的研究设计，不能在赛稿中冒充已完成实验。
