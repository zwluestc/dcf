# SECANA 公司研究 · 新 20 题与四模型试测

这批题衡量分析师能否从多份合成公司披露中识别有效口径，重建财务指标，并让估值或信用结论与工作簿一致。20 题覆盖 18 个公司代码、6 类委托、404 个可核验的工作簿指标。公司和财报按规则合成，题面和材料使用英文。材料随题离线提供；本批覆盖公司研究中的定量分析，未测试开放网络检索、真实行业竞争格局调查或访谈取证。

[Harbor 题包](../exports/secana20-20261129-harbor.zip) · [题目清单与公司、行业映射](manifest.json) · [示例题面](tasks/secana-01-initiation-dcf-w3/instruction.md) · [造题代码](../secana_benchmark/build_all.py)

| 委托 | 新题数量 | 代表任务 |
|---|---:|---|
| 首次覆盖与 DCF | 4 | 重建 LTM 口径，估 WACC、内在价值与评级 |
| 可比公司估值 | 4 | 对齐财年，剔除异常同行，估算相对定价 |
| 盈余质量与信贷 | 3 | 调整 EBITDA，复核债务契约 |
| 分部估值 SOTP | 3 | 匹配分部同行，资本化总部费用，计算折溢价 |
| 并购与资本配置 | 3 | 重做购买价分摊、合并 EPS 与再融资压力测试 |
| 经营逆转与单位经济 | 3 | 评估队列及单位经济、流动性和情景回报 |

## 试测结果

每类取第一个实例，事先固定同一组 6 题，四个模型各答一次。下表的加权均分按题平均，Excel 指标命中数按 121 个数值、枚举及布尔字段逐项汇总。综合分含工作簿（80%）、报告（20%）和跨文件矛盾扣分。

| 模型 | 综合均分 / 100 | 满分题数 | Excel 指标命中 |
|---|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | 100.00 | 6/6 | 121/121 |
| GPT-6.2-Sol | 98.80 | 5/6 | 121/121 |
| GLM-5.3 | 98.50 | 4/6 | 119/121 |
| Qwen4-Max | 92.07 | 4/6 | 117/121 |

逐题综合分（满分 100）：

| 任务 | GPT-6.2-Sol | DeepSeek | GLM | Qwen |
|---|---:|---:|---:|---:|
| [DCF](tasks/secana-01-initiation-dcf-w3/instruction.md) | 92.78 | 100.00 | 97.20 | 59.91 |
| [可比公司](tasks/secana-02-comps-calendarized-w3/instruction.md) | 100.00 | 100.00 | 93.78 | 100.00 |
| [盈余质量](tasks/secana-03-forensic-qoe-w3/instruction.md) | 100.00 | 100.00 | 100.00 | 100.00 |
| [分部估值](tasks/secana-04-segment-sotp-w3/instruction.md) | 100.00 | 100.00 | 100.00 | 92.50 |
| [并购](tasks/secana-05-ma-capital-allocation-w3/instruction.md) | 100.00 | 100.00 | 100.00 | 100.00 |
| [经营逆转](tasks/secana-06-turnaround-unit-econ-w3/instruction.md) | 100.00 | 100.00 | 100.00 | 100.00 |

24 份有效交卷中，21 份一次执行成功，3 份使用了允许的一次执行修复。早期适配器误用了被截短的 Harbor 目录名，导致 8 个 trial 在调用模型前终止；修正后补跑同题。一个 Qwen 补跑进程在 Docker 启动检查阶段退出，重启后正常交卷。以上启动失败均未产生模型答案。

[逐题分数、失分字段、作答轮数、耗时与网关返回的 token 数](scores.json) · [24 份交卷的 Excel、报告和评分明细](submissions.zip) · [固定的六题列表](pilot_tasks.json)

## 怎样理解分数

