# veRL 补丁

从 `harness-rl/` 运行 `bash setup.sh train`。脚本检出 [veRL 2bc6ac4](https://github.com/verl-project/verl/tree/2bc6ac46043e31855cea194236ff7548c91817c8)，再按表中顺序应用补丁。

| 文件 | 改动位置 | 生效条件 |
|---|---|---|
| [penalty.patch](penalty.patch) | `trainer/ppo/v1/trainer_base.py` 和 `utils/config.py` | Office 在计算优势前按组调整奖励，并允许特定异步训练配置用不计损失的样本补齐数据并行批次。RUA 的长度与轮次惩罚上限为 0。 |
| [vision.patch](vision.patch) | `workers/config/`、`workers/engine/fsdp/transformer_impl.py` 和 `utils/activation_offload.py` | 启用 `freeze_vision_tower` 时，FSDP2 包装前冻结 Qwen3.5 的 `model.visual`，包装后检查冻结状态。激活卸载跳过没有可训练参数的模块。 |

[惩罚计算](../../training/office/length_turn_penalty.py)保留在 Office 任务代码中。补丁负责把轮数和奖励传给它。统一的视觉冻结开关在[公共训练配置](../../training/common/options.sh)中。

## 验证安装

从 `harness-rl/` 执行以下命令。`--reverse --check` 检查能否反向应用补丁，不改动文件。两条都成功表示相应改动已存在。

```bash
git -C uni-agent/verl apply --reverse --check "$PWD/patches/verl/penalty.patch"
git -C uni-agent/verl apply --reverse --check "$PWD/patches/verl/vision.patch"
```

安装脚本会跳过已应用的补丁。如果更新上游版本，需要重新检查两个补丁的上下文和两套训练参数。
