# 共用 GRPO 配置

[options.sh](options.sh) 把 Office 和 RUA 共用的参数追加到 Bash 数组 `args`。调用顺序是 [run.sh](../../run.sh) 选择[任务默认值](../../configs/)，计算批次和上下文长度，加载本文件，再加载任务目录下的 `options.sh`。

| 要调整的行为 | 在 options.sh 中搜索 |
|---|---|
| 训练、验证数据与最大输入输出长度 | `data.train_files`、`data.max_prompt_length`、`data.max_response_length` |
| GRPO、优化器和视觉模块冻结 | `algorithm.adv_estimator`、`actor.optim.lr`、`freeze_vision_tower` |
| vLLM 采样与多轮请求 | `rollout.n`、`rollout.multi_turn.enable` |
| Uni-Agent 接口和任务奖励 | `agent_loop_manager_class`、`score_from_runner_result` |

只调整一类任务时，优先改 [Office](../office/options.sh) 或 [RUA](../rua/options.sh) 的专用选项。两个任务都启用视觉冻结开关，具体实现见 [vision.patch](../../patches/verl/vision.patch)。
