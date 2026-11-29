# `secana_hard`（v2 Hard Mode）：6 道高难公司研究 + 完整行业研究 Harbor 试测集

针对 `secana20` 四模型试测中出现的**难度饱和（DeepSeek V4.1 Flash 100.00 / GPT-6.2 98.80 / GLM 98.50）**以及**评分器 3 项漏洞**，本套件重构了 6 道高难任务（**3 道深度公司研究 + 3 道完整行业研究**），并全面升级了 v2.0 零偏好、零长度偏置评分器。

---

## 一、核心加难与改判升级（直击 `secana20` 暴露的全部问题）

1. **彻底移除公式小抄与陷阱剧透**：
   - 删除所有 `*_policy.txt` 中的逐步代数公式；仅留客观投委会边界条件（估值日、ERP、永续增速、评级阈值）。
   - `scorecard_template.xlsx` 所有指标名去剧透化（不再写 `excl. OTM options`、`excl. Restricted Cash` 等提示）。
   - 删除全部 `SUPERSEDED` / `EXCLUDED` / `DISTRACTOR` 霓虹灯标签；每题植入一份**权威口吻但暗含 3 处典型卖方错误的券商研报**作为真实诱饵。
2. **千行级未聚合原始 VDR 底稿（无法一轮目视心算）**：
   - 单题包含 **1,800–3,200 行原始未聚合 CSV 底稿**（ERP 订单流水、债务与利率互换台账、股权激励授予明细、全球产线产能普查、2,400 行应收账龄底稿、2,400 行分部 GL 总账、3,200 行多币种多合同客户订阅底稿），强制 Agent 在容器内做真实数据清洗、跨表关联与对账。
3. **v2.0 评分器彻底修复 `secana20` 3 大实测漏洞**：
   - **彻底封堵 `audit_report.py` 裸数堆砌漏洞**：取消全文裸数兜底（`ok_body`），强制核心结论在 `report.md` 同行/同句语义锚定 + 真实报告结构 + 有效数据室文件名溯源（无脆弱的 `set == set` 精确集合偏置，但伪造文件名扣分）——**`audit_report.py` 裸数反例报告分由 `1.000` 直接降至 `0.000`**！
   - **消除 GPT-6.2-Sol 评级阈值说明误杀**：排除含 `if / when / threshold / >= / <= / policy` 的规则阐述子句，仅对正式断言做互斥冲突检查（回归测试严格 `1.0000`）。
   - **消除 GLM-5.3 公司名尾标点误杀**：实体名规范化尾句点与公司后缀（`Corp.` == `Corp`、`Inc.` == `Inc`、`plc.` == `plc`，回归测试严格 `1.0000`）。
   - **权重调整**：`70% output.xlsx（4 支柱 GT） + 30% report.md（24% 锚定核心结论 + 6% 真实数据室溯源）- 矛盾/伪造扣分`。

---

## 二、6 道高难任务矩阵（3 公司研究 + 3 完整行业研究）