- 第 1 题可区分实质性的估值错误。Qwen 对无风险利率多做了一次百分比换算，WACC 为 6.15%，参考值为 9.36%；每股估值从参考的 34.17 美元偏到 68.12 美元。
- 评分也会误伤正确答案。第 1 题 GPT-6.2-Sol 的 21 个表格指标全对，报告正确给出 OVERWEIGHT，但阐述其他评级的适用条件被当成矛盾，整题为 0.927778。第 2 题 GLM 选对被排除的同行，仅少写公司名末尾的句点，工作簿和报告均被扣分。
- 报告分容易高估研究质量。额外反例保留正确工作簿，将报告替换成中性填充文本和倒序排列的关键数值及枚举，不包含指标名、单位、证据或推理。20/20 的报告分及整题分都达到 1.0。现有评分器在找不到对应字段时可以在全文中匹配一个数值。[反例代码](audit_report.py) · [逐题反例结果](report-control.json)
- 六题样本检验了建模和交付流程。部分政策材料明示计算公式，所有模型拿到相同材料，因此这些结果只支持对本批任务的描述。正式扩题前，建议优先为报告的关键结论建立“指标、单位、值、证据出处”对应关系，并用政策阈值说明、近似公司名和无标签数字列表校准评分器。

## 运行条件与复现

参考解从公开材料独立重算后，20/20 与合成真值一致。用同一种子再次生成的 20 题，题面、披露数据、真值和工作簿单元格内容逐题一致。20 道 Harbor Oracle 全部 1.0。每题 10 项验收覆盖公开重算、报告长度变化、表格重排、错误结果、互相矛盾与缺交等情况。[200 项验收](acceptance.json) · [Harbor Oracle 全量分数](oracle.json)

Harbor 0.24.0 在隔离容器中执行模型提交的 Python，在单独的 verifier 环境里评分。公共提示含题面、所有公开文档和展开为单元格的空白模板。只有执行报错或缺交文件时允许修复一次，修复提示只附程序诊断。未向模型提供评分反馈。GPT-6.2-Sol 使用 Responses 接口，reasoning effort 为 max，请求输出上限 16,000；DeepSeek 和 Qwen 开启 thinking，请求上限 200,000；GLM 开启 thinking，网关接受的上限为 131,072。预算随提供方不同，耗时也包含提供方排队。

本机为复用已有依赖，在任务副本中替换了 Dockerfile 的基础环境，使用预装 openpyxl、LibreOffice 的 Debian 12 镜像 `dcfeval-calc:v1`（镜像 ID `sha256:91d09e02d59a59fd6036d75cc51b0607524f7406803df49885dc0051cc0b435b`）。题面、数据、解答、验证器及 task.toml 均与交付题包一致。发布包包含可从 Debian 构建的 Dockerfile。安装支持的 Python 环境、Docker、Harbor 0.24.0、openpyxl 和 curl 后，从仓库根目录执行：

```bash
# 生成到新的空目录，保留冻结的评测实例
python secana_benchmark/build_all.py --seed 20261129 --waves 4 --start-wave 3 --count 20 \
  --out build/regenerated/tasks --manifest build/regenerated/manifest.json
python secana_benchmark/accept.py build/regenerated/tasks --save build/regenerated/acceptance.json
harbor run -p secana20/tasks -a oracle -n 4 --jobs-dir "$PWD/build/replay" --job-name oracle20
python secana20/audit_report.py secana20/tasks

# 在宿主机设置 SECANA_SOL_API_KEY 或 SECANA_SOL_KEY_FILE，并设置 ENVMUX_BASE_URL。
# 国内网关密钥可由隐藏提示读取，或使用 ENVMUX_API_KEY。
python secana20/pilot.py --tasks secana20/tasks --jobs build/replay --workers 2
python secana20/summarize.py build/replay --save build/replay/scores.json --archive build/replay/submissions.zip
```

本批修正了并购题的一项生成假设。第 5 题的合并 EPS 仅增厚 0.130667%，旧生成器强制要求变动幅度超过 2%，会在这一组合理的交易条款上中止。现在按实际 EPS 判断增厚或摊薄。Harbor 的数值奖励写入 `reward.txt`，嵌套评分明细另存 `details.json`。原有 12 题同步采用该输出格式并重新通过 120 项验收。
