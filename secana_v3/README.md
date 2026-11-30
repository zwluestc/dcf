# `secana_v3`（L1–L5 结构化客观验证）：10 题跨行业公司+行业研究 Harbor 基准

`secana_v3` 是基于 `secana_hard` 四模型 24 份实测复盘升级的新一代 **10 题跨商业模式金融研究 Benchmark**（5 道深度公司研究 + 5 道完整行业研究），首次把研报评估拆解为 **三文件互锁结构化交付（`output.xlsx` + `report_facts.json` + `report.md`）** 与 **五层纯确定性程序化评分（L1–L5，零 LLM-as-a-Judge、零主观偏好、零长度偏置）**。

---

## 一、核心升级架构（L1–L5 五层确定性校验）

$$\text{Reward} = \max\Big(0,\; 0.20\,S_{L1} + 0.30\,S_{L2} + 0.20\,S_{L3} + 0.15\,S_{L4} + 0.15\,S_{L5} - P_{\text{inconsistency}} - P_{\text{hallucination}}\Big)$$

| 层级 | 权重 | 核心检验能力 | 程序化 GT 与反作弊机制 |
|---|---:|---|---|
| **L1. 原生数据准确 & 多表一致性** | 20% | 原始千行 VDR 对账、跨文件 (`xlsx` vs `json` vs `md`) 与 **正文内多张 Markdown 表格自洽** | 同一 `metric_id` 在跨文件或正文多表间数值打架直接扣 `P_inconsistency`（每处 `-0.04`，上限 `-0.20`）；锚定错误数字或伪造底稿文件名扣 `P_hallucination`（每处 `-0.04`，上限 `-0.15`） |
| **L2. 复合计算与口径准确性** | 30% | 复杂财务/行业建模（DCF、90 分位成本曲线、SOTP、Cohort 切面、RAB 监管模型、渠道 DOI） | 分级容差 + 符号错误直接判 0 + LibreOffice headless 公式重算 |
| **L3. 结论极性（一/二阶导）& 图文自洽 & 溯源** | 20% | **专抓“营收上涨但增速放缓却说成增速加快”** + 离散结论 + 底稿文件名溯源 | 核对 `trends` 的一阶 `UP/DOWN/FLAT` 与二阶 `ACCELERATING/DECELERATING/STABLE`；正文极性查杀先剥离**条件假设句**和**卖方反驳句**（零误杀）；继续 100% 封堵无标签裸数堆砌 |
| **L4. 财务/行业归因桥梁拆解** | 15% | 会计恒等式 / 供需桥梁分解（量/价/成本、ARR Waterfall、并购 EPS 拆解、晶圆厂毛利 bps 拆解） | 校验 Rank #1 & Rank #2 因子 ID、正负方向、贡献值与正文主因论述；造题强制 **Gap Gate**（`\|Top1\| / \|Top2\| >= 1.25x`） |
| **L5. 行业核心驱动与 `±1σ` Tornado 弹性排序** | 15% | **零人工写行业规则**！纯靠各题历史 1-sigma 波动率与估值模型偏导自动得出 Top-K 价值驱动因子 | 自动证明软件/SaaS 核心看 NRR/增速、盐矿/隔膜核心看单位现金成本、零售看同店 SSSG、半导体看晶圆厂开工率、公用事业看核准回报率；造题强制 **Gap Gate**（`1-2 >= 1.25x`, `2-3 >= 1.15x`） |

---

## 二、10 道跨商业模式题目矩阵（每题对应唯一数学 L5 Top-1 驱动因子）

