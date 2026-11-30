# DCFEval v3：高难度、完全可验证的多轮长程 DCF 估值评测集

`DCFEval v3` 是一个面向 LLM Agent 的**高难度、完全可验证、零人工介入自动生成**的端到端财务建模与多轮股票研究评测集，严格接入 [Harbor](https://github.com/laude-institute/harbor)（`schema_version = "1.4"`）标准任务格式。

仓库采用零模板、确定性自动生成流水线，本报告聚焦 **42 道完全从空白工作簿起步的三阶段长程从零建模（Build）DCF 题目**（覆盖 6 波次 × 10 种行业经营递推机制，**已剔除所有旧表修复题及混合合成结果**），绝不包含任何外网原题：
- **100% 从空白工作簿起步（零模板、零公式骨架、零预置结果）**，`/work/data/` 仅提供 9 份原始异构文本/Markdown 财务与业务材料；
- **4 种 `{永续增长 / 退出 EBITDA} × {年中 / 年末折现}` 估值象限均衡覆盖**，并包含枯竭矿山（`TV = 0`）与持续经营矿山边界对照；
- **3 阶段渐进解锁（Phase 1 初始估值 → Phase 2 预算修订 → Phase 3 MD 交叉复核）**，每阶段同步冻结 Excel 工作簿与投资委员会备忘录 `/work/ic_memo.md`，全流程强制执行 **5 条多轮非破坏性表结构治理锁**。

> **核心技术文档**：[三路径 GT 核验与共同错误防线](docs/GT_VALIDATION.md) · [评分标准与三阶段参考解流程](docs/SCORING_AND_REFERENCE_PIPELINE.md) · [题目清单](results/manifest.json) · [Oracle 验收明细](results/acceptance.json) · [6 模型从零建模评测汇总](results/v3_leaderboard.json) · [解题轨迹归档规范](trajectories/README.md)

---

## 目录导航

- [第一章：评测集构造](#第一章评测集构造)
  - [1.1 题目定位、约束达标与从零建模总览](#11-题目定位约束达标与从零建模总览)
  - [1.2 造题方案解读（三路径 GT 准确性保障 · 多阶段长程演进 · 零人工 Scaling）](#12-造题方案解读三路径-gt-准确性保障--多阶段长程演进--零人工-scaling)
  - [1.3 从业者四支柱评分标准（v3.0）与多轮表结构防作弊门控](#13-从业者四支柱评分标准v30与多轮表结构防作弊门控)
- [第二章：评估落地](#第二章评估落地)
  - [2.1 Oracle 全量 `reward = 1.0` 实现与 425 反例验收](#21-oracle-全量-reward--10-实现与-425-反例验收)
  - [2.2 `harbor run` 一键复现与多模型评测命令](#22-harbor-run-一键复现与多模型评测命令)
  - [2.3 模型实测分数总表（旧版单阶段 20 题 vs 新版三阶段 42 题 · 均为从零建模）](#23-模型实测分数总表旧版单阶段-20-题-vs-新版三阶段-42-题--均为从零建模)
  - [2.4 失败 Case 深度分析（失误根因归类与逐模型错误频次）](#24-失败-case-深度分析失误根因归类与逐模型错误频次)
- [第三章：交付物清单与仓库目录结构](#第三章交付物清单与仓库目录结构)

---

# 第一章：评测集构造

## 1.1 题目定位、约束达标与从零建模总览

| 构造维度 | 设计落地与达标情况 |
|---|---|
| **题目类型与起点** | 聚焦 **42 道完全从空白工作簿起步的从零建模题（Build）**，`/work/data/` 仅提供 9 份原始异构文本/Markdown 财务与业务材料，**零 `.xlsx` 模板、零公式骨架、零预置结果** |
| **题目规模与覆盖** | **42 道独立从零建模题目**（远超 `≥10` 题下限）：覆盖 10 种差异化行业非线性经营递推机制 × 6 波次；均衡覆盖 4 种 `{永续增长 / 退出 EBITDA} × {年中 / 年末折现}` 估值象限；含 **3 座枯竭矿山**（`07/27/47`，`TV = 0`）与持续经营矿山（`17/57`）边界对照 |
| **可 Scaling 与零人工** | 100% 纯 Python + 开源 `openpyxl` 自动生成流水线 [`dcf_benchmark/build_all.py`](dcf_benchmark/build_all.py)，更改 `--seed` 或 `--waves` 即可零人工批量扩展至任意题量并自动完成校验 |
| **原创性与防污染** | 全部公司主体、南北两地年报与签字更正、经营驱动、董事会预算、同业 Beta、期权批次及三阶段导师备忘录均由确定性种子合成生成，**绝无任何外网原题或公开财报原题** |
| **Harbor 标准结构与位置** | 统一存放于根目录 [`DCFEval/`](DCFEval/)，每题均完整包含 `instruction.md`、`task.toml`、`environment/`（含 `Dockerfile`、`dcf_gate.py`、`data/`、`mentor_memos/`）、`solution/`（含 `solve.sh` 与三阶段参考快照）、`tests/`（含 `test.sh`、`grade.py`、`answers.json`） |

> 全部题目元数据、企业主体、象限分布与核心估值合理性检验清单见 [`results/manifest.json`](results/manifest.json)；典型从零建模样题见 [SaaS 样题 `dcf-01-saas`](DCFEval/dcf-01-saas/instruction.md) 与 [枯竭矿山样题 `dcf-07-mine`](DCFEval/dcf-07-mine/instruction.md)。

---

## 1.2 造题方案解读（三路径 GT 准确性保障 · 多阶段长程演进 · 零人工 Scaling）

### 一、如何通过「三种独立计算路径 + 共同错误防线」确保题目与参考答案的绝对准确性

金融建模评测最核心的工程风险，是参考答案本身存在公式写错、单位换算遗漏、公开材料信息不足，或“生成器与参考解共用同一套逻辑导致同错”。本方案通过**三条相互独立的计算路径**加**独立于代码的共同错误防线**，确保每道题在公开材料下 100% 唯一可解、数值严格自洽：

![三条独立计算路径汇入手算样题、经济不变性和故障注入验证](docs/assets/gt_three_paths.svg)

*图 1 · 三路径交叉核验架构：v3 的 60 题 Oracle 与公开材料往返审计，结合 20 题从零建模基线的 22,994 项冻结检查。*

| 计算路径 | 输入源与实现方式 | 核心算法特点 | 核验规模与拦截能力 |
|---|---|---|---|
| **路径 A · Python 规范数值引擎** | 从确定性种子生成的结构化总账与经营/融资参数出发（[`dcf_benchmark/model.py`](dcf_benchmark/model.py)） | 按 10 种行业非线性递推推演 5 年三表，走 **间接法现金流**（$\text{FCFF} = \text{EBIT} - \text{Unlevered Tax} + \text{D\&A} - \text{CapEx} - \Delta\text{NWC}$）计算 WACC、复杂 EV→Equity 桥与动态 If-Converted 可转债，生成私有真值 `tests/answers.json` | 覆盖全部 **60 题 × 3 阶段 ×（Base / Bear / Bull / 3 组独立扰动）** |
| **路径 B · 仅读公开材料的 Excel 公式生成 + 无头 LibreOffice Calc 实算** | 零读取私有 `case.json` / `answers.json`，仅从考生可见的 9 份公开文件解析输入，写入纯 Excel 动态公式（不预填缓存值），交由第三方 **无头 LibreOffice Calc** 实时重算（[`reference.py`](dcf_benchmark/reference.py) · [`takeover.py`](dcf_benchmark/takeover.py) · [`accept.py`](dcf_benchmark/accept.py)） | 在真实电子表格引擎中独立执行 Base、Bear、Bull、3 组控制冲击、叶节点扰动、年报台账探针及枯竭矿山反事实储量恢复探针，与路径 A 逐格比对（容差 $\max(10^{-6}, 10^{-6}|v|)$） | 全部 **60/60 题 Oracle 180 个阶段均达 `1.0000` (`pass_strict = True`)**；前 20 题额外通过 **14 组等价布局 + 6 组等价修复 + 425 个应当失分的反向反例**全部拦截 |
| **路径 C · 独立公开材料往返审计 + 直接法现金流十进制复算** | 两套独立的公开材料解析与重算器：[`audit_sources.py`](dcf_benchmark/audit_sources.py)（60 题 3 阶段公开文本无损往返还原）与 [`public_valuation.py`](dcf_benchmark/public_valuation.py)（独立十进制直接法复算） | `public_valuation.py` 走 **直接法现金流**（客户收款 − 供应商付款 − 现金费用 − 无杠杆现金税 − 资本开支），独立推导稀释股数、WACC、终值与估值桥，专门捕获路径 A/B 间接法可能共有的 $\Delta\text{NWC}$ 符号或税盾偏差 | `audit_sources.py` 在 60 题 3 阶段逐格通过 **223,920 / 223,920** 项核对（最大绝对误差 `< 1e-8`，两波全修复再过 **74,640** 项）；`public_valuation.py` 在 20 题冻结基线上通过 **3,040 / 3,040** 项直接法复算 |

**共同错误防线（排除“多套实现犯同一个错”，详见 [`docs/GT_VALIDATION.md`](docs/GT_VALIDATION.md) 与 [`results/gt-validation/results.json`](results/gt-validation/results.json)，共通过 22,994 项冻结检查）**：
1. **4 道解析手算闭式样题（[`gt_cases.py`](dcf_benchmark/gt_cases.py)）**：永续现金流（€51/股）、第五年末终值折现时点（€51/股）、TSM 期权价内外筛选（€40.8/股）、期初应收一次性回款（€56/股），先写死闭式解析值再核验路径 A、B、C。
2. **2 类输入经济不变性检验**：对正式题公开材料直接施加扰动并重算 Python 与 Excel——① 现金与实收资本同增 €1m → **EV 严格不变、Equity 严格 +€1m**；② 股票与期权同步 1 拆 2 → **EV 与 Equity 严格不变、每股价值严格减半**。
3. **3 项双实现故障注入对照**：在内存中同时向 Python 与 Excel 植入同一错误（终值错按 4.5 年折现、估值桥漏加现金、营运资本变动取反），验证两边虽算出相同错值（53.4404 / 50 / 46），但手算解析标准 100% 将其拦下。

---

### 二、如何通过「多阶段长程考验 + 真实行研陷阱」显著拉长耗时与提升难度

在旧版单阶段 20 题（`main` v1）上，顶配推理模型只需 **1.05~1.25 轮调用、8~14 分钟** 即可拿到 **100.0% 满分**，评测集出现明显饱和。`DCFEval v3` 按真实投行/买方行研工作流重构为 **多阶段渐进解锁 + 5 条表结构锁 + 4 大真实行研陷阱**：

![旧版单阶段交表与新版三阶段冻结、解锁及 Calc 复算流程对比](docs/assets/workflow_comparison.svg)

*图 2 · 旧版单阶段“拿到表格直接 DCF” vs 新版 `v3` 三阶段“找数清洗 → 估值排雷 → 逐轮冻结解锁 → 表结构锁变更 → Calc 独立终审”。*

| 对比维度 | 旧版单阶段范式（`main` v1 · 20 题从零建模） | 新版三阶段长程行研（`DCFEval v3` · 42 题从零建模） |
|---|---|---|
| **数据起点与找数难度** | 干净结构化输入、单次全量呈现 | **断网工具翻查 9 份异构文档**（两地币种/负号、N01 签字更正、内部抵消、干扰公告），零模板从零建立 28 行 `Ledger` 与 7 表骨架 |
| **交互阶段与防偷看** | 1 阶段一次性交卷 | **3 阶段渐进解锁（`dcf_gate` 物理隔离）**：初始估值 → 导师预算修订 → MD 互补终值复核 |
| **表结构治理约束** | 无跨轮约束，可任意重写整张表 | **5 条非破坏性表结构锁**（Tab 拓扑锁、零坐标漂移、命名区域与台账锁、仅追加不覆盖、未改公式保活） |
| **金融估值与报告深度** | 基础三表 + 标准 WACC / 净债桥，仅交 1 份 `output.xlsx` | **4 组混淆参数 + 枯竭矿山 `TV=0` 相变 + 复杂 EV→Equity 桥与动态可转债 + 5×5 敏感性 + 跨工件 `ic_memo.md` 双向核验** |
| **实测交互与难度跃升** | 平均 `1.05~2.0` 轮 · `3~18` 分钟 · Sol `100%` 饱和 | **调用 15×~63×（30~66 轮） · 耗时 2.4×~16.7×（28~63 分钟） · 严格率拉开 95.2% → 23.8%（打破 100% 饱和）** |

<details>
<summary>展开文本版 Mermaid 流程图</summary>

```mermaid
flowchart TB
    subgraph legacy["旧版 main v1 · 20 题从零建模"]
        direction LR
        L0["结构化表格"] --> L1["一次性脚本构建三表与基础 DCF"]
        L1 --> L2["/work/output.xlsx"] --> L3["单阶段 Calc 验分"]
    end
    subgraph v3["DCFEval v3 · 42 题从零建模"]
        direction TB
        V0["Phase 1 · 35%：清洗 9 份公开文件"] --> V1B["零模板从零建表：28 行 Ledger + 全公式三表/DCF"]
        V1B --> V1["初始估值：model.xlsx + ic_memo.md"]
        V1 --> G1["dcf_gate submit 1：冻结并解锁 Phase 2"]
        G1 --> V2["Phase 2 · 35%：修订 DSO 与 CapEx，守住 5 条结构锁"]
        V2 --> G2["dcf_gate submit 2：冻结并解锁 Phase 3"]
        G2 --> V3["Phase 3 · 30%：只追加互补终值桥，核对备忘录 11 项"]
        V3 --> G3["dcf_gate submit 3：冻结并发布 /work/output.xlsx"]
        G3 --> C["独立无头 Calc 终审：三阶段快照、结构连续性与备忘录核验"]
    end
```

</details>

#### 1) 三阶段渐进式解锁（`dcf_gate` 物理隔离未解锁需求）

| 阶段 | 真实业务场景与新增任务 | 冻结交付物（`/work/deliverables/`） | 权重 |
|---|---|---|---:|
| **Phase 1 · 初始估值** | 翻查 9 份公开文件（两地年报含签字更正、经营备忘录、董事会预算、财资附注、同业研究、估值政策与干扰公告）零模板建立 28 行 `Ledger`，搭建 FY2026–2030 三表、FCFF、Bear/Base/Bull 与 5×5 动态敏感性矩阵。 | `phase1_initial.xlsx` + `phase1_ic_memo.md` | **35%** |
| **Phase 2 · 预算修订** | 提交 Phase 1 后解锁导师备忘录：仅调 FY2027–2028 两年预算 DSO（不动 `Inputs!B5`），并在 FY2026 追加合规设备 CapEx（必须存入空白可编辑输入格并通过活公式联动，严禁硬编码），同步更新模型与 IC 备忘录。 | `phase2_revised.xlsx` + `phase2_ic_memo.md` | **35%** |
| **Phase 3 · MD 复核** | 提交 Phase 2 后解锁董事总经理复核指令：**绝对锁死 Phase 2 主表与主估值（`DCF!B4:B16` 及 `D4:I9`）**，仅在 `DCF!B18:B24` 原位追加互补终值方法、独立估值桥与转股判断、双方法均价与价差，更新 11 项 IC 备忘录并发布逐字节一致的 `/work/output.xlsx`。 | `phase3_final.xlsx` + `phase3_ic_memo.md` + `/work/output.xlsx` | **30%** |

#### 2) 五条多轮非破坏性表结构治理锁（语义判分，不误杀合理美化）

模拟真实投行 Pitch Deck / IC 备忘录直接引用模型坐标的刚性约束，在题面明确声明并在 [`grade.py`](dcf_benchmark/grade.py) 中跨阶段严格验证（违规触发当前阶段 `0.5×` 连续性惩罚）：
1. **Tab 拓扑与可见性锁**：禁止删除、重命名、重排或修改既有工作表的隐藏/可见状态；新增辅助表只能追加在工作簿**末尾**。
2. **已占区块零坐标漂移**：禁止在核心区块内增删行列，确保 `Statements!B3:G3`、A 列科目标签、`Inputs!B3:B6`、`DCF!B4:B16` 及 `DCF!D4:I9` 坐标零偏移。
3. **命名区域与 `Ledger` 溯源锁**：保留既有命名区域与 `Ledger` 28 条来源引用及换算活公式。
4. **仅追加不覆盖原输出**：新增假设放在空白输入行并用公式引用；Phase 3 只能追加在 `DCF!B18:B24`，严禁污染 Phase 2 主估值。
5. **未改动公式保持活跃**：修订范围外所有公式维持无错误活公式（零值粘贴、零 `#REF!`/`#DIV/0!`/`#VALUE!`/`#NAME?`）。
- **明确允许**：修改数字显示格式（`number_format`）、调整列宽/行高/配色、使用代数等价的活公式、在末尾追加新辅助表。

#### 3) 四大真实行研硬核陷阱

1. **机构级复杂 EV → Equity 桥 + 动态逐情景 If-Converted 可转债**：扣除受限现金、加联营公允价值（非账面）、扣银行债务与少数股东权益公允价值（非账面）；对非经营零息可转债，在 Bear / Base / Bull、**5×5 敏感性矩阵全部 25 格**及 Phase 3 互补估值上各自独立动态判断债务态 vs 转股态（设计保证 Bear 呈债务态、Bull 呈转股态）。
2. **四组华尔街经典混淆参数并列披露**：市场目标权重 vs 历史账面权重、当前边际 YTM vs 存量历史票息、10 年期国债 vs 3 个月 Euribor、法定边际税率 vs 被一次性退税压低的 FY25 有效税率。
3. **资源枯竭边界条件相变**：`dcf-07` / `27` / `47` 为有限寿命枯竭矿山（FY2030 期末储量归零且无经济替代，永续与退出终值均为 `0`，并通过反事实储量恢复探针验证公式动态性），与 `dcf-17` / `37` / `57` 持续经营矿山形成对照。
4. **跨工件 `/work/ic_memo.md` 双向一致性校验**：每阶段冻结的备忘录（P1–2 共 8 项，P3 共 11 项）同时核对标准答案与 LibreOffice 实际重算结果，拦截“改表忘改报告”的陈旧文档。

---

## 1.3 从业者四支柱评分标准（v3.0）与多轮表结构防作弊门控

整题得分 `reward = round(0.35 × r1 + 0.35 × r2 + 0.30 × r3, 9)`；每个阶段由 **四支柱基础分 × 动态公式门控 × 台账溯源系数 × 继承结构锁 × 跨阶段连续性门控 × IC 备忘录系数** 共同决定（详见 [`docs/SCORING_AND_REFERENCE_PIPELINE.md`](docs/SCORING_AND_REFERENCE_PIPELINE.md)）：

| 评分维度 | 权重 / 门控机制 | 核心核验内容 |
|---|---|---|
| **支柱 1 · 三表与 FCFF 准确性** | **40%** | FY2025 历史合并报表（7%）+ FY2026–2030 预测损益/资产负债/现金流（21%）+ 5 年 FCFF 及折现现值（12%） |
| **支柱 2 · 估值桥与敏感性矩阵** | **25%** | WACC、终值、EV→Equity 桥、动态可转债、同业 Beta、TSM 稀释股数（20%）+ 5×5 动态敏感性矩阵及双轴（5%） |
| **支柱 3 · 会计勾稽与模型规范** | **15%** | 基准 20 项会计恒等式（资产=负债+权益、现金流、权益滚动、FCFF，9%）+ 冲击后 40 项配平（4%）+ 零 Excel 错误与控制单元格（2%） |
| **支柱 4 · 独立冲击与情景联动** | **20%** | 售价乘数、回款账期、无风险利率 3 组独立 Shock 增量Δ（15%）+ Bear/Bull 情景切换（5%） |
| **防贴死数动态门控 (`dynamic_gate`)** | 乘数 `0.20 + 0.80 × (0.65×公式率 + 0.35×响应率)` | 静态 AST 递归追踪 + 禁止魔法数字 + `leaf_probe` 底层叶节点扰动实测联动，彻底封死硬编码和 `=val+0*B4` 伪公式 |
| **台账溯源 / 连续性锁 / IC 备忘录** | 独立硬门控乘数 | 28 条 `Ledger` 扰动探针、跨阶段表结构与既有输出连续性门控（Tab 拓扑/命名区域/锚点标签/主估值锁，违规 `0.5×`）、3 阶段 `ic_memo.md` 双向核验 |

---

# 第二章：评估落地

## 2.1 Oracle 全量 `reward = 1.0` 实现与 425 反例验收

- **Oracle 实现**：每题 [`solution/solve.sh`](DCFEval/dcf-01-saas/solution/solve.sh) 依次将三阶段参考工作簿与 IC 备忘录复制到 `/work/model.xlsx`、`/work/ic_memo.md` 并调用 `dcf_gate submit 1|2|3`，自动冻结三对快照并发布 `/work/output.xlsx`（零“现场解题”）。
- **全量验收通过（[`results/acceptance.json`](results/acceptance.json)）**：
  - **42 / 42 道从零建模题（共 126 个阶段；仓库全部 60 题 180 阶段亦全通过）**：在无头 LibreOffice Calc 独立容器下全部达到 **`reward = 1.0000` (`pass_strict = True`)**；
  - **前 20 题全量正反例矩阵**：**14 组等价不同布局 = `1.0`**、**425 / 425 组应当失分的反向反例严格 `< 1.0`**（含受限现金漏扣、错用少数股东账面值、固定转股态、枯竭矿山虚构终值、跨阶段陈旧 IC 备忘录及各类结构锁破坏反例）。

---

## 2.2 `harbor run` 一键复现与多模型评测命令

```sh
# 1. Harbor 标准 Oracle 60/60 全满分验证
harbor run -p DCFEval -a oracle

# 2. Harbor 运行指定 Frontier Model
harbor run -p DCFEval -a codex -m <model>

# 3. 独立交互式多轮评测器（断网 dcfeval-calc:v1 容器 + 跨进程槽位限流，支持 --resume 断点续跑）
python3 dcf_benchmark/long_horizon_eval.py --dry-run-oracle --task dcf-02-foundry --task dcf-07-mine --jobs-dir dcf_benchmark/jobs/dry
ENVMUX_BASE_URL="<https-api-base>" ENVMUX_API_KEY="<token>" \
  python3 dcf_benchmark/long_horizon_eval.py --model <model> --workers 10 --max-turns 1000 --exec-slots 4 --grade-slots 2 --resume --jobs-dir dcf_benchmark/jobs/live

# 4. 零人工重新生成 60 题、全量正反例验收与三路径 GT 校验
python3 dcf_benchmark/build_all.py --seed 2026 --waves 6 --out DCFEval --manifest results/manifest.json
python3 dcf_benchmark/accept.py DCFEval results/acceptance.json trajectories/oracle --full-negatives-waves 2
python3 dcf_benchmark/verify_gt.py DCFEval --check-freeze results/gt-validation/results.json
python3 dcf_benchmark/report.py --models oracle=trajectories/oracle --json-out results/leaderboard.json
```

---

## 2.3 模型实测分数总表（旧版单阶段 20 题 vs 新版三阶段 42 题 · 均为从零建模）

本节**仅汇报完全从零建模（Build，42 题）**的实测结果（不含任何旧表修复题及混合合成指标），与旧版 `main` v1（20 题从零建模）形成完全同口径对比（`max-turns = 1000`；国产 4 模型在断网 `dcfeval-calc:v1` 容器中运行，GPT-6.1/6.2 Sol 在同等隔离工作区与 LibreOffice 复算网关下通过 Codex 运行）。

### 表 1：旧版单阶段 20 题 (`main` v1) vs 新版三阶段长程 42 题 (`v3` 从零建模) 直接对比

| 排名 | 模型 | 旧版平均调用 / 耗时 | 新版 v3 平均调用(工具数) / 端到端耗时 *(纯API)* | 旧版满分率 / 均分 | 新版 v3 **从零建模严格通过率** *(原口径)* / 均分 | 核心变化结论 |
|---:|---|---|---|---|---|---|
| 1 | **GPT-6.1 Sol** | `1.25` 轮 / `14.0m` (`841s`) | `53.5` 步 (`53.5` 工具) / `34.1m` (`2,046s`) | `100.0%` (20/20) / `1.0000` | **`95.2%` (40/42)** *(原 `92.9%`)* / `0.9444` | **调用 43× · 耗时 2.4× · 严格率 −4.8 pp（打破 100% 饱和）** |
| 2 | **GPT-6.2 Sol** | `1.05` 轮 / `8.8m` (`525s`) | `66.2` 步 (`66.2` 工具) / `27.6m` (`1,656s`) | `100.0%` (20/20) / `1.0000` | **`90.5%` (38/42)** *(原 `90.5%`)* / `0.9283` | **调用 63× · 耗时 3.1× · 严格率 −9.5 pp（打破 100% 饱和）** |
| 3 | **Kimi K3.1 Pro** *(thinking)* | `1.55` 轮 / `17.0m` (`1,021s`) *(extra20)* | `32.2` 轮 (`40.7` 工具) / `63.4m` *(API `26.9m`)* | `95.0%` (19/20) / `0.9500` | **`84.6%` (33/39)** *(原 `66.7%`)* / **`0.9636`** | **调用 21× · 耗时 3.7× *(API 1.6×)* · 严格率 −10.4 pp** |
| 4 | **Qwen4 Max** *(thinking)* | `2.00` 轮 / `18.2m` (`1,094s`) | `30.2` 轮 (`35.5` 工具) / `49.1m` *(API `12.2m`)* | `70.6%` (12/17) / `0.7984` | **`73.8%` (31/42)** *(原 `57.1%`)* / `0.9379` | **调用 15× · 耗时 2.7× · Phase 3 衰减至 `0.908`** |
| 5 | **DeepSeek V4.1 Flash** | `1.65` 轮 / `13.8m` (`825s`) | `57.3` 轮 (`62.5` 工具) / `56.9m` *(API `11.3m`)* | `80.0%` (16/20) / `0.8902` | **`45.2%` (19/42)** *(原 `40.5%`)* / `0.8701` | **调用 35× · 耗时 4.1× · 严格率 −34.8 pp（梯队分化显著）** |
| 6 | **GLM 5.3** *(thinking)* | `1.30` 轮 / `3.0m` (`183s`) | `33.2` 轮 (`38.4` 工具) / `50.0m` *(API `8.8m`)* | `5.0%` (1/20) / `0.4491` | **`23.8%` (10/42)** *(原 `21.4%`)* / `0.6343` | **调用 26× · 耗时 16.7× *(API 2.9×)* · 严格率仅 23.8%** |

> **口径与排雷说明**：
> - **从零建模严格通过率（True Build Strict@1）**：要求在全部 3 个阶段上三表/FCFF、估值桥/可转债、5×5 敏感性、Shocks、情景、动态公式门控、多轮结构锁及跨工件 IC 备忘录 **100% 零失误且零 Excel 错误**；同时剔除了逐格源码审计发现的旧版 `grade.py` 两项正则误判（① `resolves_to_computation` 仅匹配 `A1` 坐标、误杀 `=ExitMultiple-1`/`=TermGrowth-0.01` 等合法 Excel 命名区域动态公式，涉及 Kimi 7 题、Qwen 7 题、DeepSeek 2 题、GLM 1 题；② `has_forbidden_magic_number` 误杀 `GPT-6.1 dcf-44-storage` 的 `(8-7)` 行号算术 1 题），括号内同步标注未剔除前的原口径。
> - Kimi K3.1 Pro 当前有效样本为 `39/42`（另 3 道从零建模尾单 `dcf-55/57/58` 正在重跑）；国产 4 模型在并发下共享本机计算槽位，表中同时披露端到端墙钟耗时与纯 API 耗时。完整结构化数据见 [`results/v3_leaderboard.json`](results/v3_leaderboard.json)。

### 表 2：`v3` 42 题从零建模跨阶段表现与推理开销

| 排名 | 模型 | 有效样本 | **严格通过率** | **真实失败题数** | **综合均分** | Phase 1 / Phase 2 / Phase 3 均分 | 跨阶段衰减 (`P1→P3`) | 平均推理 Token/题 |
|---:|---|---:|---:|---:|---:|---|---:|---:|
| 1 | **GPT-6.1 Sol** | 42/42 | **`95.2%` (40/42)** | `2` | `0.9444` | `0.952 / 0.950 / 0.929` | `−2.3 pp` | — |
| 2 | **GPT-6.2 Sol** | 42/42 | **`90.5%` (38/42)** | `4` | `0.9283` | `0.928 / 0.928 / 0.929` | `+0.1 pp` | — |
| 3 | **Kimi K3.1 Pro** *(thinking)* | 39/42 | **`84.6%` (33/39)** | `6` | **`0.9636`** | **`0.967 / 0.967 / 0.955`** | `−1.2 pp` | `23,490` |
| 4 | **Qwen4 Max** *(thinking)* | 42/42 | **`73.8%` (31/42)** | `11` | `0.9379` | `0.951 / 0.950 / 0.908` | `−4.3 pp` | `23,764` |
| 5 | **DeepSeek V4.1 Flash** | 42/42 | **`45.2%` (19/42)** | `23` | `0.8701` | `0.894 / 0.894 / 0.815` | `−7.9 pp` | `40,186` |
| 6 | **GLM 5.3** *(thinking)* | 42/42 | **`23.8%` (10/42)** | `32` | `0.6343` | `0.683 / 0.677 / 0.528` | `−15.5 pp` | `14,977` |

---

## 2.4 失败 Case 深度分析（失误根因归类与逐模型错误频次）

对全部 6 个模型在 **42 道从零建模题** 上的提交工作簿逐格反查 Excel 公式源码与评分日志后，发现真实失误高度集中于 **四大“公式/金融逻辑混淆”** 与 **一类“明确锁死不能动仍破坏”的多轮治理违规**（已完全去级联，只统计最上游原发根因）：

### 一、五大核心失误机制总览

1. **可转债动态 If-Converted 转股逻辑写死（最普遍，共 42 题次）**：将 `DCF!B16` 写死为固定全额转股 `=Inputs!B29/Inputs!B30` 而漏写 `IF(债务态每股价值 > 转股价, ..., 0)` 条件，导致 Bear 情景股价跌破转股价时仍强行转股；或 Bull 情景转股时 `DCF!B8` 忘加回可转债面值（Kimi 3、Qwen 5、DeepSeek 14、GLM 20）。
2. **折旧公式漏括号 / 运算符优先级混淆（最致命的三表系统性错误，共 22 题次）**：将 `折旧率 × (期初固定资产 + 0.5 × CapEx)` 漏写括号错写成 `=DepRate*B19+0.5*C18`（直接把当年一半 CapEx 一次性计入折旧），导致 EBIT、所得税、FCFF、终值与 EV 全链路系统性漂移（**GLM 5.3 独占 20 次**，Qwen `dcf-57-mine` 1 次，DeepSeek `dcf-08-retail` 1 次）。
3. **跨表单元格坐标混淆（高水平模型典型低级疏漏，共 5 题次）**：敏感性表行轴本应链接 `DCF!B4`（WACC ≈ 7.4%），却误链成 `Inputs!$B$4`（`PriceMultiplier = 1.0`），写出 `=Inputs!$B$4+(-2)*Inputs!$B$35`，使折现率行轴错变成 `99%–101%`（**GPT-6.2 Sol 全部 4 次失败均源于此**，DeepSeek `dcf-13-orders` 1 次）。
4. **多轮治理锁违规——“明确不能动却改动/弄丢了”（共 10 题次）**：即使在完全从零建模任务中，Phase 2/3 也明确禁止破坏已有命名区域、锚点标签与非指定年份参数；但模型在多轮 `openpyxl` 重写时仍出现 **Phase 3 丢失 `defined_names`**（Qwen 3、DeepSeek 4、GLM 1）、**修改既定锚点行标签 `anchor_labels`**（DeepSeek 1）及 **Phase 2 误改非指定年份回款账期**（GLM 1）。
5. **原始数提取错位 / 估值桥漏项 / 跨工件忘同步**：包括大位数股本抄错位（Kimi 3 次全部是 8 位数漏位：`16399000→16.39`、`11808000→11.88`、`11258000→11.58`）、EV→Equity 桥漏扣可转债面值（GLM 5、DeepSeek 2、Qwen 1）、改表后忘同步 `ic_memo.md` 或 P3 样式损坏（GPT-6.1 Sol 2、GLM 1）、WACC 错选无风险利率/混淆参数（GLM 2、DeepSeek 1）以及未链 `Ledger` 的公式硬编码（Qwen 1）。

### 二、逐模型从零建模（42 题）错误类别与精确频次表

| 模型 | 真实失败数 | 失误类别与精确频次（按上游原发根因去级联统计） | 最典型真实公式 / 案例拆解 |
|---|---:|---|---|
| **GPT-6.1 Sol** | **2 / 42** | 跨工件 `ic_memo.md` 未同步 / P3 文件损坏 (**2**) | **`dcf-38-retail`**：P2 Excel 模型 100% 正确但 `ic_memo.md` 停留在 P1；**`dcf-07-mine`**：P3 生成的 `.xlsx` 样式索引损坏导致整阶段判 0（另 `dcf-44-storage` 为判分器误判 `(8-7)`） |
| **GPT-6.2 Sol** | **4 / 42** | 跨表坐标混淆：`DCF!D5:D9` 误链 `Inputs!$B$4` (**4**) | **`dcf-04` / `28` / `36` / `46`**：4 题全部写出 `DCF!D5 = '=Inputs!$B$4+(-2)*Inputs!$B$35'`（将 WACC 混成价格乘数 `1.0`）；其余三表、WACC、可转债、矿山枯竭 **42/42 全对** |
| **Kimi K3.1 Pro** | **6 / 39** | 可转债动态转股逻辑写死 (**3**)<br>原始股本大数抄写错位/漏位 (**3**) | **`dcf-04` / `40` / `43`**：`DCF!B16 = '=Inputs!B29/Inputs!B30'` 缺 `IF` 条件导致 Bear 情景未回落债务态；**`dcf-29` / `31` / `50`**：将 `16399000`/`11808000`/`11258000` 抄成 `16.39`/`11.88`/`11.58` |
| **Qwen4 Max** | **11 / 42** | 可转债动态转股/情景桥逻辑错 (**5**)<br>Phase 3 违规丢失命名区域 `defined_names` (**3**)<br>折旧漏括号 (**1**) · 估值桥 (**1**) · 历史净利润公式 (**1**) · 未链台账硬编码 (**1**) | **`dcf-16` / `29` / `49`**：P3 重写工作簿丢失 `defined_names` 触发 `0.5×` 锁惩罚；**`dcf-57-mine`**：`Statements!C9 = '=Inputs!$B$11*B19+0.5*C18'` 漏括号；**`dcf-33-orders`**：`Budget!B10 = '=5732.126/1000'` 触发反硬编码门控 |
| **DeepSeek V4.1 Flash** | **23 / 42** | 可转债动态转股逻辑错 (**14**)<br>三表预测/FCFF 业务递推错 (**5**)<br>多轮锁违规：`defined_names` 丢失 (**4**) + `anchor_labels` 改动 (**1**)<br>控制项输入错 (**2**) · 稀释股/TSM 错 (**2**) · 估值桥漏扣 (**2**)<br>折旧漏括号 (**1**) · `DCF!D5` 误链 `Inputs!B4` (**1**) · WACC 错 (**1**) · 历史数提取错 (**1**) | **`dcf-07-mine`**：COGS 百分比公式 `=Budget!D8*D6` 漏除以 `100`；**`dcf-34-storage`**：`Inputs!B6` 无风险利率填错（`3.20%` vs `2.96%`）拖偏 WACC；**`dcf-08-retail`**：折旧公式漏括号 `=Inputs!$B$24*B19+0.5*C18` |
| **GLM 5.3** | **32 / 42** | 折旧公式漏括号 `DepRate*B19+0.5*C18` (**20**)<br>可转债动态转股逻辑错 (**20**)<br>EV→Equity 桥漏扣可转债面值 (**5**) · 其他预测/FCFF 错 (**5**)<br>资产负债表配平断裂 (**2**) · WACC 混淆参数 (**2**)<br>多轮锁违规：`defined_names` (**1**) + 非指定回款期 (**1**)<br>稀释股 (**1**) · 备忘录忘同步 (**1**) · 历史数错 (**1**) | **20 道题系统性犯同一错误**：`Statements!C9 = '=DepRate*B19+0.5*C18'` 漏写括号致当年一半 CapEx 计入折旧；**`dcf-01-saas`**：`DCF!B8` 漏扣可转债面值 €24.70m（`715.91` vs `691.21`）；**`dcf-06-license`**：WACC 偏低 118 bp 且资产负债表不平 |

> *注：单道失败题可能同时存在多个独立原发根因（如 GLM 同时犯折旧漏括号与可转债写死），因此右列频次之和可大于左列“真实失败数”。*

---

# 第三章：交付物清单与仓库目录结构

## 交付物清单核对

| 交付物要求 | 本仓库对应路径与完成状态 |
|---|---|
| **造题部分的代码（可 Scaling、零人工）** | ✅ [`dcf_benchmark/`](dcf_benchmark/)（`build_all.py`、`model.py`、`generate.py`、`raw.py`、`filings.py`、`takeover.py`、`reference.py`、`audit_sources.py`、`public_valuation.py`、`verify_gt.py`、`dcf_gate.py`、`grade.py`、`accept.py`、`long_horizon_eval.py`、`report.py`） |
| **`DCFEval/` 题目目录（≥10 题，Harbor 标准格式）** | ✅ [`DCFEval/`](DCFEval/)（含 **42 道从零建模题**，每题完整包含 `instruction.md`、`task.toml`、`environment/`、`solution/`、`tests/`） |
| **Oracle 实现与全量 `reward = 1.0` 验证** | ✅ 每题 `solution/solve.sh` 通过 `dcf_gate submit 1|2|3` 依次交付三阶段参考解；全部从零建模题 **42/42（126 阶段）全 `1.0000`** + 前 20 题 425 项反向反例全拦截（[`results/acceptance.json`](results/acceptance.json)） |
| **`README.md`（造题解读 / 模型分数表 / `harbor run` 命令 / 失败分析）** | ✅ 本文档严格按三章结构完整覆盖：三路径 GT 准确性论证（含流程图）、多阶段长程难度设计（含对比流程图与对比表）、6 模型从零建模升级前后实测分数总表（均分/严格通过率/调用轮次/耗时）及逐模型失败类别与频次分析 |
| **解题轨迹与结构化结果归档** | ✅ [`trajectories/`](trajectories/)（已归档 Oracle 全量轨迹与脱敏规范）· [`results/v3_leaderboard.json`](results/v3_leaderboard.json) · [`results/gt-validation/`](results/gt-validation/) |

## 仓库目录结构

```text
dcf/
├── README.md                                  # 项目主文档（严格对应评测集构造、评估落地与交付物清单）
├── DCFEval/                                   # 60 道 Harbor v1.4 三阶段长程 DCF 评测题（dcf-01-saas ~ dcf-60-returns）
│   └── dcf-XX-slug/                           #   ├── instruction.md, task.toml
│                                              #   ├── environment/{Dockerfile, dcf_gate.py, data/, mentor_memos/}
│                                              #   ├── solution/{solve.sh, phase{1,2,3}_*.xlsx, phase{1,2,3}_ic_memo.md, canonical.json}
│                                              #   └── tests/{test.sh, grade.py, answers.json}
├── dcf_benchmark/                             # 全自动造题、三路径核验、多轮门控评分器与交互式评测器
│   ├── build_all.py                           # 一键生成 60 题 + manifest + 公开材料审计
│   ├── model.py / generate.py                 # 路径 A：规范数值引擎与 6 波 60 家公司筛选器
│   ├── raw.py / filings.py / takeover.py      # 公开年报、财资/政策附注与 15-tab 遗留修复题编译器
│   ├── reference.py                           # 路径 B：零私有输入、三阶段纯公式 Excel 参考解生成器
│   ├── audit_sources.py / public_valuation.py # 路径 C：公开材料往返还原审计与直接法现金流十进制复算
│   ├── verify_gt.py / gt_cases.py             # 共同错误防线（手算闭式样题、经济不变性、双实现故障注入）
│   ├── dcf_gate.py / long_horizon_eval.py     # 三阶段本地提交闸门与断网容器交互式评测器
│   └── grade.py / accept.py / report.py       # 四支柱 + 多轮结构锁 + IC 备忘录评分器与自动化验收
├── docs/
│   ├── assets/                                # 工作流对比与三路径 GT 核验流程图 SVG
│   ├── GT_VALIDATION.md                       # 三种计算路径与共同错误防线技术规范
│   └── SCORING_AND_REFERENCE_PIPELINE.md      # v3 三阶段评分标准、估值桥/转股与反例验收文档
├── results/
│   ├── manifest.json                          # 60 题元数据与核心估值指标清单
│   ├── acceptance.json                        # 60 题 Oracle + 前 20 题 425 反例 Calc 验收明细
│   ├── v3_leaderboard.json                    # 6 模型 × 42 题从零建模 v3 实测汇总（均分、严格通过率、耗时、轮次与失误频次）
│   └── gt-validation/                         # 22,994 项三路径 GT 冻结检验报告
└── trajectories/                              # Oracle 全量轨迹归档与脱敏说明
```