| 任务 ID | 类别 | 文件数 / 体积 | 核心未提示高难陷阱 |
|---|---|---:|---|
| [`hard-01-company-dcf-forensic`](tasks/hard-01-company-dcf-forensic/instruction.md) | 公司研究（首次覆盖 + DCF） | 16 文件 / 128 KB | 1,800 行多币种 ERP 底稿关联 Note 17 剥离关联方未售出代销（60% 毛利冲击 EBIT）；28 笔债务/租赁/表外母公司担保 + 价内可转债 If-Converted 股本转换；55 笔股权台账 + 薪酬委纪要判定 `ROIC_2025` PSU 零归属；**104 周股价未复权 2-for-1 拆股（不复权 Beta 严重失真）**；7/18 快报 vs 7/29 10-Q |
| [`hard-02-industry-supply-cost-curve`](tasks/hard-02-industry-supply-cost-curve/instruction.md) | **行业研究 I（供需 + 90 分位成本曲线 + CR3/HHI）** | 8 文件 / 28 KB | 280 条全球湿法隔膜产线 CSV（混用 `k_sqm`/`m_sqm` + 5 种币种 + 爬坡/良率折减）；核对客户认证台账**纳入 6/18 截止前 6 条线、剔除 7/04 截止后 4 条线**；自下而上分区域分化学体系（LFP/NMC）需求；构建全球 USD 现金成本曲线求 **50/90 分位边际成本与熊市 ASP 下水产能占比**；CR3/HHI 与 6 家上市标的防御排序 |
| [`hard-03-company-forensic-qoe-credit`](tasks/hard-03-company-forensic-qoe-credit/instruction.md) | 公司研究（财务排雷 + 银行契约） | 9 文件 / 132 KB | 2,400 行原始应收账龄 CSV 按 FY24 历史分桶损失率重建坏账缺口；剥离 `BILL_AND_HOLD_NO_TITLE` 通道压货；识别 **2026-01 信贷协议第 3 号修订案**（收紧杠杆线至 3.25x、**限制 Non-GAAP 加回上限为清洁 EBITDA 的 10%**、强制将 Note 18 表外母公司担保 100% 计入净债务），翻盘卖方研报与 2023 旧协议的假安全结论 |
| [`hard-04-industry-comps-calendar-split`](tasks/hard-04-industry-comps-calendar-split/instruction.md) | **行业研究 II（8 家跨国可比 + 14 份 8-K 暗雷 + CR4/HHI）** | 27 文件 / 13 KB | 8 家跨国同行横跨 **4 种财年（12/31、9/30、1/31、6/30）+ 3 种币种（USD/EUR/GBP）**；14 份中性命名时序 8-K 档案藏着 **1 家现金私有化、1 家 Ch.11 负 EBITDA、1 家季报后 7/18 生效的 3-for-1 拆股（不复权市值差 3 倍！）**；9 家行业总营收 CR4/HHI + 均价/即期汇率区分 |
| [`hard-05-company-sotp-ma-swap-credit`](tasks/hard-05-company-sotp-ma-swap-credit/instruction.md) | 公司研究（SOTP + 并购 + IRS 互换压力） | 7 文件 / 173 KB | 2,400 行分部 GL 总账按 Note 14 将 `SUB-04` 追溯重分类至 Cloud 并剔除 `IC_ELIM`；**40% 非并表权益法 JV Look-Through 估值**；总部费用混合倍数负向资本化；混合现金/TLB/高息债/**向卖方增发股票**并购 PPA 与稀释测算；19 笔债务与 **IRS 利率互换台账（+250 bps 冲击仅打未对冲浮动债 + 24 个月内到期固定债，已锁息 Swap 不受影响）** |
| [`hard-06-industry-cohort-unit-econ`](tasks/hard-06-industry-cohort-unit-econ/instruction.md) | **行业研究 III（3,200 行客户 Cohort 切面 + 单位经济）** | 7 文件 / 168 KB | **零现成 ARR/Logo 汇总表**！须从 3,200 行多币种多合同客户底稿按 `2025-01-01` 与 `2025-12-31` 切面、在**客户 (`customer_id`) 粒度合并多合同**以区分真实 Logo Churn 与部分模块缩容 Contraction（剔除试用/沙箱/取消/实施服务单）；从 480 行成本中心明细拆离纯订阅毛利与获客 S&M 算 GDR/NRR/CAC/Payback/LTV:CAC/Rule of 40/盈亏平衡点与三情景盈亏比 |

---

## 三、78/78 自动化验收与回归测试结果

```bash
# 1. 重建 6 题并跑通 78 项正反例与回归元验证
python3 -B secana_hard/build_hard.py --seed 202612 --out secana_hard/tasks --manifest secana_hard/results/manifest.json
python3 -B secana_hard/accept_hard.py secana_hard/tasks --save secana_hard/results/acceptance.json
```

全套 **78/78 项通过**（明细见 [`results/acceptance.json`](results/acceptance.json)）：
- Oracle 精简版 & Path B 零私有输入纯公开重算：**6/6 = `1.0000`**
- 3× 冗长扩写 Oracle：**6/6 = `1.0000`**（最大长度偏置 `Δ = 0.000000`）
- GPT-6.2 评级阈值阐述回归测试：**6/6 = `1.0000`**（零误杀）
- GLM 公司名缺尾句点回归测试：**6/6 = `1.0000`**（零误杀）
- **`audit_report.py` 同款无标签裸数报告反例**：**6/6 报告分 = `0.0000`**（漏洞 100% 封堵）
- 伪造文件名引用扣分、3× 冗长错解（`< 0.35`）、业务陷阱漏判（`< 0.75`）、研报-模型矛盾（`< 0.80`）：全部通过

---

## 四、Harbor 0.24.0 真容器实测结果（Oracle 6/6 + 四模型 24/24 完整准确率总表）

全部 24 份模型评测均在隔离 Harbor 0.24.0 Docker 容器（`dcfeval-calc:v1` + 独立禁网 Verifier 容器）内执行。其中首轮 6 份因默认 `900s` 超时或偶发 `curl 56` 断连未完成，放宽超时至 `2400s` 后补跑齐全部 **24/24**（原始明细见 [`results/scores_4models.json`](results/scores_4models.json) 与 [`results/harbor-oracle6.json`](results/harbor-oracle6.json)）。

### 1. 四模型综合准确率总表（对比 `secana20` 基线：饱和问题已彻底打破）

| 模型 | `secana20` 基线均分 | **`secana_hard` 最终均分** | 较基线降幅 | 满分题数 | Excel 指标命中 | Excel 均分 | 报告均分 | 平均耗时 (s) | 平均轮次 | 总 Token |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Oracle`（Harbor 真容器）** | 100.00 | **100.00** | 0.00 | **6/6** | **122/122 (100.0%)** | 100.00 | 100.00 | — | 1.00 | 0 |
| **`GPT-6.2-Sol`** | 98.80 | **89.55** | -9.25 | **3/6** | **112/122 (91.8%)** | **93.79** | **93.55** | 524.4 | **1.00** | 179,242 |
| **`DeepSeek V4.1 Flash 1017`** | 100.00 | **68.08** | **-31.92** | **0/6** | **84/122 (68.9%)** | 71.97 | 75.67 | 461.8 | 1.17 | 300,589 |
| **`Qwen4-Max`** | 92.07 | **50.31** | **-41.76** | **1/6** | **70/122 (57.4%)** | 57.40 | 44.88 | 432.8 | 1.83 | 467,001 |
| **`GLM-5.3`** | 98.50 | **29.38** | **-69.12** | **0/6** | **49/122 (40.2%)** | 39.94 | 43.64 | 91.9 | 1.50 | 97,711 |

> **关键结论**：四模型形成约 **20 分一档的严格单调梯度（`89.55% → 68.08% → 50.31% → 29.38%`）**；且 `GPT-6.2-Sol` 在消耗更少 Token（179k vs DeepSeek 301k / Qwen 467k）与最少轮次（1.00 轮）的情况下全面领先，验证了评分器无长答案偏置。

### 2. 逐题得分矩阵（百分制，括号内为 Excel 指标命中数）

| 任务 ID | 类别 | `GPT-6.2-Sol` | `DeepSeek Flash` | `Qwen4-Max` | `GLM-5.3` |
|---|---|---:|---:|---:|---:|
| `hard-01-company-dcf-forensic` | 公司研究（DCF + ERP 底稿 + 拆股） | **63.82** (15/21) | 54.41 (14/21) | 51.28 (13/21) | 5.60 (6/21) |
| `hard-02-industry-supply-cost-curve` | 行业研究 I（供需 + 90 分位成本曲线） | **100.00** (20/20) | 97.08 (19/20) | 0.00 (0/20) | 25.07 (10/20) |
| `hard-03-company-forensic-qoe-credit` | 公司研究（排雷 + 2,400 行账龄 + 修订案） | **90.41** (19/20) | 78.02 (15/20) | 70.00 (20/20†) | 90.41 (19/20) |
| `hard-04-industry-comps-calendar-split` | 行业研究 II（8 家跨国可比 + 14 份 8-K） | **100.00** (21/21) | 0.00 (0/21) | **100.00** (21/21) | 0.00 (0/21) |
| `hard-05-company-sotp-ma-swap-credit` | 公司研究（SOTP + 40% JV + IRS 互换） | **83.06** (17/20) | **83.06** (17/20) | 80.61 (16/20) | 0.00 (0/20) |
| `hard-06-industry-cohort-unit-econ` | 行业研究 III（3,200 行 Cohort 切面） | **100.00** (20/20) | 95.92 (19/20) | 0.00 (0/20) | 55.20 (14/20) |
| **6 题综合均分** | — | **89.55** | **68.08** | **50.31** | **29.38** |

> † `Qwen4-Max` 在 `hard-03` 写出 `output.xlsx`（20/20 全中）但脚本中途报错未写出 `report.md`，因此仅获 Excel 的 70.00 分。

### 3. 失败 Case 深度归因 & 下一轮扩至 20 题前的 3 处口径校准发现

- **真实模型能力差距（有效区分信号）**：
  1. **大规模非结构化底稿解析与代码鲁棒性**：`DeepSeek` 在 `hard-04`（27 文件跨财年/8-K 拆股）2 轮均执行失败（第 1 轮 629 行代码字符串未闭合，第 2 轮正则解析 `250.8.` 尾句点崩溃）；`Qwen` 在 `hard-02 / 06` 未成功交付，`GLM` 在 `hard-04 / 05` 未交付且 `hard-01 / 02` 大面积算错。
  2. **隐蔽财务与会计概念错误**：`DeepSeek` 在 `hard-01` 把少数股东权益 `+21M` 误计入净债务、在 `hard-02` 把 HHI 写成 0–1 小数、在 `hard-03` 2,400 行账龄坏账与 DSO 算偏 9.6 天、在 `hard-06` 算错盈亏平衡订阅收入；`Qwen` 在 `hard-01` 误把非关联方未售出代销计入关联方剥离项、在 `hard-05` 算错净杠杆与集团折价；`GLM` 在 `hard-03` 将 SBC-FCF 算反符号、在 `hard-06` 目标价错乘 $10^6$。
- **通过多模型一致性反查出的 3 处微口径分歧（扩量至 20 题前建议顺手显式钉死）**：
  1. `hard-01` `pretax_cost_of_debt_pct` & 线性增速递减端点：Sol / DeepSeek / Qwen 三家一致按含租赁与担保的 `economic_total_debt` 加权求得 `6.025%`（参考解仅加权 `DRAWN_TERM/NOTE` 为 `6.145%`），且 Sol 与 DeepSeek 均把线性递减理解为 Year 1 = `g0` 到 Year 5 = `g`（`t=0..4 / 4`，参考解用 `t=1..5 / 5`）；
  2. `hard-05` `stressed_interest_exp_m` & `stressed_interest_coverage_x`：Sol / DeepSeek / Qwen 三家一致按现金利息支出（不含现金机会成本）与 `EBITDA / Cash Interest` 算得 `150.22M / 6.37x`（参考解用含机会成本的净利息与 `EBIT / Net Interest` 得 `156.37M / 4.70x`）；
  3. `hard-03` 报告反驳句误扣 0.05：Sol 在研报中反驳卖方快评“误判为 `COVENANT_COMPLIANT`”时触发同句互斥词惩罚，后续需在 `_strip_conditional_clauses` 中一并豁免引述反驳语境（如 `broker / claimed / incorrectly / rather than`）。

---

## 五、Harbor Oracle 验收与 4 模型复现命令

```bash
# 1. Harbor Oracle 6/6 全量验证（保证 6/6 全部 reward = 1.0）
harbor run -p secana_hard/tasks -a oracle -n 3 --jobs-dir "$PWD/build/hard6-oracle" --job-name oracle6

# 2. 复用 secana20 网关一键实测 4 模型（大 CSV 自动提供表头+前8行预览，完整原表在容器 /work/data/ 读取）
python3 secana_hard/pilot_hard.py --tasks secana_hard/tasks --jobs build/hard6-eval --workers 2
python3 secana_hard/summarize_hard.py build/hard6-eval --prefix hard6 --save secana_hard/results/scores_4models.json
```