| 题号 / Task ID | 行业与研究类型 | 原始底稿规模 | L3 一/二阶导背离陷阱 | L4 Top-1 归因桥梁 | L5 数学 Top-1 驱动（Gap 1–2） |
|---|---|---:|---|---|---|
| `v3-01-cloud-dcf-forensic` | 云基础设施（公司 DCF + ERP + 拆股） | 18 文件 / 133 KB | LTM 增速 `UP + DECELERATING`；1H26 `UP + ACCELERATING` | `one_time_litigation_addback` | **`ltm_organic_growth_pct`** (`1.50x`) |
| `v3-02-separator-supply-cost-curve` | 锂电湿法隔膜（行业供需 + 90 分位成本曲线） | 10 文件 / 33 KB | 行业需求 `UP + DECELERATING`；开工率 `DOWN` | `incumbent_qualified_capacity_additions` | **`unit_cash_cost_usd`** (`1.57x`) |
| `v3-03-medtech-forensic-qoe-credit` | 医疗/工业分销（公司财务排雷 + 账龄 + 修订案） | 11 文件 / 137 KB | 清洁营收 `UP + DECELERATING`；SBC-FCF `DOWN` | `disallowed_sbc_and_restructuring` | **`clean_ebitda_margin_pct`** (`2.57x`) |
| `v3-04-industrial-comps-calendar-split` | 工业自动化（行业 8 家跨国可比 + 14 份 8-K） | 29 文件 / 19 KB | 标的营收 `UP + DECELERATING`；同行倍数 `DOWN` | `peer_multiple_rerating` | **`peer_median_ev_ebitda_x`** (`1.52x`) |
| `v3-05-conglom-sotp-ma-swap-credit` | 科技工业集团（公司 SOTP + 40% JV + 并购互换） | 9 文件 / 178 KB | 重分类云营收 `UP + ACCELERATING`；并购 EPS `DOWN` | `target_standalone_ebit_after_tax` | **`cloud_ev_rev_x`** (`6.37x`) |
| `v3-06-saas-cohort-unit-econ` | 垂直工业 SaaS（行业 3,200 行客户 Cohort） | 9 文件 / 173 KB | 期末 ARR `UP + DECELERATING`；NRR `DOWN` | `new_logo_arr` | **`nrr_pct`** (`1.44x`) |
| `v3-07-salt-mining-unit-cost-dcf` | **盐矿/蒸发岩矿业（公司配额封顶成本 + ARO）** | 8 文件 / 216 KB | FOB 营收 `UP + DECELERATING`；吨毛利 `DOWN` | `unit_cash_cost_inflation` | **`unit_cash_cost_usd_t`** (`1.88x`) |
| `v3-08-retail-same-store-lease-qoe` | **全渠道专业零售（行业/公司 2,400 行门店 SSSG）** | 8 文件 / 208 KB | 总营收 `UP + DECELERATING`；成熟同店 SSSG `DOWN` | `new_store_opening_revenue` | **`mature_sssg_pct`** (`1.56x`) |
| `v3-09-semi-cycle-inventory-fab` | **模拟/功率半导体（行业 2,200 行渠道 DOI + 晶圆厂）** | 8 文件 / 191 KB | GAAP Sell-In `UP + DECELERATING`；终端 Sell-Through `DOWN` | `fab_underutilization_absorption` | **`fab_utilization_pct`** (`1.90x`) |
| `v3-10-power-utility-rab-tariff` | **管制电网与水电（行业/公司 RAB 核减 + 来水归一化）** | 7 文件 / 148 KB | 核准 RAB `UP + ACCELERATING`；合并 EBITDA `DOWN` | `merchant_hydro_normalization` | **`allowed_real_wacc_pct`** (`2.13x`) |

---

## 三、160/160 对抗验收 & Harbor 真容器 30/30（`v3-01`–`v3-06`）五模型实测结果

### 1. Harbor 0.24.0 真容器 Oracle 与五模型 L1–L5 分层雷达总表（`v3-01`–`v3-06`）

全部 30 份模型交卷均在隔离 Harbor 0.24.0 Docker 容器内执行（`0 Exceptions`），并用最终固化版 `verifier_v3.py`（160/160 回归通过、零误杀）统一重算（完整原始明细见 [`results/scores_v3_6tasks_5models.json`](results/scores_v3_6tasks_5models.json) 与 [`results/harbor-oracle10.json`](results/harbor-oracle10.json)）：

