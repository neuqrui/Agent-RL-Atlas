# 协议适配器

| 文件 | 用途 |
|---|---|
| [openai_chat.py](openai_chat.py) | 解析 Chat Completions 消息和工具调用，构造流式响应。OpenCode 空推理字段在[这里](openai_chat.py#L194-L200)处理。 |
| [openai_response.py](openai_response.py) | OpenAI Responses 协议适配 |
| [anthropic.py](anthropic.py) | Anthropic 请求和响应适配 |
| [agent_context.py](agent_context.py) | 从请求头提取 Agent 上下文 |
| [types.py](types.py) | 适配器共用的类型与错误定义 |

输入格式的回归用例位于 [tests/uni_agent/gateway/adapters/](../../../tests/uni_agent/gateway/adapters/)。消息进入网关后，由[会话模块](../session/)比较历史并维护训练记录。
