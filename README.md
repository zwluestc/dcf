# DCFEval v3 · Multi-Turn Long-Horizon Interactive Finance Agent Suite

DCFEval v3 用 20 个三阶段委托检验金融建模 Agent 能否在需求改变后继续维护同一份 Excel 模型。每次提交都会冻结一份工作簿，再向 Agent 开放下一封业务备忘录。默认 14 题从空表开始，6 题接手 15 张表的旧模型（02、05、09、11、14、18）。两种任务共覆盖 10 种经营模式。[题目清单](results/manifest.json)

| 阶段 | 在上一阶段基础上交付的内容 | 冻结文件（位于 `/work/deliverables/`） | 权重 |
|---|---|---|---:|
| 1 · 初始估值 | 从九份公开文件提取 28 条 FY2025 明细，建模 FY2026–2030 三张报表、FCFF、情景和 5×5 敏感性表。修复题还须更新旧输入和修正两处公式错误。 | `phase1_initial.xlsx` | 35% |
| 2 · 预算修订 | 按新备忘录调整两年的回款周期和单年设备支出，让变动传导至报表与原估值。 | `phase2_revised.xlsx` | 35% |
| 3 · 估值复核 | 在保留修订成果和主估值的同时，用另一种终值方法建立每股价值复核桥。 | `phase3_final.xlsx` | 30% |

提交第三阶段还会生成与最终快照逐字节相同的 `/work/output.xlsx`。建模者只需从题面和初始数据室开始。[建模样题](DCFEval/dcf-01-saas/instruction.md) · [修复样题](DCFEval/dcf-02-foundry/instruction.md)

## 运行任务

Harbor 1.4 任务自带 `dcf_gate`。将当前工作簿保存在 `/work/model.xlsx`，运行 `dcf_gate submit 1 /work/model.xlsx` 取得下一封备忘录，依次提交阶段 2、3。每题 Agent 时限为 1800 秒，独立验证器时限为 300 秒。

```sh
harbor run -p DCFEval -a oracle
harbor run -p DCFEval -a codex -m <model>
```

交互式评测器将每次试验放入独立、断网的 `dcfeval-calc:v1` 容器。模型通过 `list_files`、`read_file`、`run_python` 和 `submit_phase` 主动检查资料、修改工作簿。宿主机用 `ENVMUX_BASE_URL` 和 `ENVMUX_API_KEY` 调用 Chat Completions，网关不支持原生工具时自动改用 JSON 动作。Kimi 默认启用 thinking，可用 `--kimi-max` 显式启用最高推理强度。

```sh
python3 dcf_benchmark/long_horizon_eval.py --help
python3 dcf_benchmark/long_horizon_eval.py --dry-run-oracle --task dcf-02-foundry --jobs-dir dcf_benchmark/jobs/dry
python3 dcf_benchmark/long_horizon_eval.py --model openai/gpt-6.2-sol --workers 2 --max-turns 24 --jobs-dir dcf_benchmark/jobs/live
```

本地需已安装上述 Docker 镜像。干跑不需要密钥。每个新试验目录记录 `turns.jsonl`、`status.json`、各阶段快照和验证器报告，包含工具返回值、提交状态、分阶段得分、API 时间和推理 token 数。[交互式评测器](dcf_benchmark/long_horizon_eval.py)

## 生成与验收

在仓库根目录运行。生成和公开资料审计需要 Python 3.9+ 与 openpyxl，本地验收还需要 LibreOffice Calc；可通过 `SOFFICE` 指定程序路径。生成器会重建指定输出目录。

```sh
python3 dcf_benchmark/build_all.py --seed 2026 --waves 2 --out DCFEval --manifest results/manifest.json
python3 dcf_benchmark/accept.py DCFEval results/acceptance.json trajectories/oracle
python3 dcf_benchmark/report.py --models oracle=trajectories/oracle --json-out results/leaderboard.json
python3 dcf_benchmark/build_all.py --seed 2026 --waves 2 --all-takeover --out repair20/DCFEval --manifest repair20/manifest.json
```

默认和全修复配置各核对 74,280 个数值，覆盖三个阶段的 Base、Bear、Bull 和三种独立扰动。默认配置的 Calc 验收包括 20 份 Oracle、14 份不同布局、6 份等价修复，以及 278 个应当失分的反例。验收记录给出每题、每阶段的实际得分。[评分与参考解流程](docs/SCORING_AND_REFERENCE_PIPELINE.md) · [验收明细](results/acceptance.json) · [排行榜](results/leaderboard.json)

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