| 模型 | 综合均分 | 满分题 | 指标命中 | **L1 原生/一致** | **L2 复合建模** | **L3 极性/溯源** | **L4 归因桥梁** | **L5 Tornado 驱动** | 矛盾扣分 | 幻觉扣分 | 平均轮次 | 总 Token |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Oracle（Harbor 10/10）** | **100.00** | 10/10 | 100.0% | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 0.00 | 0.00 | 1.00 | 0 |
| **`GPT-6.2-Sol`** | **93.79** | **2/6** | **114/122** | **97.78** | **94.07** | **97.30** | **94.33** | **99.38** | **0.00** | **2.50** | **1.00** | 199,491 |
| **`Qwen4-Max`** | **83.93** | **2/6** | **109/122** | 88.69 | 88.57 | 86.85 | 77.67 | 96.25 | **0.00** | 3.83 | 1.50 | 340,822 |
| **`Kimi K3.1 Pro`（evamux）** | **83.74** | **2/6** | **107/122** | 87.20 | 88.08 | **95.43** | 81.00 | **96.46** | **0.00** | 5.83 | 1.33 | 348,613 |
| **`DeepSeek V4.1 Flash`** | **80.40** | **1/6** | **108/122** | 87.68 | 89.47 | 85.12 | 81.00 | 84.58 | 0.67 | 5.17 | 1.17 | 384,151 |
| **`GLM-5.3`** | **61.31** | **0/6** | **77/122** | 72.35 | 62.35 | 72.88 | 70.00 | 67.04 | 0.67 | 6.33 | 1.67 | 189,661 |

### 2. 逐题得分矩阵（`v3-01`–`v3-06`，百分制，括号内为 Excel 指标命中数）

| 任务 ID | `GPT-6.2-Sol` | `Qwen4-Max` | `Kimi K3.1 Pro` | `DeepSeek Flash` | `GLM-5.3` | L1–L5 核心实战发现 |
|---|---:|---:|---:|---:|---:|---|
| `v3-01-cloud-dcf-forensic` | **69.68** (14/21) | 40.34 (11/21) | 44.01 (12/21) | 42.43 (12/21) | 25.78 (7/21) | Sol 漏计租赁/担保 `165.5M`；其余四家均误剔非关联方未售出代销且 L4 均崩至 `0.20` |
| `v3-02-separator-supply-cost-curve` | **100.00** (20/20) | **100.00** (20/20) | **100.00** (20/20) | 98.42 (20/20) | 98.50 (19/20) | 五家全部通过数学 Tornado 命中隔膜 Rank #1 = `unit_cash_cost_usd` |
| `v3-03-medtech-forensic-qoe-credit` | 98.88 (19/20) | **100.00** (20/20) | 78.47 (16/20) | 75.77 (15/20) | 87.87 (18/20) | Kimi 与 DeepSeek 均在 2,400 行账龄坏账与 DSO/CCC 算偏，但 L4/L5 拿满 |
| `v3-04-industrial-comps-calendar-split` | **94.90** (21/21) | **94.90** (21/21) | **94.90** (21/21) | 93.33 (21/21) | 0.00 (0/21) | GLM 未交付；前四家 L1/L2/L5 全满，一致用上年同行中位数 `16.20x` 做 L4 基准（`L4=0.66`） |
| `v3-05-conglom-sotp-ma-swap-credit` | **100.00** (20/20) | 83.75 (20/20†) | **100.00** (20/20) | **100.00** (20/20) | 86.31 (18/20) | 口径校准后 Sol / Kimi / DeepSeek 三家齐拿 `100.00`；†Qwen 漏交 `report.md` |
| `v3-06-saas-cohort-unit-econ` | **99.30** (20/20) | 84.60 (17/20) | 85.04 (18/20) | 72.47 (20/20) | 69.40 (15/20) | Kimi 仅漏 Rule of 40 与盈亏平衡点；DeepSeek Excel 全对却在 L5 把 SaaS NRR 弹性算成 `0.0` |
| **6 题综合均分** | **93.79** | **83.93** | **83.74** | **80.40** | **61.31** | — |

### 3. 复现命令

```bash
# 1. 一键生成 10 道 Harbor 1.4 任务 + 跑通 160 项 L1-L5 对抗验收
python3 -B secana_v3/build_v3.py --seed 202612 --out secana_v3/tasks --manifest secana_v3/results/manifest.json
python3 -B secana_v3/accept_v3.py secana_v3/tasks --save secana_v3/results/acceptance_v3.json

# 2. Harbor 真容器 Oracle 10/10 验证
harbor run -p secana_v3/tasks -a oracle -n 4 --jobs-dir "$PWD/build/v3-oracle" --job-name oracle10

# 3. 4 模型 Harbor 真容器实测与 L1-L5 雷达汇总
python3 secana_v3/pilot_v3.py --tasks secana_v3/tasks --jobs build/v3-eval --workers 2 --prefix v3s6
python3 secana_v3/summarize_v3.py build/v3-eval --prefix v3s6 --regrade secana_v3/tasks --save secana_v3/results/scores_v3_6tasks_4models.json
```
