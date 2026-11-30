# DCFEval v3 · 多轮长程高难度股票研究与 DCF 估值评测集

`DCFEval v3` 是一个面向 LLM Agent 的**多轮长程、完全可验证、零人工介入自动生成**的端到端金融建模评测集，严格遵循 [Harbor](https://github.com/laude-institute/harbor)（`schema_version = "1.4"`）标准任务格式。

本版本从早期 20 题单阶段从零建模套件全面升级为 **60 道三阶段长程股票研究委托**（`DCFEval/dcf-01-saas` 至 `DCFEval/dcf-60-returns`，6 波次 × 10 种差异化行业经营递推机制）：
- **42 题从零建模（Build，70%）+ 18 题 15-tab 遗留工作簿修复（Repair，30%）**；
- **4 种 `{永续增长 / 退出 EBITDA} × {年中 / 年末折现}` 估值象限严格均衡（各 15 题）**；
- **3 阶段渐进解锁（Phase 1 初始估值 → Phase 2 预算修订 → Phase 3 MD 交叉复核）**，每阶段同步冻结 Excel 工作簿与投资委员会备忘录 `/work/ic_memo.md`，全流程强制执行 **5 条多轮非破坏性表结构治理锁**。

> **核心技术文档**：[三路径 GT 核验与共同错误防线](docs/GT_VALIDATION.md) · [评分标准与三阶段参考解流程](docs/SCORING_AND_REFERENCE_PIPELINE.md) · [60 题清单](results/manifest.json) · [60 题验收明细](results/acceptance.json) · [6 模型 v3 评测汇总](results/v3_leaderboard.json)

---

## 一、如何通过「三种独立计算路径 + 共同错误防线」确保题目与参考答案的绝对准确性

金融建模评测最容易出现的隐患，是参考答案本身存在公式写错、单位换算遗漏、公开材料信息不足，或“生成器与参考解共用同一套逻辑导致同错”。`DCFEval` 通过**三条相互独立的计算路径**加**独立于实现的共同错误防线**，确保每道题在公开材料下 100% 唯一可解、数值严格自洽：

![三条独立计算路径汇入手算样题、经济不变性和故障注入验证](docs/assets/gt_three_paths.svg)

*图 1 · v3 的 60 题 Oracle 与材料审计，及 20 题从零建模基线的 22,994 项冻结检查。*

### 1. 三种独立计算路径交叉校验

| 计算路径 | 输入源与实现方式 | 核心算法特点 | 核验规模与拦截能力 |
|---|---|---|---|
| **路径 A · Python 规范数值引擎** | 直接从确定性种子生成的结构化总账与经营/融资参数出发（[`dcf_benchmark/model.py`](dcf_benchmark/model.py)） | 按 10 种行业非线性递推（含产能上限、订单积压、储量枯竭等）推演 5 年三表，走 **间接法现金流**（$\text{FCFF} = \text{EBIT} - \text{Unlevered Tax} + \text{D\&A} - \text{CapEx} - \Delta\text{NWC}$）计算 WACC、复杂 EV→Equity 桥与动态 If-Converted 可转债，生成私有基准真值 `tests/answers.json` | 覆盖全部 **60 题 × 3 阶段 ×（Base / Bear / Bull / 3 组独立扰动）** |
| **路径 B · 仅读公开材料的 Excel 公式生成 + 无头 LibreOffice Calc 实算** | 零读取私有 `case.json` / `answers.json`，仅从考生可见的 9 份公开文件解析输入，写入纯 Excel 动态公式（不预填缓存值），交由第三方 **无头 LibreOffice Calc** 实时重算（[`reference.py`](dcf_benchmark/reference.py) · [`takeover.py`](dcf_benchmark/takeover.py) · [`accept.py`](dcf_benchmark/accept.py)） | 在真实电子表格引擎中独立执行 Base、Bear、Bull、3 组控制冲击、叶节点扰动、年报台账探针及枯竭矿山反事实储量恢复探针，与路径 A 逐格比对（容差 $\max(10^{-6}, 10^{-6}|v|)$） | 全部 **60/60 题 Oracle 180 个阶段均达 `1.0000` (`pass_strict = True`)**；前 20 题额外通过 **14 组等价布局 + 6 组等价修复 + 425 个应当失分的反向反例**全部拦截；拦截公开材料遗漏、单元格引用错位与假联动 |
| **路径 C · 独立公开材料往返审计 + 直接法现金流十进制复算** | 两套完全独立的公开材料解析与重算器：[`audit_sources.py`](dcf_benchmark/audit_sources.py)（60 题 3 阶段公开文本无损往返还原）与 [`public_valuation.py`](dcf_benchmark/public_valuation.py)（独立十进制直接法复算） | `public_valuation.py` 走 **直接法现金流**（客户收款 − 供应商付款 − 现金费用 − 无杠杆现金税 − 资本开支），独立推导稀释股数、WACC、终值与估值桥，专门捕获路径 A/B 间接法可能共有的 $\Delta\text{NWC}$ 符号或税盾偏差 | `audit_sources.py` 在 60 题 3 阶段逐格通过 **223,920 / 223,920** 项核对（最大绝对误差 `< 1e-8`，两波全修复再过 **74,640** 项）；`public_valuation.py` 在 20 题从零建模冻结基线上通过 **3,040 / 3,040** 项直接法复算 |

### 2. 共同错误防线（排除“多套实现犯同一个错”）

即便路径 A、B、C 一致，仍需验证它们没有对财务原理产生同一系统偏差。[`dcf_benchmark/verify_gt.py`](dcf_benchmark/verify_gt.py) 与 [`docs/GT_VALIDATION.md`](docs/GT_VALIDATION.md) 建立了三道独立于代码的“物理防线”（冻结报告见 [`results/gt-validation/results.json`](results/gt-validation/results.json)，共通过 **22,994 项检查**）：
1. **4 道解析手算闭式样题（[`gt_cases.py`](dcf_benchmark/gt_cases.py)）**：永续现金流（€51/股）、第五年末终值折现时点（€51/股）、TSM 期权价内外筛选（€40.8/股）、期初应收一次性回款（€56/股），先手写闭式解析常量，再分别检验路径 A、B、C 输出。
2. **2 类输入经济不变性检验**：在每道正式题的公开材料上直接施加扰动并重算 Python 与 Excel——① 现金与实收资本同增 €1m → **EV 严格不变、Equity 严格 +€1m**；② 股票与期权同步 1 拆 2 → **EV 与 Equity 严格不变、每股内在价值严格减半**。
3. **3 项双实现故障注入对照**：在内存中同时向 Python 与 Excel 植入同一错误（终值错按 4.5 年折现、估值桥漏加现金、营运资本变动取反），验证两边虽算出相同错值（53.4404 / 50 / 46），但手算解析标准 100% 将其检出。

---

## 二、如何通过「多阶段长程考验 + 真实行研陷阱」大幅拉长耗时与提升难度

在旧版单阶段 20 题（`main` v1）上，顶配推理模型（如 GPT-6.1/6.2 Sol）往往只需 **1.05~1.25 轮调用、8~14 分钟** 即可拿到 **100.0% 满分**，评测集出现明显饱和。`DCFEval v3` 从**真实投行/买方行研工作流**出发，通过四大机制将任务升级为高复杂度、长时程的真实交互挑战：

![旧版单阶段交表与新版三阶段冻结、解锁及 Calc 复算流程对比](docs/assets/workflow_comparison.svg)

*图 2 · 旧版一次交表。v3 逐轮冻结工作簿与 IC 备忘录，并以三阶段快照独立复算。*

| 对比维度 | 旧版单阶段范式（`main` v1 · 20 题） | 新版三阶段长程行研（`DCFEval v3` · 60 题） |
|---|---|---|
| **数据起点与找数难度** | 干净结构化输入、单次全量呈现 | **断网工具翻查 9 份异构文档**（两地币种/负号、N01 签字更正、内部抵消、干扰公告）+ **30% 接手 15-tab 遗留错误旧表** |
| **交互阶段与防偷看** | 1 阶段一次性交卷 | **3 阶段渐进解锁（`dcf_gate` 物理隔离）**：初始估值 → 导师预算修订 → MD 互补终值复核 |
| **表结构治理约束** | 无跨轮约束，可任意重写整张表 | **5 条非破坏性表结构锁**（Tab 拓扑锁、零坐标漂移、命名区域与台账锁、仅追加不覆盖、未改公式保活） |
| **金融估值与报告深度** | 基础三表 + 标准 WACC / 净债桥，仅交 1 份 `output.xlsx` | **4 组混淆参数 + 枯竭矿山 `TV=0` 相变 + 复杂 EV→Equity 桥与动态可转债 + 5×5 敏感性 + 跨工件 `ic_memo.md` 双向核验** |
| **实测交互与难度跃升** | 平均 `1.05~2.0` 轮 · `3~18` 分钟 · Sol `100%` 饱和 | **调用 16×~62×（31~65 轮） · 耗时 2.4×~15.4×（27~58 分钟） · 严格率拉开 86.7% → 36.7%（打破饱和）** |

<details>
<summary>展开 Mermaid 流程图</summary>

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

### 1. 三阶段渐进式解锁（`dcf_gate` 物理防提前偷看）

Agent 在断网沙箱中无法一次看到所有需求，必须通过只读本地闸门 [`dcf_gate`](dcf_benchmark/dcf_gate.py) 依序提交并冻结上一阶段交付物，才会释放下一轮导师修订指令：

| 阶段 | 真实业务场景与新增任务 | 冻结交付物（`/work/deliverables/`） | 权重 |
|---|---|---|---:|
| **Phase 1 · 初始估值** | 从 9 份公开文件（两地年报含签字更正、经营备忘录、董事会预算、财资附注、同业研究、估值政策与干扰公告）提取 28 条 FY2025 明细建 `Ledger`，构建 FY2026–2030 三表、FCFF、Bear/Base/Bull 情景与 5×5 动态敏感性矩阵。Repair 题（30%）还须在保留 15 张表骨架下更新旧数并修复跨年公式错误。 | `phase1_initial.xlsx` + `phase1_ic_memo.md` | **35%** |
| **Phase 2 · 预算修订** | 提交 Phase 1 后解锁导师备忘录：仅调整 FY2027–2028 两年预算回款天数（不改 `Inputs!B5`），并在 FY2026 单独追加一笔合规设备资本开支（必须存入空白可编辑输入格并通过活公式联动，严禁硬编码），同步更新三表、估值、敏感性与 IC 备忘录。 | `phase2_revised.xlsx` + `phase2_ic_memo.md` | **35%** |
| **Phase 3 · 董事总经理复核** | 提交 Phase 2 后解锁 MD 复核指令：**绝对不准改动 Phase 2 既有表和主估值（`DCF!B4:B16` 及 `D4:I9`）**，在 `DCF!B18:B24` 原位追加互补终值方法（主用永续则补退出 EBITDA，反之亦然），独立完成 EV→Equity 桥与转股判断、计算双方法均价与价差，同步更新 IC 备忘录并发布逐字节一致的 `/work/output.xlsx`。 | `phase3_final.xlsx` + `phase3_ic_memo.md` + `/work/output.xlsx` | **30%** |

> 整题得分 `reward = 0.35 × r1 + 0.35 × r2 + 0.30 × r3`；仅当三阶段全部无误差、无结构违规且备忘录双向对齐时才记为严格通过。若跳过前两阶段直接交 `output.xlsx`，整题最高仅得 `0.255`。

### 2. 五条多轮非破坏性表结构治理铁律（语义判分，不误杀合理美化）

模拟真实投行 Pitch Deck / IC 备忘录直接引用模型坐标的刚性约束，在题面明确声明并在 [`grade.py`](dcf_benchmark/grade.py) 中跨阶段严格验证（违规触发当前阶段 `0.5×` 连续性惩罚）：
1. **Tab 拓扑与可见性锁**：禁止删除、重命名、重排或修改既有工作表的隐藏/可见状态；新增辅助/审计表只能追加在工作簿**末尾**。
2. **已占区块零坐标漂移**：禁止在已有核心区块内增删行列，确保年份行（`Statements!B3:G3`）、核心科目标签（A 列）、控制输入（`Inputs!B3:B6`）、主估值输出（`DCF!B4:B16`）与 5×5 敏感性矩阵（`DCF!D4:I9`）坐标零偏移。
3. **命名区域与 `Ledger` 溯源锁**：保留既有命名区域与 `Ledger` 28 条来源引用及动态换算公式。
4. **仅追加不覆盖原输出**：新增假设放在空白输入行用公式引用；Phase 3 交叉复核只能追加在 `DCF!B18:B24`，严禁污染 Phase 2 已锁定主估值。
5. **未改动公式保持活跃**：修订范围外的所有公式须维持无错误活公式（零值粘贴、零 `#REF!`/`#DIV/0!`/`#VALUE!`/`#NAME?`）。
- **明确允许**：修改数字显示格式（`number_format`）、调整列宽/行高/配色、使用代数等价的活公式、在末尾追加新辅助表，避免形式主义误杀。

### 3. 四大真实行研硬核陷阱

1. **机构级复杂 EV → Equity 桥 + 动态逐情景 If-Converted 可转债**：现金需扣除**受限现金（Restricted Cash）**，加回非合并**联营企业公允价值**（非历史账面成本），扣除**银行借款**与**少数股东权益公允价值**（非账面值）；对父级非经营零息可转债，必须先按债务扣除面值算每股价值，**当且仅当超过转股价时恢复面值并增发 `Face / K` 股**，且该测试必须在 Bear / Base / Bull、**5×5 敏感性矩阵全部 25 格**及 Phase 3 互补估值上各自独立动态生效（设计保证 Bear 呈债务态、Bull 呈转股态）。
2. **四组华尔街经典混淆参数并列披露**：同时在财资附注披露「市场目标权重 vs 历史账面权重」、「当前边际 YTM vs 存量债务历史票息」、「10 年期国债 vs 3 个月 Euribor」、「法定边际税率 vs 被一次性退税压低的 FY25 有效税率」，考察严谨口径选取。
3. **资源枯竭边界条件相变**：`dcf-07` / `27` / `47` 为有限寿命枯竭矿山（FY2030 期末储量归零且无经济替代，永续与退出终值均须为 `0`，且需经反事实储量恢复探针检验公式动态性），与 `dcf-17` / `37` / `57` 持续经营矿山形成对照。
4. **跨工件 `/work/ic_memo.md` 双向一致性校验**：每个阶段冻结的备忘录核心指标（Phase 1–2 为 8 项、Phase 3 为 11 项，含三情景股价与可转债转股状态）同时与标准答案和 LibreOffice 实际重算的工作簿数值双向比对，拦截“改了表忘改报告”的陈旧文档。

---

## 三、升级前后实测对比：旧版单阶段 20 题 (`main` v1) vs 新版三阶段 60 题 (`v3`)

本轮在完整 60 题 `v3`（含 `valuation_policy.md` 显式政策）上完成了 **6 个主流前沿推理模型 × 60 题（共 360 题 × 3 阶段）** 的交互式长程评测（`max-turns = 1000`；国产 4 模型在断网 `dcfeval-calc:v1` Docker 容器中通过 `long_horizon_eval.py` 交互执行，GPT-6.1/6.2 Sol 在同等隔离工作区与 LibreOffice 复算网关下通过 Codex 执行）。

### 表 1：旧版单阶段 20 题 (`main` v1) vs 新版三阶段长程 60 题 (`v3`) 核心对比

| 模型 | 旧版平均调用 / 耗时 | 新版 v3 平均调用(工具数) / 端到端耗时 *(纯API)* | 旧版满分率 / 均分 | 新版 v3 **核心 Strict@1** / 均分 | 核心变化结论 |
|---|---|---|---|---|---|
| **GPT-6.2 Sol** | `1.05` 轮 / `8.8m` (`525s`) | `65.2` 步 (`65.2` 工具) / `26.7m` (`1,602s`) | `100.0%` (20/20) / `1.0000` | **`86.7%` (52/60)** / `0.9266` | **调用 62× · 耗时 3.0× · 严格率 −13.3 pp（打破饱和）** |
| **GPT-6.1 Sol** | `1.25` 轮 / `14.0m` (`841s`) | `54.2` 步 (`54.2` 工具) / `33.5m` (`2,009s`) | `100.0%` (20/20) / `1.0000` | **`85.0%` (51/60)** / `0.9179` | **调用 43× · 耗时 2.4× · 严格率 −15.0 pp（打破饱和）** |
| **Kimi K3.1 Pro** *(thinking)* | `1.55` 轮 / `17.0m` (`1,021s`) *(extra20)* | `31.6` 轮 (`40.7` 工具) / `58.1m` *(API `23.7m`)* | `95.0%` (19/20) / `0.9500` | **`73.7%` (42/57)** / **`0.9613`** | **调用 20× · 耗时 3.4× *(API 1.4×)* · 严格率 −21.3 pp** |
| **Qwen4 Max** *(thinking)* | `2.00` 轮 / `18.2m` (`1,094s`) | `32.0` 轮 (`37.6` 工具) / `48.7m` *(API `11.8m`)* | `70.6%` (12/17) / `0.7984` | **`70.0%` (42/60)** / `0.9548` | **调用 16× · 耗时 2.7× · Build 严格率压至 57.1%** |
| **DeepSeek V4.1 Flash** | `1.65` 轮 / `13.8m` (`825s`) | `53.5` 轮 (`58.7` 工具) / `54.2m` *(API `10.0m`)* | `80.0%` (16/20) / `0.8902` | **`51.7%` (31/60)** / `0.8798` | **调用 32× · 耗时 3.9× · 严格率 −28.3 pp（Build 仅 40.5%）** |
| **GLM 5.3** *(thinking)* | `1.30` 轮 / `3.0m` (`183s`) | `31.3` 轮 (`36.6` 工具) / `46.8m` *(API `7.8m`)* | `5.0%` (1/20) / `0.4491` | **`36.7%` (22/60)** / `0.7000` | **调用 24× · 耗时 15.4× *(API 2.6×)* · Build 仅 21.4%** |

> **统计口径说明**：
> - **核心 Strict@1**：指在 Phase 1、Phase 2、Phase 3 全部三个阶段上，3 表与 FCFF、WACC/估值桥/可转债、5×5 敏感性矩阵、3 组 Shock、Bear/Base/Bull 情景、Phase 3 交叉复核、公式动态性门控、多轮表结构治理锁及跨工件 IC 备忘录 **100% 全对且零 Excel 错误**的严格一次通过率（已剔除旧版 `Ledger` 负号原值/`=N03-N04` 活公式探针误杀；新版 [`grade.py`](dcf_benchmark/grade.py) 已修复该探针）。
> - 国产 4 模型在 60 路总并发下共用本机 Docker/LibreOffice 计算槽位，因此表 1 同时列出**端到端墙钟耗时**与**纯 API 推理耗时**以保持透明；`Kimi K3.1 Pro` 有效完赛 57 题（尾部 3 题受网络闪断/429 影响正在补齐）。完整结构化数据见 [`results/v3_leaderboard.json`](results/v3_leaderboard.json)。

### 表 2：`v3` 60 题细粒度拆解——从零建模（Build 42 题） vs 继承修复（Repair 18 题）与跨阶段衰减

| 排名 | 模型 | 有效样本 | **总体核心 Strict@1** | **Build 从零建模 (42 题)**<br>均分 / **Strict@1** | **Repair 继承修复 (18 题)**<br>均分 / **Strict@1** | Build − Repair | P1 / P2 / P3 均分 | 平均推理 Token/题 |
|---:|---|---:|---:|---|---|---:|---|---:|
| 1 | **GPT-6.2 Sol** | 60/60 | **`86.7%` (52/60)** | `0.928` / **`90.5%` (38/42)** | `0.923` / `77.8%` (14/18) | **+12.7 pp** | `0.945 / 0.922 / 0.911` | — |
| 2 | **GPT-6.1 Sol** | 60/60 | **`85.0%` (51/60)** | `0.944` / **`92.9%` (39/42)** | `0.856` / `66.7%` (12/18) | **+26.2 pp** | `0.953 / 0.906 / 0.891` | — |
| 3 | **Kimi K3.1 Pro** *(thinking)* | 57/60 | **`73.7%` (42/57)** | **`0.964`** / **`66.7%` (26/39)** | `0.956` / **`88.9%` (16/18)** | **−22.2 pp** | **`0.974 / 0.958 / 0.950`** | `19,849` |
| 4 | **Qwen4 Max** *(thinking)* | 60/60 | **`70.0%` (42/60)** | `0.938` / `57.1%` (24/42) | **`0.994`** / **`100.0%` (18/18)** | **−42.9 pp** | `0.964 / 0.963 / 0.934` | `21,691` |
| 5 | **DeepSeek V4.1 Flash** | 60/60 | **`51.7%` (31/60)** | `0.870` / `40.5%` (17/42) | `0.902` / `77.8%` (14/18) | **−37.3 pp** | `0.916 / 0.886 / 0.831` | `33,930` |
| 6 | **GLM 5.3** *(thinking)* | 60/60 | **`36.7%` (22/60)** | `0.634` / **`21.4%` (9/42)** | `0.853` / `72.2%` (13/18) | **−50.8 pp** | `0.749 / 0.724 / 0.615` | `12,453` |

### 关键实验洞察与失败归因

1. **长程多轮交互将任务难度从“一次性写脚本”拉升到“真实投行多轮迭代”**：平均交互轮次从旧版 `1.05~2.00` 轮跃升至 **`31~65` 轮**，单题耗时拉长 **2.4×~15.4×**，成功打破 GPT-6.1/6.2 Sol 旧版 `100%` 饱和，并在 6 个模型间拉出 **`86.7% → 85.0% → 73.7% → 70.0% → 51.7% → 36.7%`** 的均匀梯度。
2. **Build（从零建模）vs Repair（继承修复）呈现显著能力反转**：
   - **Sol 梯队**在从零自由建表（Build `90.5%–92.9%`）上近乎无敌，但在 15-tab 遗留工作簿修复（Repair `66.7%–77.8%`）中反而容易因为“顺手重构”踩中**多轮表结构锁**（`gpt-6.1-sol` 9 次失败中有 **6 次**为 `inherited_struct_lock`；`gpt-6.2-sol` 8 次失败中有 **3 次**为 `inherited_struct_lock`、**1 次**在 Phase 3 误改原主估值输出）。
   - **国产 4 模型**恰好相反：在给出 15-tab 骨架的 Repair 上全员表现极佳（`qwen4-max` 达 **100%**、`kimi` **88.9%**、`deepseek` **77.8%**、`glm-5.3` **72.2%**），但一到空白起步的 Build 立刻呈现 **`66.7% → 57.1% → 40.5% → 21.4%`** 的陡峭断层。
3. **跨阶段衰减清晰可见（Phase 1 → Phase 2 → Phase 3）**：随着多轮修订叠加与 Phase 3 “仅追加交叉验证、禁止覆盖原输出”的约束收紧，中下游模型出现显著掉分（`deepseek`: `0.916 → 0.831`，`glm-5.3`: `0.749 → 0.615`）；`kimi`（`0.974 → 0.950`）与 `gpt-6.2-sol`（`0.945 → 0.911`）跨轮稳定性最佳。
4. **高频真实失误集中在 5×5 动态敏感性矩阵、情景与 IC 备忘录一致性**：
   - `gpt-6.2-sol`（8 错）：5×5 敏感性矩阵（5 题，主要是行轴误链 `Inputs!B4` 而非 `DCF!B4`）、继承结构锁（3 题）、P3 破坏既有输出（1 题）；6 座矿山（3 枯竭 + 3 永续）6/6 全对。
   - `kimi` / `qwen4-max`（15 / 18 错）：5×5 敏感性矩阵（10 / 12 题）、Bear/Bull 情景（各 6 题）、IC 备忘录（6 / 5 题）、估值桥与可转债（3 / 4 题）、硬编码/死公式（3 / 4 题）。
   - `deepseek` / `glm-5.3`（29 / 38 错）：情景切换、IC 备忘录、估值桥/可转债与 5×5 敏感性大面积失误，且出现较多硬编码/死公式门控拦截（11 / 12 题）。

---

## 四、运行、生成与全量验收命令

### 1. 运行任务（Harbor 或独立交互式评测器）

Harbor 1.4 任务自带只读提交闸门 `dcf_gate`：在 `/work` 维护 `/work/model.xlsx` 与 `/work/ic_memo.md`，依序运行 `dcf_gate submit 1|2|3 /work/model.xlsx` 冻结三阶段产物并发布 `/work/output.xlsx`。

```sh
# Harbor 标准执行
harbor run -p DCFEval -a oracle
harbor run -p DCFEval -a codex -m <model>

# 交互式多轮评测器（断网 dcfeval-calc:v1 容器 + 跨进程槽位限流）
python3 dcf_benchmark/long_horizon_eval.py --dry-run-oracle --task dcf-02-foundry --task dcf-07-mine --jobs-dir dcf_benchmark/jobs/dry
ENVMUX_BASE_URL="<https-api-base>" ENVMUX_API_KEY="<token>" \
  python3 dcf_benchmark/long_horizon_eval.py --model <model> --workers 10 --max-turns 1000 --exec-slots 4 --grade-slots 2 --resume --jobs-dir dcf_benchmark/jobs/live
```

### 2. 一键生成、三路径验收与 GT 核验

在仓库根目录运行（依赖 Python 3.11+、`openpyxl` 与无头 LibreOffice Calc）：

```sh
# 1) 重新生成全部 60 道 v3 题目（含 223,920 项公开材料往返审计）
python3 dcf_benchmark/build_all.py --seed 2026 --waves 6 --out DCFEval --manifest results/manifest.json

# 2) 运行 60 题 Oracle + 前 20 题 14 等价布局 / 6 等价修复 / 425 反向反例 Calc 验收
python3 dcf_benchmark/accept.py DCFEval results/acceptance.json trajectories/oracle --full-negatives-waves 2

# 3) 独立三路径 GT 校验与共同错误防线（针对从零建模冻结集）
python3 dcf_benchmark/verify_gt.py DCFEval --check-freeze results/gt-validation/results.json

# 4) 汇总排行榜
python3 dcf_benchmark/report.py --models oracle=trajectories/oracle --json-out results/leaderboard.json
```

---

## 五、历史版本基线回顾

| 模型 | `main` 旧版 20 题 (从零建模) | `v1` 混合 20 题 | `v1` 全修复 20 题 | **`v3` 长程三阶段 60 题 (均分 / 核心 Strict@1)** |
|---|---:|---:|---:|---:|
| GPT-6.2 Sol | `100.00%` | `100.00%` | `100.00%` | `92.66%` / **`86.7%`** |
| GPT-6.1 Sol | `100.00%` | `79.88%` | `85.00%` | `91.79%` / **`85.0%`** |
| Kimi K3.1 Pro *(thinking)* | `95.00%` *(extra20)* | — | `60.00%` | **`96.13%`** / **`73.7%`** *(57 题)* |
| Qwen4 Max *(thinking)* | `79.84%` *(17 题)* | `57.75%` | `24.93%` | `95.48%` / **`70.0%`** |
| DeepSeek V4.1 Flash | `89.02%` | `68.43%` | `71.97%` | `87.98%` / **`51.7%`** |
| GLM 5.3 *(thinking)* | `44.91%` | — | — | `70.00%` / **`36.7%`** |

> 历史报告存档：[v1 混合题集报告](results/domestic-thinking/report.md) · [v1 全修复逐题分数](results/repair20/trials.csv) · [旧版 main 固定快照](https://github.com/zwluestc/dcf/blob/54179c302783d73b8894f04f8dfbdd79b879d951/README.md)

---

## 六、仓库目录结构

```text
dcf/
├── README.md                                  # 项目主文档（三路径准确性论证 · 多阶段难度设计 · 前后对比榜单）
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
