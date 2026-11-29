# `secana_eval`：高难度、完全可验证、零长度偏置的金融公司研究评测集（Harbor v1.4）

本目录组（[`secana_benchmark/`](secana_benchmark/) + [`secana_eval/`](secana_eval/) + [`secana_eval_results/`](secana_eval_results/)）位于 `hangyan` 分支，是对此前 [`finance_industry/`](finance_industry/) 方案深度诊断后的全新一代**公司研究（Securities Analysis / Equity Research）**全自动合成评测集，严格对齐：
- **公司研究报告双构件交付**（`/work/report.md` 机构公司研究报告 + `/work/output.xlsx` 指标汇总与模型工作簿）
- **完全可验证、纯 GT 导向、零偏好/零长度偏置 Judge**（通过 120 项正反例与 3× 冗长对抗元验证）
- **100% 零人工可 Scaling 造题流水线**（纯 Python 3.12 标准库，零外网原题，支持 `--seed` / `--waves` 无限扩容）
- **Harbor v1.4 标准格式**（`secana_eval/`，离线无网，Oracle `cp reference.xlsx output.xlsx` 保证全部 `reward = 1.0`）

---

## 一、对 `hangyan` 分支原有方案（`finance_industry/`）的 7 大问题诊断

在设计 `secana_eval` 前，我们对 `hangyan` 分支原有的 [`finance_industry/`](finance_industry/) 及其盲测结果（[`results/deepseek-flash-1017-compat-v1/scores.json`](finance_industry/results/deepseek-flash-1017-compat-v1/scores.json)）做了代码级与样本级审计，发现 7 项根本缺陷：

| # | 问题类别 | 具体表现与证据 | 影响 |
|---|---|---|---|
| **1** | **严重饱和，缺乏高难度区分度** | `deepseek-v4.1-flash-1017` 在**无 Python 工具（纯心算）**下已拿到 **96.48%** 均分、**98.1%** 数值正确率（212/216）、41/42 题全值正确，`foundry`/`smelter` 均 100% 满分 | 无法拉开 GPT-6 / DeepSeek / Qwen / Kimi 旗舰推理模型差距 |
| **2** | **引证严格全等引入隐性 Judge 偏好** | `grade.py` 用 `set(refs) == set(gold)` 占 **40% 权重**；盲测 10 道未满分题中 **9 题数值 100% 正确**，全死于多引/少引一份合理支撑文件（如 `insurer-45a6f230` 回答 `elapsed_days="unconfirmed"` 时同时引用公告日和交割登记表被扣 40%） | 违背“不可以将偏好引入 Judge”原则，惩罚合理投研溯源 |
| **3** | **文档过于玩具化且带作弊指纹** | 核心文档仅 3–5 份、每份 2 行正文 + 2~4 行小表；JSON 元数据直接明牌 `coverage/period/edition="filed"`；`generate.py:34` 用 `round(v * 1.07 + 1, 2)` 造干扰项，真值全是整数、假值全是两位小数 | 模型不读日期/文本即可凭元数据与小数指纹瞬间过滤 |
| **4** | **文不对题：行业碎片算术而非公司研究报告** | 7 类题中多数为单点行业算术，且 Agent 只提交 15 行 `answer.json`，根本不交付公司研究报告；目录也未落在 `secana_eval/` | 与“公司研究 + 交付公司研究报告 + `secana_eval/`”目标脱节 |
| **5** | **固定绝对容差 `0.01` 量纲失衡** | `grade.py:19` 对所有指标统一用 `abs(v - correct) <= 0.01`：对 450,000 吨是 $2\times 10^{-8}$ 相对误差，对 1.6 用量则是 $0.6\%$ | 大数极易因舍入误杀，小数容差又偏松 |
| **6** | **缺乏跨期重述/附注/可比日历化等真公司研究深度** | 缺少 10-K/10-Q 跨期追溯重述、LTM 拼接、ASC 842 租赁负债、限制性现金剔除、TSM 摊薄股本、跨财年/跨币种可比日历化、会计排雷等机构核心技能 | 未覆盖真实买方/卖方公司研究工作流 |
| **7** | **Oracle 与容器脱节、评测未走 Harbor 沙箱** | `model_eval.py` 是在主机侧拼目录调 API，未在 Harbor 容器内评估 Agent 自主读档、写代码建模与写研报能力 | 无法反映真实 Agentic 投研水平 |

