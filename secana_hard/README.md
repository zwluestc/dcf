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

## 四、Harbor Oracle 验收与 4 模型实测命令

```bash
# 1. Harbor Oracle 6/6 全量验收（保证 6/6 全部 reward = 1.0）
harbor run -p secana_hard/tasks -a oracle -n 3 --jobs-dir "$PWD/build/hard6-oracle" --job-name oracle6

# 2. 复用 secana20 网关一键实测 4 模型（大 CSV 自动提供表头+前8行预览，完整原表在容器 /work/data/ 读取）
python3 secana_hard/pilot_hard.py --tasks secana_hard/tasks --jobs build/hard6-eval --workers 2
```
