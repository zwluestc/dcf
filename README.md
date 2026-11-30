# DCFEval v3：高难度、完全可验证的多轮长程 DCF 估值评测集

`DCFEval v3` 是一个面向 LLM Agent 的**高难度、完全可验证、零人工介入自动生成**的端到端财务建模与多轮股票研究评测集，严格接入 [Harbor](https://github.com/laude-institute/harbor)（`schema_version = "1.4"`）标准任务格式。

仓库包含 **60 道完全原创、确定性自动生成的三阶段长程 DCF 委托题目**（`DCFEval/dcf-01-saas` 至 `DCFEval/dcf-60-returns`，6 波次 × 10 种行业经营递推机制），绝不包含任何外网原题：
- **42 题完全从空白工作簿起步的从零建模（Build，70%）**，无任何 `.xlsx` 模板、公式骨架或预置结果；另含 **18 题 15-tab 遗留分析模型修复（Repair，30%）** 用于对比考察真实投行接手旧表的能力；
- **4 种 `{永续增长 / 退出 EBITDA} × {年中 / 年末折现}` 估值象限严格均衡（各 15 题）**；
- **3 阶段渐进解锁（Phase 1 初始估值 → Phase 2 预算修订 → Phase 3 MD 交叉复核）**，每阶段同步冻结 Excel 工作簿与投资委员会备忘录 `/work/ic_memo.md`，全流程强制执行 **5 条多轮非破坏性表结构治理锁**。

> **核心技术文档**：[三路径 GT 核验与共同错误防线](docs/GT_VALIDATION.md) · [评分标准与三阶段参考解流程](docs/SCORING_AND_REFERENCE_PIPELINE.md) · [60 题清单](results/manifest.json) · [60 题验收明细](results/acceptance.json) · [6 模型 v3 评测汇总](results/v3_leaderboard.json) · [解题轨迹归档规范](trajectories/README.md)

---

## 目录导航

- [第一章：评测集构造](#第一章评测集构造)
  - [1.1 题目定位、约束达标与 60 题总览](#11-题目定位约束达标与-60-题总览)
  - [1.2 造题方案解读（三路径 GT 准确性保障 · 多阶段长程演进 · 零人工 Scaling）](#12-造题方案解读三路径-gt-准确性保障--多阶段长程演进--零人工-scaling)
  - [1.3 从业者四支柱评分标准（v3.0）与多轮表结构防作弊门控](#13-从业者四支柱评分标准v30与多轮表结构防作弊门控)
- [第二章：评估落地](#第二章评估落地)
  - [2.1 Oracle 60/60 全量 `reward = 1.0` 实现与 425 反例验收](#21-oracle-6060-全量-reward--10-实现与-425-反例验收)
  - [2.2 `harbor run` 一键复现与多模型评测命令](#22-harbor-run-一键复现与多模型评测命令)
  - [2.3 模型实测分数总表（旧版单阶段 20 题 vs 新版三阶段 60 题 · Build vs Repair）](#23-模型实测分数总表旧版单阶段-20-题-vs-新版三阶段-60-题--build-vs-repair)
  - [2.4 失败 Case 深度分析（跨模型失误归因与典型案例）](#24-失败-case-深度分析跨模型失误归因与典型案例)
- [第三章：交付物清单与仓库目录结构](#第三章交付物清单与仓库目录结构)

---

# 第一章：评测集构造

## 1.1 题目定位、约束达标与 60 题总览

| 构造维度 | 设计落地与达标情况 |
|---|---|
| **题目类型与起点** | 共 **60 题**：其中 **42 题（70%）要求从空白工作簿完全从零构建（Build）**，`/work/data/` 仅提供 9 份原始异构文本/Markdown 财务与业务材料，**零 `.xlsx` 模板、零公式骨架、零预置结果**；另配 **18 题（30%）真实投行 15-tab 遗留工作簿修复（Repair）** 形成对照 |
| **题目规模与覆盖** | **60 道独立题目**（远超 `≥10` 题下限）：10 种差异化行业非线性经营递推机制 × 6 波次；4 种 `{永续增长 / 退出 EBITDA} × {年中 / 年末折现}` 估值象限严格均衡（各 **15 题**）；含 **3 座枯竭矿山**（`07/27/47`，`TV = 0`）与 **3 座持续经营矿山**（`17/37/57`）边界对照 |
| **可 Scaling 与零人工** | 100% 纯 Python + 开源 `openpyxl` 自动生成流水线 [`dcf_benchmark/build_all.py`](dcf_benchmark/build_all.py)，更改 `--seed` 或 `--waves` 即可零人工批量扩展至任意题量并自动完成校验 |
| **原创性与防污染** | 全部 60 家公司主体、南北两地年报与签字更正、经营驱动、董事会预算、同业 Beta、期权批次及三阶段导师备忘录均由确定性种子合成生成，**绝无任何外网原题或公开财报原题** |
| **Harbor 标准结构与位置** | 统一存放于根目录 [`DCFEval/`](DCFEval/)，每题均完整包含 `instruction.md`、`task.toml`、`environment/`（含 `Dockerfile`、`dcf_gate.py`、`data/`、`mentor_memos/`）、`solution/`（含 `solve.sh` 与三阶段参考快照）、`tests/`（含 `test.sh`、`grade.py`、`answers.json`） |

> 全部 60 题元数据、企业主体、象限分布与核心估值合理性检验清单见 [`results/manifest.json`](results/manifest.json)；典型样题见 [从零建模样题 `dcf-01-saas`](DCFEval/dcf-01-saas/instruction.md)、[遗留修复样题 `dcf-02-foundry`](DCFEval/dcf-02-foundry/instruction.md) 与 [枯竭矿山样题 `dcf-07-mine`](DCFEval/dcf-07-mine/instruction.md)。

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

| 对比维度 | 旧版单阶段范式（`main` v1 · 20 题） | 新版三阶段长程行研（`DCFEval v3` · 60 题） |
|---|---|---|
| **数据起点与找数难度** | 干净结构化输入、单次全量呈现 | **断网工具翻查 9 份异构文档**（两地币种/负号、N01 签字更正、内部抵消、干扰公告）+ **30% 接手 15-tab 遗留错误旧表** |
| **交互阶段与防偷看** | 1 阶段一次性交卷 | **3 阶段渐进解锁（`dcf_gate` 物理隔离）**：初始估值 → 导师预算修订 → MD 互补终值复核 |
| **表结构治理约束** | 无跨轮约束，可任意重写整张表 | **5 条非破坏性表结构锁**（Tab 拓扑锁、零坐标漂移、命名区域与台账锁、仅追加不覆盖、未改公式保活） |
| **金融估值与报告深度** | 基础三表 + 标准 WACC / 净债桥，仅交 1 份 `output.xlsx` | **4 组混淆参数 + 枯竭矿山 `TV=0` 相变 + 复杂 EV→Equity 桥与动态可转债 + 5×5 敏感性 + 跨工件 `ic_memo.md` 双向核验** |
| **实测交互与难度跃升** | 平均 `1.05~2.0` 轮 · `3~18` 分钟 · Sol `100%` 饱和 | **调用 16×~62×（31~65 轮） · 耗时 2.4×~15.4×（27~58 分钟） · 严格率拉开 86.7% → 36.7%（打破饱和）** |

<details>
<summary>展开文本版 Mermaid 流程图</summary>

```mermaid
flowchart TB
    subgraph legacy["旧版 main v1 · 20 题"]
        direction LR
        L0["结构化表格"] --> L1["一次性脚本构建三表与基础 DCF"]
        L1 --> L2["/work/output.xlsx"] --> L3["单阶段 Calc 验分"]
    end
    subgraph v3["DCFEval v3 · 60 题"]
        direction TB
        V0["Phase 1 · 35%：清洗 9 份公开文件"]
        V0 --> V1B["70% Build：建 28 行 Ledger"]
        V0 --> V1R["30% Repair：修复 15 张遗留表"]
        V1B --> V1["初始估值：model.xlsx + ic_memo.md"]
        V1R --> V1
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
| **Phase 1 · 初始估值** | 翻查 9 份公开文件（两地年报含签字更正、经营备忘录、董事会预算、财资附注、同业研究、估值政策与干扰公告）建 28 行 `Ledger`，搭建 FY2026–2030 三表、FCFF、Bear/Base/Bull 与 5×5 动态敏感性矩阵；Repair 题须在保留 15 张表骨架下更新旧数并修复跨年公式错误。 | `phase1_initial.xlsx` + `phase1_ic_memo.md` | **35%** |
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
| **台账溯源 / 结构锁 / 连续性 / IC 备忘录** | 独立硬门控乘数 | 28 条 `Ledger` 扰动探针、Repair 15 表结构锁（`0.5×`/`0.9×`）、跨阶段表结构与既有输出连续性门控（违规 `0.5×`）、3 阶段 `ic_memo.md` 双向核验 |

---

# 第二章：评估落地

## 2.1 Oracle 60/60 全量 `reward = 1.0` 实现与 425 反例验收

- **Oracle 实现**：每题 [`solution/solve.sh`](DCFEval/dcf-01-saas/solution/solve.sh) 依次将三阶段参考工作簿与 IC 备忘录复制到 `/work/model.xlsx`、`/work/ic_memo.md` 并调用 `dcf_gate submit 1|2|3`，自动冻结三对快照并发布 `/work/output.xlsx`（零“现场解题”）。
- **全量验收通过（[`results/acceptance.json`](results/acceptance.json)）**：
  - **60 / 60 题 Oracle（共 180 个阶段）**：在无头 LibreOffice Calc 独立容器下全部达到 **`reward = 1.0000` (`pass_strict = True`)**；
  - **前 20 题全量正反例矩阵**：**14 组等价不同布局 = `1.0`**、**6 组等价格式重构修复 = `1.0`**、**425 / 425 组应当失分的反向反例严格 `< 1.0`**（含受限现金漏扣、错用少数股东账面值、固定转股态、枯竭矿山虚构终值、跨阶段陈旧 IC 备忘录及各类结构锁破坏反例）。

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

## 2.3 模型实测分数总表（旧版单阶段 20 题 vs 新版三阶段 60 题 · Build vs Repair）

本轮在完整 60 题 `v3`（含 `valuation_policy.md` 显式契约）上完成了 **6 个前沿推理模型 × 60 题（共 360 题 × 3 阶段）** 的交互式长程评测（`max-turns = 1000`；国产 4 模型在断网 `dcfeval-calc:v1` 容器中运行，GPT-6.1/6.2 Sol 在同等隔离工作区与 LibreOffice 复算网关下通过 Codex 运行）。

### 表 1：旧版单阶段 20 题 (`main` v1) vs 新版三阶段长程 60 题 (`v3`) 直接对比

| 模型 | 旧版平均调用 / 耗时 | 新版 v3 平均调用(工具数) / 端到端耗时 *(纯API)* | 旧版满分率 / 均分 | 新版 v3 **核心 Strict@1** / 均分 | 核心变化结论 |
|---|---|---|---|---|---|
| **GPT-6.2 Sol** | `1.05` 轮 / `8.8m` (`525s`) | `65.2` 步 (`65.2` 工具) / `26.7m` (`1,602s`) | `100.0%` (20/20) / `1.0000` | **`86.7%` (52/60)** / `0.9266` | **调用 62× · 耗时 3.0× · 严格率 −13.3 pp（打破饱和）** |
| **GPT-6.1 Sol** | `1.25` 轮 / `14.0m` (`841s`) | `54.2` 步 (`54.2` 工具) / `33.5m` (`2,009s`) | `100.0%` (20/20) / `1.0000` | **`85.0%` (51/60)** / `0.9179` | **调用 43× · 耗时 2.4× · 严格率 −15.0 pp（打破饱和）** |
| **Kimi K3.1 Pro** *(thinking)* | `1.55` 轮 / `17.0m` (`1,021s`) *(extra20)* | `31.6` 轮 (`40.7` 工具) / `58.1m` *(API `23.7m`)* | `95.0%` (19/20) / `0.9500` | **`73.7%` (42/57)** / **`0.9613`** | **调用 20× · 耗时 3.4× *(API 1.4×)* · 严格率 −21.3 pp** |
| **Qwen4 Max** *(thinking)* | `2.00` 轮 / `18.2m` (`1,094s`) | `32.0` 轮 (`37.6` 工具) / `48.7m` *(API `11.8m`)* | `70.6%` (12/17) / `0.7984` | **`70.0%` (42/60)** / `0.9548` | **调用 16× · 耗时 2.7× · Build 严格率压至 57.1%** |
| **DeepSeek V4.1 Flash** | `1.65` 轮 / `13.8m` (`825s`) | `53.5` 轮 (`58.7` 工具) / `54.2m` *(API `10.0m`)* | `80.0%` (16/20) / `0.8902` | **`51.7%` (31/60)** / `0.8798` | **调用 32× · 耗时 3.9× · 严格率 −28.3 pp（Build 仅 40.5%）** |
| **GLM 5.3** *(thinking)* | `1.30` 轮 / `3.0m` (`183s`) | `31.3` 轮 (`36.6` 工具) / `46.8m` *(API `7.8m`)* | `5.0%` (1/20) / `0.4491` | **`36.7%` (22/60)** / `0.7000` | **调用 24× · 耗时 15.4× *(API 2.6×)* · Build 仅 21.4%** |

> **口径说明**：**核心 Strict@1** 指在全部 3 个阶段上 3 表/FCFF、估值桥/可转债、5×5 敏感性、Shocks、情景、动态公式门控、多轮结构锁及跨工件 IC 备忘录 **100% 零失误且零 Excel 错误**的一次通过率（剔除了旧版 `Ledger` 负号原值/`=N03-N04` 活公式探针误杀，新版 [`grade.py`](dcf_benchmark/grade.py) 已修复）；国产 4 模型在 60 并发下共享本机计算槽位，表中同时披露端到端墙钟耗时与纯 API 耗时。完整结构化数据见 [`results/v3_leaderboard.json`](results/v3_leaderboard.json)。

### 表 2：`v3` 60 题细粒度拆解——从零建模（Build 42 题） vs 继承修复（Repair 18 题）与跨阶段衰减

| 排名 | 模型 | 有效样本 | **总体核心 Strict@1** | **Build 从零建模 (42 题)**<br>均分 / **Strict@1** | **Repair 继承修复 (18 题)**<br>均分 / **Strict@1** | Build − Repair | P1 / P2 / P3 均分 | 平均推理 Token/题 |
|---:|---|---:|---:|---|---|---:|---|---:|
| 1 | **GPT-6.2 Sol** | 60/60 | **`86.7%` (52/60)** | `0.928` / **`90.5%` (38/42)** | `0.923` / `77.8%` (14/18) | **+12.7 pp** | `0.945 / 0.922 / 0.911` | — |
| 2 | **GPT-6.1 Sol** | 60/60 | **`85.0%` (51/60)** | `0.944` / **`92.9%` (39/42)** | `0.856` / `66.7%` (12/18) | **+26.2 pp** | `0.953 / 0.906 / 0.891` | — |
| 3 | **Kimi K3.1 Pro** *(thinking)* | 57/60 | **`73.7%` (42/57)** | **`0.964`** / **`66.7%` (26/39)** | `0.956` / **`88.9%` (16/18)** | **−22.2 pp** | **`0.974 / 0.958 / 0.950`** | `19,849` |
| 4 | **Qwen4 Max** *(thinking)* | 60/60 | **`70.0%` (42/60)** | `0.938` / `57.1%` (24/42) | **`0.994`** / **`100.0%` (18/18)** | **−42.9 pp** | `0.964 / 0.963 / 0.934` | `21,691` |
| 5 | **DeepSeek V4.1 Flash** | 60/60 | **`51.7%` (31/60)** | `0.870` / `40.5%` (17/42) | `0.902` / `77.8%` (14/18) | **−37.3 pp** | `0.916 / 0.886 / 0.831` | `33,930` |
| 6 | **GLM 5.3** *(thinking)* | 60/60 | **`36.7%` (22/60)** | `0.634` / **`21.4%` (9/42)** | `0.853` / `72.2%` (13/18) | **−50.8 pp** | `0.749 / 0.724 / 0.615` | `12,453` |

### 表 3：历史版本基线演进汇总

| 模型 | `main` 旧版 20 题 (从零建模) | `v1` 混合 20 题 | `v1` 全修复 20 题 | **`v3` 长程三阶段 60 题 (均分 / 核心 Strict@1)** |
|---|---:|---:|---:|---:|
| GPT-6.2 Sol | `100.00%` | `100.00%` | `100.00%` | `92.66%` / **`86.7%`** |
| GPT-6.1 Sol | `100.00%` | `79.88%` | `85.00%` | `91.79%` / **`85.0%`** |
| Kimi K3.1 Pro *(thinking)* | `95.00%` *(extra20)* | — | `60.00%` | **`96.13%`** / **`73.7%`** *(57 题)* |
| Qwen4 Max *(thinking)* | `79.84%` *(17 题)* | `57.75%` | `24.93%` | `95.48%` / **`70.0%`** |
| DeepSeek V4.1 Flash | `89.02%` | `68.43%` | `71.97%` | `87.98%` / **`51.7%`** |
| GLM 5.3 *(thinking)* | `44.91%` | — | — | `70.00%` / **`36.7%`** |

> 历史归档：[v1 混合题集报告](results/domestic-thinking/report.md) · [v1 全修复逐题分数](results/repair20/trials.csv) · [旧版 main 固定快照](https://github.com/zwluestc/dcf/blob/54179c302783d73b8894f04f8dfbdd79b879d951/README.md)

---

## 2.4 失败 Case 深度分析（跨模型失误归因与典型案例）

基于 360 份实测评分明细（`verifier/details.json`），不同梯队模型暴露出极具针对性的真实短板：

### 1. Build vs Repair 能力两极反转
- **Sol 梯队（`GPT-6.2 Sol` / `GPT-6.1 Sol`）**：从零自由建表极强（Build **`90.5%–92.9%`**），但在 Repair（15-tab 遗留修复）上跌至 **`66.7%–77.8%`**——主因是习惯重构他人底稿而踩爆多轮表结构锁。
- **国产 4 模型（`Kimi` / `Qwen4 Max` / `DeepSeek` / `GLM 5.3`）**：恰好相反，给出骨架后 Repair 全员出色（`72.2%–100.0%`），但从零搭建全套 7 表 + 5×5 动态敏感性 + 复杂估值桥的 Build 立刻呈现 **`66.7% → 57.1% → 40.5% → 21.4%`** 的断崖式分层。

### 2. 逐模型高频失败根因与典型真实 Case

| 模型 | 非满分题数 | 高频失误类型（出现题数） | 典型真实 Case 拆解 |
|---|---:|---|---|
| **GPT-6.2 Sol** | 8/60 | `sensitivity_5x5` (5)、`inherited_struct_lock` (3)、`continuity:retained_outputs` (1) | **`dcf-04-storage` (`0.828`)**：敏感性表行轴 `DCF!D5:D9` 误链到 `Inputs!B4`（价格乘数 `1.0`）而非 `DCF!B4`（WACC）；**`dcf-18-retail` (`0.784`)**：P1/P2 全满分，但 P3 追加交叉验证时意外改坏原有 `DCF!B8:B9` 被连续性门控捕获；6 座矿山 **6/6 全对** |
| **GPT-6.1 Sol** | 9/60 | `inherited_struct_lock` (6)、`ic_memo_mismatch` (2)、`xlsx_corrupt` (1) | **`dcf-09` / `dcf-11` (`0.608`/`0.593`)**：数学计算 100% 准确，但修改了 `prior_model.xlsx` 的保留标签/公式触发结构锁重罚；**`dcf-07-mine` (`0.683`)**：P3 生成的 `.xlsx` 样式索引越界导致文件损坏 |
| **Kimi K3.1 Pro** | 15/57 | `sensitivity_5x5` (10)、`scenarios` (6)、`ic_memo` (6)、`valuation_bridge_or_conv` (3)、`hardcoded_formula` (3) | 跨阶段衰减最小（`0.974 → 0.950`），但部分 Build 题在 5×5 敏感性矩阵 25 格逐格嵌套可转债动态转股公式时出现局部偏差 |
| **Qwen4 Max** | 18/60 | `sensitivity_5x5` (12)、`scenarios` (6)、`ic_memo` (5)、`valuation_bridge_or_conv` (4)、`hardcoded_formula` (4)、`continuity:defined_names` (3) | Repair 拿 **18/18 满分**，但 Build 题常出现单格估值/敏感性误差（连续均分高达 `0.955`，而严格零失误率仅 `70.0%`），且 3 题跨轮丢失命名区域 |
| **DeepSeek V4.1 Flash** | 29/60 | `scenarios` (19)、`ic_memo` (19)、`valuation_bridge_or_conv` (15)、`sensitivity_5x5` (14)、`hardcoded_formula` (11)、`3stmt_or_fcff` (7) | Phase 3 明显衰减（`0.916 → 0.831`），常见 Bear/Bull 情景切换后忘切回 Base 或未同步更新 `ic_memo.md`，以及部分单元格硬编码触发 `dynamic_gate` 扣分 |
| **GLM 5.3** | 38/60 | `scenarios` (34)、`ic_memo` (34)、`valuation_bridge_or_conv` (32)、`sensitivity_5x5` (31)、`3stmt_or_fcff` (28)、`hardcoded_formula` (12) | Build 题（`21.4%`）在长程三表与复杂估值桥搭建上大面积失守，Phase 3 崩跌 13.4pp（`0.749 → 0.615`），3 题资产负债表配平断裂 |

---

# 第三章：交付物清单与仓库目录结构

## 交付物清单核对

| 交付物要求 | 本仓库对应路径与完成状态 |
|---|---|
| **造题部分的代码（可 Scaling、零人工）** | ✅ [`dcf_benchmark/`](dcf_benchmark/)（`build_all.py`、`model.py`、`generate.py`、`raw.py`、`filings.py`、`takeover.py`、`reference.py`、`audit_sources.py`、`public_valuation.py`、`verify_gt.py`、`dcf_gate.py`、`grade.py`、`accept.py`、`long_horizon_eval.py`、`report.py`） |
| **`DCFEval/` 题目目录（≥10 题，Harbor 标准格式）** | ✅ [`DCFEval/`](DCFEval/)（共 **60 题** `dcf-01-saas` 至 `dcf-60-returns`，含 42 题从零建模 + 18 题遗留修复，每题完整包含 `instruction.md`、`task.toml`、`environment/`、`solution/`、`tests/`） |
| **Oracle 实现与全量 `reward = 1.0` 验证** | ✅ 每题 `solution/solve.sh` 通过 `dcf_gate submit 1|2|3` 依次交付三阶段参考解；**60/60 题 180 阶段全 `1.0000`** + 前 20 题 425 项反向反例全拦截（[`results/acceptance.json`](results/acceptance.json)） |
| **`README.md`（造题解读 / 模型分数表 / `harbor run` 命令 / 失败分析）** | ✅ 本文档严格按三章结构完整覆盖：三路径 GT 准确性论证（含流程图）、多阶段长程难度设计（含对比流程图与对比表）、6 模型升级前后实测分数总表（均分/Strict@1/调用轮次/耗时/Build vs Repair）及逐模型失败 Case 深度分析 |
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
│   ├── v3_leaderboard.json                    # 6 模型 × 60 题 v3 实测汇总（均分、Strict@1、耗时、轮次与失误归因）
│   └── gt-validation/                         # 22,994 项三路径 GT 冻结检验报告
└── trajectories/                              # Oracle 全量轨迹归档与脱敏说明
```