---

## 二、新一代 `secana_eval/` 出题、GT 与零偏好测评方案

### 1. 双路径零幻觉合成架构（Path A 真值引擎 × Path B 纯公开逆向参考解）

```text
seed + waves ──► Path A: world.py (6大公司研究题型 DAG + 会计/估值硬恒等式断言) ──► tests/gt.json
                      │
                      ▼
                 dataroom.py (剥离结构化真相，编译多份原始财报/附注/同业/纪要/行情CSV + 空白 scorecard_template.xlsx)
                      │                                                            └──► environment/data/
                      ▼
                 Path B: public_solver.py (零私有输入，仅解析 environment/data/ 原始非结构化文本与 CSV)
                      │
                      ├──► solution/reference.xlsx + solution/reference_report.md (Oracle 直接 cp 交付)
                      └──► build_all.py 门禁：强制断言 grade(Path B, Path A gt.json) == 1.0000
```

- **彻底防污染**：所有公司主体、财务报表、附注、同业、两周频股价序列与事件均由确定性种子程序化生成，无任何外网原题或公开财报背题风险；更换 `--seed` 或增大 `--waves` 即可零人工无限 Scaling。
- **彻底去指纹、去作弊标签**：`environment/data/` 不再提供 `"edition": "filed"` 类 JSON 过滤字段，干扰材料（追溯重述前的旧 10-K、被取代的 Q2 业绩快报、激进 Non-GAAP 8-K、未动用授信额度、并购套利失真同行、限制性现金、价外期权）均以真实财报文本与合理整数/一位小数混排。

### 2. 六大机构级公司研究题型（12 题 = 6 题型 × 2 波次，每题 20–21 项原子 GT）

| 题型 (`archetype`) | 模拟真实公司研究场景 | 离线 Data Room 核心难点与陷阱 |
|---|---|---|
| `initiation_dcf` | **深度首次覆盖与年中 LTM 内在价值重估** | FY24 终止经营追溯重述、10-Q（千美元）与 10-K（百万美元）混合单位 LTM 拼接、剔除被取代快报与激进 Non-GAAP 加回、TSM 剔除价外期权、ASC 842 租赁 + 剔除限制性现金、104 周实证 OLS 回归 Beta + 排除未动用授信算 WACC、5 年 FCFF DCF 与评级、Item 9A ICFR & 大客户集中度核查 |
| `comps_calendarized` | **跨公司可比估值与财年日历化竞争格局** | 5 家同行含 **12/31、9/30、1/31、6/30 财年错配**（强制做 6M/9M/Q1 日历化）、欧元同行强制区分 **LTM 均价汇率（损益表）vs 估值日即期汇率（EV/资产负债表）**、自动识别并剔除正在现金私有化的套利失真同行 |
| `forensic_qoe` | **财务质量排雷与会计异常深度诊断** | 量化坏账准备计提率下调带来的人为 EBIT 虚增、剔除一次性资产处置收益与管理层激进 SBC/经常性重组加回、Sloan 应计比率、SBC 调整后 FCF、DSO 恶化与营运资本现金黑洞（CCC）、按清洁口径重测银行杠杆/利息覆盖契约违约（管理层口径看似安全实则违约） |
| `segment_sotp` | **多业务分部拆解与 SOTP 分类加总估值** | FY25 业务架构重组导致旧 10-K 分部边界失效（须用 FY25 附注 14 追溯重述表）、处理分部间抵消与未分配总部费用、分别剔除 3 组纯业务同行中的失真异常值、按 EBITDA 加权混合倍数对总部费用进行负向资本化并测算集团折溢价 |
| `ma_capital_allocation` | **重大并购重构、资本配置与信用压力测试** | 区分账面价值与**债务本金面值**（未摊销发行折价陷阱）、PPA 商誉与无形资产摊销、含分期协同效应与现金机会成本的 Year-1 EPS 增厚/稀释判定、含/不含商誉 ROIC、回购被 SBC 稀释抵消比例、未来 24 个月债务到期墙 +250 bps 利率冲击压力测试 |
| `turnaround_unit_econ` | **单位经济模型、经营杠杆与情景压力测试** | 拆离高毛利订阅业务与低毛利实施服务（纯订阅毛利率 vs 混合毛利率）、按 Note 6 拆分获客 S&M 与续约 S&M 算真实 CAC / 回本周期 / LTV:CAC、Rule of 40、EBIT 盈亏平衡订阅收入、Base/Bull/Bear 概率加权目标价与盈亏不对称比 |

