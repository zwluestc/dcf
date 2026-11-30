# DCFEval v3 · Multi-Turn Long-Horizon Equity Research

DCFEval v3 用 60 个三阶段股票研究委托检验 Agent 能否在预算和投资委员会要求变化后，持续维护同一份 Excel 模型和与之相符的 IC 备忘录。6 波委托包含 60 家公司、10 种经营模式。42 题从空表开始，18 题修复包含 15 张表的旧模型。永续增长或 EBITDA 退出倍数与年中或年末折现组成四个象限，每个象限 15 题。[题目清单](results/manifest.json)

| 阶段 | 在上一阶段基础上交付的内容 | 冻结文件（位于 `/work/deliverables/`） | 权重 |
|---|---|---|---:|
| 1 · 初始估值 | 从九份公开文件提取 28 条 FY2025 明细，建模 FY2026–2030 三张报表、FCFF、情景和 5×5 敏感性表。修复题还须更新旧输入和修正两处公式错误。 | `phase1_initial.xlsx` | 35% |
| 2 · 预算修订 | 按新备忘录调整两年的回款周期和单年设备支出，让变动传导至报表与原估值。 | `phase2_revised.xlsx` | 35% |
| 3 · 估值复核 | 在保留修订成果和主估值的同时，用另一种终值方法建立每股价值复核桥。 | `phase3_final.xlsx` | 30% |

每个阶段还冻结 `phaseN_ic_memo.md`，记录 WACC、Base 估值、三种情景的每股价值及转股状态。第三阶段增加补充估值、中点和方法价差，并发布与最终工作簿逐字节相同的 `/work/output.xlsx`。[建模样题](DCFEval/dcf-01-saas/instruction.md) · [修复样题](DCFEval/dcf-02-foundry/instruction.md)

估值桥从 FY2025 现金中扣除受限现金，加联营投资公允价值，减银行债务和少数股东权益公允价值。每个 EV 都独立判断可转债是否转股，覆盖主估值、25 个敏感性单元格及第三阶段补充估值。财资附注同时披露目标与账面杠杆、边际借款成本与历史票息、十年期国债与三个月期 Euribor、法定与历史有效税率。[财资附注样本](DCFEval/dcf-02-foundry/environment/data/treasury_note.md)

07、27、47 号矿山在 FY2030 耗尽且没有经济可行的替代储量，两种方法的终值均为零。敏感性表仍随 WACC 改变，因为五年经营现金流需要折现。17、37、57 号矿山有可持续替代储量，按签署的方法计算正终值。[耗尽矿山](DCFEval/dcf-07-mine/environment/data/operations_memo.md) · [持续经营矿山](DCFEval/dcf-17-mine/environment/data/operations_memo.md)

## 运行任务

Harbor 1.4 任务自带 `dcf_gate`。保存 `/work/model.xlsx` 和 `/work/ic_memo.md`，运行 `dcf_gate submit 1 /work/model.xlsx` 冻结两份文件并取得下一封指令，再依次提交阶段 2、3。每题 Agent 时限为 1800 秒，独立验证器时限为 300 秒。

```sh
harbor run -p DCFEval -a oracle
harbor run -p DCFEval -a codex -m <model>
```

交互式评测器将每次试验放入独立、断网的 `dcfeval-calc:v1` 容器。模型通过 `list_files`、`read_file`、`run_python` 和 `submit_phase` 检查资料并更新交付物。宿主机用 `ENVMUX_BASE_URL` 和 `ENVMUX_API_KEY` 调用 Chat Completions，网关不支持原生工具时自动改用 JSON 动作。`openai/gpt-6.1-sol` 和 `openai/gpt-6.2-sol` 默认使用最高推理强度，可用 `--no-sol-max` 关闭。Kimi 默认启用 thinking，指定 `--kimi-max` 后才请求最高强度。

```sh
python3 dcf_benchmark/long_horizon_eval.py --help
python3 dcf_benchmark/long_horizon_eval.py --dry-run-oracle --task dcf-02-foundry --task dcf-07-mine --jobs-dir dcf_benchmark/jobs/dry
python3 dcf_benchmark/long_horizon_eval.py --model openai/gpt-6.2-sol --workers 2 --max-turns 24 --jobs-dir dcf_benchmark/jobs/live
```

本地需已安装上述 Docker 镜像。干跑不需要密钥。每个新试验目录记录 `turns.jsonl`、`status.json`、各阶段快照和验证器报告，包含工具返回值、提交状态、分阶段得分、API 时间和推理 token 数。[交互式评测器](dcf_benchmark/long_horizon_eval.py)

## 生成与验收

在仓库根目录运行。生成和公开资料审计使用 Python 3.11+ 与 openpyxl。本地验收还需要 LibreOffice Calc，可通过 `SOFFICE` 指定程序路径。生成器会重建指定输出目录。

```sh
python3 dcf_benchmark/build_all.py --seed 2026 --waves 6 --out DCFEval --manifest results/manifest.json
python3 dcf_benchmark/accept.py DCFEval results/acceptance.json trajectories/oracle --full-negatives-waves 2
python3 dcf_benchmark/report.py --models oracle=trajectories/oracle --json-out results/leaderboard.json
python3 dcf_benchmark/build_all.py --seed 2026 --waves 2 --all-takeover --out repair20/DCFEval --manifest repair20/manifest.json
```

默认配置逐格核对 223,920 个数值，覆盖三个阶段的 Base、Bear、Bull 和三种独立扰动。两波全修复配置核对 74,640 个数值。Calc 验收对全部 60 题运行 Oracle，并对前 20 题运行 14 个不同布局、6 个等价修复及 425 个应当失分的反例。备忘录的每个字段都与数值答案和 Calc 实际结果双向核对。[评分与参考解流程](docs/SCORING_AND_REFERENCE_PIPELINE.md) · [验收明细](results/acceptance.json) · [排行榜](results/leaderboard.json)

## 历史模型评测

下表为旧版题集的平均得分。分母为 20 题，唯有标注的 main 结果为当时已评分的 17 题。[v1 混合题集报告](results/domestic-thinking/report.md) · [v1 全修复逐题分数](results/repair20/trials.csv) · [main 固定版本报告](https://github.com/zwluestc/dcf/blob/54179c302783d73b8894f04f8dfbdd79b879d951/README.md)

| 模型 | main 从零建模 | v1 混合 | v1 全修复 |
|---|---:|---:|---:|
| GPT-6.2 Sol | 100.00% | 100.00% | 100.00% |
| GPT-6.1 Sol | 100.00% | 79.88% | 85.00% |
| DeepSeek V4.1 Flash | 89.02% | 68.43% | 71.97% |
| Kimi K3.1 Pro | — | — | 60.00% |
| Qwen4 Max | 79.84%（17 题） | 57.75% | 24.93% |
| GLM 5.3 | 44.91% | — | — |
