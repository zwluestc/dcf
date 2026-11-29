# DCFEval v2 · 财报建模与存量模型修复

DCFEval v2 包含 20 道离线 Harbor 财务建模题，覆盖 10 种经营模式。默认题集中，14 题从空表开始，6 题修复存量模型（02、05、09、11、14、18）。两种作业使用同一分布生成的公司、财务数据和预算。每题都要求提交可在 LibreOffice Calc 中重算的 `/work/output.xlsx`。[题目清单](results/manifest.json)

每题提供九份公开文件。建模者须辨认两家子公司的披露单位、比较期、更正附注及债务到期结构，整理 28 条带来源的 FY2025 明细，再预测 FY2026–2030 三张报表与 FCFF。董事会治理及 ESG 简报用于检验资料筛选。修复题另附 15 张工作表的旧模型，须更新四个控制输入和历史明细，修正贯穿五个预测年度的底稿公式，以及一处独立的估值桥错误。[建模样题](DCFEval/dcf-01-saas/instruction.md) · [修复样题](DCFEval/dcf-02-foundry/instruction.md)

`Inputs!B3` 切换 Bear、Base、Bull，分别调整售价和回款天数。Base 下仍独立测试售价、回款和无风险利率。每份工作簿在 `DCF!E5:I9` 用显式公式计算 25 个每股价值，中央格与基准估值一致。评分器核验公式、来源和会计勾稽。修复时可以调整显示格式和列宽，也可以用等价公式改写底稿。[评分与验收说明](docs/SCORING_AND_REFERENCE_PIPELINE.md)

## 复现

在仓库根目录运行以下命令。生成和来源审计依赖 Python 3.9+ 与 openpyxl，完整验收另需 LibreOffice Calc。生成器会重建指定的输出目录。

```sh
python3 dcf_benchmark/build_all.py --seed 2026 --waves 2 --out DCFEval --manifest results/manifest.json
python3 dcf_benchmark/accept.py DCFEval results/acceptance.json trajectories/oracle
```

用相同种子加上 `--all-takeover` 可将同一批公司全部生成为修复题。

```sh
python3 dcf_benchmark/build_all.py --seed 2026 --waves 2 --all-takeover --out repair20/DCFEval --manifest repair20/manifest.json
```

两种生成方式分别核对 24,480 个数值目标，覆盖 Base、Bear、Bull 和三项独立扰动。每道题的 `tests/` 和 `solution/` 供验证使用。给独立 Agent 的材料为题面和 `environment/data/`。

默认 v2 题集的 LibreOffice 验收结果为 **oracle 20/20 满分**。14 份替代布局和 6 份改过显示格式的等价修复也全部通过严格评分。14 份仅写错折旧公式的工作簿保留全部 60 项基准与扰动勾稽，得分在 0.5596 至 0.5993 之间。包含这些工作簿在内，验收共覆盖 232 个提交样例。[逐题验收结果](results/acceptance.json)

## 历史模型评测

下表为旧版题集的平均得分。分母为 20 题，唯有标注的 main 结果为当时已评分的 17 题。v2 的 oracle 是公式参考解，其逐题验收与历史模型试验分别归档。[v1 混合题集报告](results/domestic-thinking/report.md) · [v1 全修复逐题分数](results/repair20/trials.csv) · [main 固定版本报告](https://github.com/zwluestc/dcf/blob/54179c302783d73b8894f04f8dfbdd79b879d951/README.md)

| 模型 | main 从零建模 | v1 混合 | v1 全修复 |
|---|---:|---:|---:|
| GPT-6.2 Sol | 100.00% | 100.00% | 100.00% |
| GPT-6.1 Sol | 100.00% | 79.88% | 85.00% |
| DeepSeek V4.1 Flash | 89.02% | 68.43% | 71.97% |
| Kimi K3.1 Pro | — | — | 60.00% |
| Qwen4 Max | 79.84%（17 题） | 57.75% | 24.93% |
| GLM 5.3 | 44.91% | — | — |
