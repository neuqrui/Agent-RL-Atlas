# 两组实验的默认参数

[run.sh](../run.sh) 根据任务名加载 [office.sh](office.sh) 或 [rua.sh](rua.sh)。这两个脚本依赖入口设置的目录变量，由入口自动加载。

| 参数 | Office | RUA | 用途 |
|---|---:|---:|---|
| `batch` | 8 | 16 | SFT 全局 batch size |
| `length` | 98,304 | 36,864 | SFT 最大序列长度 |
| `sft_workers` | 2 | 4 | SFT 默认 GPU 数 |
| `init` | 168 | 61 | 未指定 `MODEL_PATH` 时，RL 使用的 SFT 步数 |
| `workers` | 4 | 2 | RL 默认 GPU 数 |
| `prompts` | 8 | 32 | 每个训练批次的任务或初始场景数 |
| `mini` | 8 | 16 | 每个优化 mini-batch 的任务或场景数 |
| `temp` | 1.0 | 0.7 | 在线采样温度 |

两组实验默认每题采样 8 次。RUA 每批计划采集 32 × 8 = 256 条轨迹。实际并发数由 `ROLLOUT_CONCURRENCY` 单独控制。

## 查看最终参数

在 `harness-rl/` 中运行以下命令。第一条打印默认方案，第二条只为本次命令修改采样规模。

```bash
bash run.sh rua plan
TRAIN_PROMPTS=16 MINI_BATCH=8 ROLLOUTS=4 bash run.sh rua plan
```

修改模型和采样默认值时看本目录。修改 veRL 参数时看 [公共参数](../training/common/)、[Office 选项](../training/office/options.sh) 和 [RUA 选项](../training/rua/options.sh)。`plan` 只打印启动参数，`config` 需要安装训练环境才能让 Hydra 解析完整配置。
