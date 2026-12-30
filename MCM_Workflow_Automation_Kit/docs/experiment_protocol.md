# 先确认可比性，再读分数

在产生分数的程序中写出 `reports/experiment_protocol.json`，与 `reports/model_ladder.csv` 共用题号和梯级。不要从基线复制一份指纹给所有候选。一个没有建模任务的子问无需这份记录。纯描述、无可比较基线时在阶梯用 `n/a` 并给出理由。

## 两种比较

- `forecast` 用于时序预测。每折报信息截止、评估起止和每级四种信息的**实际最晚可用时点**，包括权重、标准化、阈值、区间与总量修正。统一选用年度、排序后的事件序号或 UTC 时间戳。若赛前与赛后同年，改用更细的时间尺度。训练或校准完全没有发生时，明确填 `null`。首折不得借用后续数据。
- `paired` 用于同输入的静态或机理比较，省掉所有时点字段。各级的 `test_id` 由实际评估样本或情景（含权重）排序后取散列。`pool` 填一致的约束或归一化政策，无则填 `none`。若政策本身就是干预，按不同协议分别报告，不混成同一阶梯。
- 所有记录包含输入版本、从项目根运行的命令、统一单位、每折每级的证据。`checks` 只列确实使用的附加分析，无则写空列表。一个任务可叠加多项。配置里的 `experiment_protocol_file` 指向上述文件，新题默认启用。旧工程可补上同一配置及文件。草稿缺失会提醒，终稿须修复。

下例是格式示意，数值和标识须由项目实际计算替换。

```json
{
  "R1": {
    "version": "panel-v2", "command": "python scripts/run_all.py", "unit": "medals",
    "design": "forecast", "checks": ["interval"],
    "interval": {"kind": "PI", "target": "observation", "method": "earlier fold absolute errors", "level": 0.95},
    "folds": [{
      "id": "2024", "as_of": 2023, "test_start": 2024, "test_end": 2024,
      "runs": {
        "0": {"test_id": "cohort-v3", "unit": "medals", "pool": "lag", "train_until": null, "calibration_until": null, "features_until": 2020, "post_until": 2020},
        "1": {"test_id": "cohort-v3", "unit": "medals", "pool": "lag", "train_until": 2020, "calibration_until": 2020, "features_until": 2023, "post_until": 2020}
      }
    }]
  }
}
```

## 针对论文主张，补最小证据

将下列对象按需放入题号下，与 `folds` 同级。每项保留原始计算路径。不同方程或方法较多时记录各自复算位置和全组最大误差，必要时拆分题号。

| 声称 | 字段与人工复核 |
| --- | --- |
| `interval` | `kind` 和 `target` 配对 CI/parameter 或 PI/observation，给出 `method`、小数 `level`。标清对象和单位，检查覆盖率分母、校准样本及相关性。标准差或标准误只按其定义标注。 |
| `test` | `null`、`assumptions`、`family`、筛选前整数 `size`、`correction`、`selection` 为 fixed 或 searched。搜索过断点、变量或模型时另给 `selection_adjustment`，说明如何在零假设下重复筛选或留独立样本。另报效应区间及不支持的因果主张。 |
| `ode` | `lhs_unit`、`rhs_unit` 均先化成同一单位，核对方程每一项。填 `initial`、`boundary`（纯初值问题说明无空间边界）、`scheme`、正数 `step`、`half_step_delta` 与 `half_step_delta_tol`，后两者同为决策指标的绝对变化单位。检查守恒和极限。 |
| `milp` | `solver_status` 为 optimal 或 feasible，后者不得称最优。`recheck` 指明如何将解代回原约束。报非负 `max_violation`、`max_integer_error` 及各自加 `_tol` 后缀的容差。时间上限时核对可行解、界与 gap，舍入后再算一次。 |

容差由测量精度或改变决策所需的最小差异预定。程序只核对申报的证据，不执行其中的命令，不能证实漏报的分析、自动推导量纲或验证输入何时发布。复核者须独立抽取原始行和模型方程，并将测试期标签隐藏后再生成预测。
