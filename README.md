# DCFEval v4 — Institutional Deep-Water Edition

DCFEval 是面向财务建模 Agent 的三阶段 Harbor 基准。默认发布 30 道从空白 Excel 工作簿开始的题目，覆盖 3 波 × 10 种行业经营机制。每题的交付物包括五年三表、企业估值、可转债稀释、5×5 每股估值敏感性和投资委员会备忘录。[题目清单](results/manifest.json) · [SaaS 样题](DCFEval/dcf-01-saas/instruction.md)

| 主估值方法 | 年中折现 | 年末折现 |
|---|---:|---:|
| 永续增长 | 8 | 7 |
| 退出 EBITDA | 8 | 7 |

矿山 07 和 27 的经济储量在 FY2030 耗尽，两种方法的终值均为零。矿山 17 可以经济地补充储量，具有正终值。

## 材料与建模

每题初始提供八份公开材料。两份子公司年报披露历史财务数据，经营备忘录和董事会预算提供五年经营计划，财资附注和同业研究披露资金、估值与市场参数。另有董事会治理更新与 ESG 摘要。

- North 以千欧元列报。South 在偶数题以千美元、奇数题以千英镑列报。历史损益按平均即期汇率折算，资产负债及债务用期末汇率。未来外币销售按各年度远期报价折算，固定费用和计划还本以欧元计价。
- 两套税损余额分别跟踪实际融资及全权益融资口径。年度抵扣上限与法定到期年共同影响现金税和 FCFF。
- 公司在计划还本后维持最低非受限现金，按需动用循环额度并强制清扫盈余现金。定期贷款、循环贷款及未使用额度的承诺费按期初余额计提。
- 每个 EV 分别进行公允价值权益桥和 If-Converted 判断，包括各情景、敏感性矩阵及第三阶段交叉估值。

## 提交与评分

| 阶段 | 工作内容 | 权重 |
|---|---|---:|
| 1 | 从年报建立 Ledger，完成历史与预测三表、主估值和备忘录 | 35% |
| 2 | 在原工作簿中修订预算收款期和一次性资本支出，更新备忘录 | 35% |
| 3 | 保留前阶段主估值并追加互补终值估算、中点和方法差异 | 30% |

`dcf_gate submit N /work/model.xlsx` 冻结工作簿与当期 `/work/ic_memo.md`，按顺序解锁导师指令。验证器检查工作表顺序与可见性、坐标与标签、定义名称与来源、已有结果、未受影响的公式。三阶段均通过才计作严格通过。[评分与工作簿约定](docs/SCORING_AND_REFERENCE_PIPELINE.md)

## 复现与验证

在仓库根目录运行，依赖 Python、openpyxl 与无头 LibreOffice Calc。更改 `--waves` 和 `--seed` 即可生成不同题集。构建命令会重建指定输出目录。

```bash
python3 dcf_benchmark/build_all.py --waves 3 --seed 2026 --out DCFEval --manifest results/manifest.json
python3 dcf_benchmark/audit_sources.py DCFEval
python3 dcf_benchmark/public_valuation.py DCFEval
python3 dcf_benchmark/accept.py DCFEval results/acceptance.json trajectories/oracle
```

路径 A 从规范化输入按间接法生成答案。路径 B 从公开材料建立 Excel 公式，由 Calc 重算。路径 C 从年报、预算和附注以 44 位 Decimal 按直接法计算，从客户收款中扣除供应商付款、现金费用、无杠杆现金税和资本支出。公开材料往返审计和 Decimal 验证各检查 30 题 × 3 阶段 × 6 状态，共 124,380 个目标值，绝对误差要求小于 `1e-8`。[GT 核验](docs/GT_VALIDATION.md)

验收报告逐题保存参考解、等价布局和反例的结果。全套通用反例集中在首题，外币报价、税损到期及矿山终值在适用题目上另行检验。可通过 `--full-negatives-waves N` 在前 N 波重复通用反例。[Calc 验收报告](results/acceptance.json) · [三阶段提交轨迹](trajectories/oracle)

早期模型实测数据见 [v3 排行榜](results/v3_leaderboard.json)。
