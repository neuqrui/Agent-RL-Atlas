# Office / MCP · 从交付物和环境状态计算奖励

[安装与运行](../../README.md#office--mcp) · [训练任务包](https://huggingface.co/datasets/neuqrui/general-work-qwen38-27b) · [实验结果](https://neuqrui.github.io/Agent-RL-Atlas/#rl-eval)

从 Atlas 根目录进入 `harness-rl/`。下列命令只检查参数。

```bash
cd harness-rl
bash run.sh office plan
```

| 文件 | 工作 |
|---|---|
| [prepare.py](prepare.py) 和 [splits.py](splits.py) | 校验任务包、重建 RL 输入，按 ID 排除 Office 30 题与 MCP 23 题。 |
| [dataset.py](dataset.py) | 按聊天模板编码整段对话，只对 assistant 输出计算 SFT 损失。 |
| [runner.py](runner.py) | 在独立容器内运行 OpenCode，从交付文件或 MCP 环境变化中提取分数。 |
| [rubric_judge.py](rubric_judge.py) | 任务带有评分细则且设置了评审服务时，结合程序断言与模型评审。 |
| [length_turn_penalty.py](length_turn_penalty.py) | 在同一任务的采样组内计算输出长度和交互轮数惩罚。 |
| [options.sh](options.sh) | 配置运行器、并发数、超时和评审服务。 |

原实验的 398 个 RL 任务来自 449 个 SFT 任务。两阶段复用任务，评测 ID 单独留出。
