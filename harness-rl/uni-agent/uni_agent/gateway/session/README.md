# 会话与历史匹配

[codec.py](codec.py) 负责消息编码、工具调用解析和前缀比较前的规范化。[session.py](session.py) 维护连续的多轮记录，[tree_session.py](tree_session.py) 处理树状分支。[types.py](types.py) 定义会话共用类型。

## 排查回滚

1. 在 [codec.py](codec.py#L550-L566) 查看比较前保留了哪些消息字段。
2. 在 [session.py](session.py#L740-L799) 查看历史链能否精确匹配，或是否满足最后一轮回滚条件。
3. 在[截断逻辑](session.py#L601-L621)核对 token、掩码、logprob 和 `sc_chunks` 的边界。

这里的回滚只作用于网关的训练记录。机械臂中途改令和停止执行由[控制台工作进程](../../../../../rua_console/worker/)处理。
