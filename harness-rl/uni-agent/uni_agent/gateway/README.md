# Gateway · 一次模型请求的处理路径

| 位置 | 主要职责 |
|---|---|
| [config.py](config.py)、[manager.py](manager.py) | 网关配置、实例管理与会话分配 |
| [gateway.py](gateway.py) | 接受请求，按协议调用适配器并交给对应会话 |
| [adapters/](adapters/) | 将 OpenAI 或 Anthropic 请求转换成内部消息 |
| [session/](session/) | 编码增量消息，选择历史链，记录 token、掩码和 logprob |
| [utils.py](utils.py) | 网关辅助函数 |

跟踪 OpenCode 多轮请求时，依次查看 [openai_chat.py](adapters/openai_chat.py#L168-L200)、[codec.py](session/codec.py#L550-L566) 和 [session.py](session/session.py#L740-L799)。遇到回滚先检查回传历史，再看[两个修改点和对应测试](../../CHANGES.md#opencode)。
