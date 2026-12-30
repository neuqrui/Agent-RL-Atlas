# RUA · 从教师示范到在线 GRPO

[环境与参数](../../README.md#rua) · [数据和实验结果](https://neuqrui.github.io/Agent-RL-Atlas/#rua-sft) · [全双工控制台](../../rua_console/)

从 Atlas 根目录进入 `harness-rl/`。下列命令只检查参数。

```bash
cd harness-rl
bash run.sh rua plan
```

| 文件 | 工作 |
|---|---|
| [collect.py](collect.py) | 在 4 个标准 LIBERO 套件中逐个采集教师示范。每个任务取 30 个初态。 |
| [sft.py](sft.py) | 根据环境终局筛选成功示范，去重，保留图片、工具定义和多轮消息。 |
| [pro.py](pro.py) | 按 LIBERO-PRO 的任务和初态划分训练、验证和测试。 |
| [runner.py](runner.py) | 连接训练网关，在独立仿真进程中运行策略并读取终局奖励。 |
| [sc_heads.py](sc_heads.py) | 将采样时保留的分布与模型生成的 token 对齐，跳过环境反馈。 |
| [options.sh](options.sh) | 配置机器人运行参数、Score Centering 和损失计算。 |

完整协议的 800 条初态中，有 160 条用于选择检查点。若要单独报告留出集表现，使用 `data/rua/rl/test.tsv` 中的 640 条。