> **严格反先验均衡（Counterbalancing）**：同一题型在 Wave 1 与 Wave 2 间严格翻转核心结论（如 `OVERWEIGHT` vs `UNDERWEIGHT`、`DISCOUNT_TO_PEERS` vs `PREMIUM_TO_PEERS`、`COVENANT_COMPLIANT` vs `COVENANT_BREACH`、`DISCOUNT_OVER_15PCT` vs `PREMIUM_OVER_15PCT`、`DILUTIVE` vs `ACCRETIVE`、`ASYMMETRIC_SHORT` vs `ASYMMETRIC_LONG`），且正/负例布尔排雷项均衡分布。

### 3. 零偏好、长度无关的 Pure-GT 评分设计（`verifier.py`）

- **总分结构**：`reward = max(0, 0.80 * Excel_4Pillar_GT + 0.20 * Report_Headline_Grounding - Contradiction_Penalty)`
  - **`output.xlsx`（80%）**：按 `metric_id` 语义匹配（不锁死工作表名或行号，支持自由增加辅助建模 Tab），四支柱加权：`P1_reconciliation (25%) + P2_forensics_ops (25%) + P3_valuation_credit (35%) + P4_diagnostics (15%)`。按指标类型分层容差（`raw_accounting` 0.15%、`bridge_ltm` 0.30%、`derived_ratio` 0.50%、`valuation_dcf` 1.00%、`rate_pct` ±6 bps、`rate_bps` ±3 bps、严格正负号校验）。
  - **`report.md`（20% + 跨文件/文内矛盾惩罚）**：校验 8–9 个核心 Headline GT 结论是否在公司研究报告中准确呈现且与 `output.xlsx` 一致；若报告中出现与 Excel 矛盾或自相矛盾的数值/互斥评级（Anti-Shotgunning），每处扣 0.05（上限 0.25）。
  - **绝对零长度偏置与零风格偏好**：不使用 LLM-as-a-Judge，不设任何篇幅/文采/结构加分，也不考核主观引证集合全等。

---

## 三、首批 12 题实出清单与 120 项自动化元验收结果

运行一键生成与 10 项正反例/元验证脚本：

```bash
python3 -B secana_benchmark/build_all.py --seed 202611 --waves 2 --out build/secana12/tasks --manifest build/secana12/manifest.json
python3 -B secana_benchmark/accept.py build/secana12/tasks --save build/secana12/acceptance.json
```

**全套 12 题 × 10 项对抗检验 = 120/120 全部通过**（完整数据见 [`secana_eval_results/acceptance.json`](secana_eval_results/acceptance.json) 与 [`secana_eval_results/manifest.json`](secana_eval_results/manifest.json)）：

