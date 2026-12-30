# Uni-Agent 改动说明

[上游基线 fbed8b5](https://github.com/verl-project/uni-agent/tree/fbed8b542c190049ee8daab1dacb37eebaf83f1b) 已经支持多轮会话、历史前缀匹配和最后一轮回滚。Atlas 修改了四个实现文件和一个回归测试。下文只列相对该版本的改动。

## OpenCode

OpenCode 有时会在下一轮补上空的 `reasoning_content`。例如下面两条历史消息包含相同的回复，原始字段却不同。

```json
[
  {"role": "assistant", "content": "done"},
  {"role": "assistant", "content": "done", "reasoning_content": ""}
]
```

如果直接比较，网关可能把第二条识别为对第一条的改写。触发回滚后，原回复的可训练 token 和采样 logprob 会被移除。我们在两处统一空值的表示，并增加一项回归测试。

| 文件 | 具体改动 |
|---|---|
| [openai_chat.py](uni_agent/gateway/adapters/openai_chat.py#L194-L200) | 入口校验字段类型，省略空字符串和 `null`，保留非空推理文本。 |
| [codec.py](uni_agent/gateway/session/codec.py#L550-L566) | 构造前缀比较用的消息副本时再次移除空推理字段。忽略工具调用 ID 的逻辑已由上游提供。 |
| [test_openai_adapter.py](tests/uni_agent/gateway/adapters/test_openai_adapter.py#L286-L325) | 验证空值与缺省等价、非空文本保留、非法类型报错。 |

真正改写回复时，网关仍会执行上游的[链选择](uni_agent/gateway/session/session.py#L740-L799)和回滚。排查时可同时查看 `rollback_count` 与 `rollback_dropped_trainable_tokens_total`，分别统计回滚次数和丢弃的可训练 token 数量。

## Score Centering

RUA 训练需要把每个生成位置对应的 Top-32 token ID 和 logprob 送到训练器。如果上一轮回复被撤回，它对应的概率记录也要一起移除。

| 文件 | 具体改动 |
|---|---|
| [session.py](uni_agent/gateway/session/session.py#L403-L410) | 每轮生成后保存带起始偏移的采样记录，并在复制和导出会话时传递记录。[回滚时](uni_agent/gateway/session/session.py#L601-L621)只保留完全位于截断点之前的记录。 |
| [framework.py](uni_agent/framework/framework.py#L1372-L1379) | [采样前](uni_agent/framework/framework.py#L509-L516)检查采样参数，构造训练批次时将各轮记录还原为 `rollout_topk_ids` 和 `rollout_topk_log_probs`。 |

实际的张量对齐和有效位置检查在 [training/rua/sc_heads.py](../training/rua/sc_heads.py)。[RUA 选项](../training/rua/options.sh)启用 Score Centering。Office 默认不请求这些分布。

## 与旧版补丁的对应关系

旧版 [gateway.patch](https://github.com/neuqrui/Agent-RL-Atlas/blob/c3360f1/harness-rl/training/patches/gateway.patch) 和 [sampler.patch](https://github.com/neuqrui/Agent-RL-Atlas/blob/c3360f1/harness-rl/training/patches/sampler.patch) 分别对应上面两组改动。当前源码已经包含两者。安装时只需执行[训练环境安装步骤](../README.md#先查看配置)。