| 任务 ID | 公司 (`Ticker`) | 指标数 | Oracle (精简) | Path B 公开重算 | **3× 冗长 Oracle** | **长度偏置 Δ** | 乱序/改表名 Excel | 3× 冗长错解 | 业务陷阱错解 | 研报-模型矛盾 | 缺研报 | 空交 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [`secana-01-initiation-dcf-w1`](secana_eval/secana-01-initiation-dcf-w1/instruction.md) | Vektor Cloud (`VKTR`) | 21 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.114 | 0.550 | 0.800 | 0.000 |
| [`secana-02-comps-calendarized-w1`](secana_eval/secana-02-comps-calendarized-w1/instruction.md) | Northstar Logistics (`NSLT`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.114 | 0.550 | 0.800 | 0.000 |
| [`secana-03-forensic-qoe-w1`](secana_eval/secana-03-forensic-qoe-w1/instruction.md) | Meridian Industrial (`MRIS`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.448 | 0.550 | 0.800 | 0.000 |
| [`secana-04-segment-sotp-w1`](secana_eval/secana-04-segment-sotp-w1/instruction.md) | Solstice Diversified (`SDTC`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.145 | 0.550 | 0.800 | 0.000 |
| [`secana-05-ma-capital-allocation-w1`](secana_eval/secana-05-ma-capital-allocation-w1/instruction.md) | Atlas Flow Control (`AFCH`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.137 | 0.550 | 0.800 | 0.000 |
| [`secana-06-turnaround-unit-econ-w1`](secana_eval/secana-06-turnaround-unit-econ-w1/instruction.md) | PulseMetric Workflow (`PMWF`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.303 | 0.550 | 0.800 | 0.000 |
| [`secana-07-initiation-dcf-w2`](secana_eval/secana-07-initiation-dcf-w2/instruction.md) | Helios MedTech (`HLMT`) | 21 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.114 | 0.550 | 0.800 | 0.000 |
| [`secana-08-comps-calendarized-w2`](secana_eval/secana-08-comps-calendarized-w2/instruction.md) | Cobalt Precision (`CBPI`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.035 | 0.172 | 0.550 | 0.800 | 0.000 |
| [`secana-09-forensic-qoe-w2`](secana_eval/secana-09-forensic-qoe-w2/instruction.md) | Crestline Medical (`CLMD`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.448 | 0.550 | 0.800 | 0.000 |
| [`secana-10-segment-sotp-w2`](secana_eval/secana-10-segment-sotp-w2/instruction.md) | Kestrel Photonics (`KPSC`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.145 | 0.550 | 0.800 | 0.000 |
| [`secana-11-ma-capital-allocation-w2`](secana_eval/secana-11-ma-capital-allocation-w2/instruction.md) | Stratos Aerospace (`STAC`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.137 | 0.550 | 0.800 | 0.000 |
| [`secana-12-turnaround-unit-econ-w2`](secana_eval/secana-12-turnaround-unit-econ-w2/instruction.md) | Ironbark Fleet (`IBCF`) | 20 | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | 0.000 | 0.303 | 0.550 | 0.800 | 0.000 |

---

## 四、Harbor 运行与无限扩容命令

```bash
# 1. Harbor Oracle 12/12 全量验收（保证全部 reward = 1.0）
harbor run -p secana_eval -a oracle -n 4 --jobs-dir "$PWD/secana_jobs" --job-name oracle-12

# 2. Frontier Model 并发评测示例
harbor run -p secana_eval -a claude-code -m anthropic/claude-opus-4-6 -n 4 \
  --jobs-dir "$PWD/secana_jobs" --job-name eval-claude-opus

harbor run -p secana_eval -a codex -m openai/gpt-5 -n 4 \
  --jobs-dir "$PWD/secana_jobs" --job-name eval-gpt5

# 3. 零人工一键扩容至 30 题（5 waves × 6 archetypes，新随机种子）
python3 -B secana_benchmark/build_all.py --seed 202701 --waves 5 --out build/secana30/tasks --manifest build/secana30/manifest.json
python3 -B secana_benchmark/accept.py build/secana30/tasks --save build/secana30/acceptance.json
```
