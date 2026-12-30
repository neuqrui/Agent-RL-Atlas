# Uni-Agent 源码导航

一次交互从[训练框架](framework/)分配的会话开始。任务执行器向[网关](gateway/)发出模型请求，网关保存生成记录。任务结束后，框架整理轨迹和奖励，再交给 veRL 更新参数。

| 目录 | 用途 |
|---|---|
| [framework/](framework/) | 对接 veRL、运行任务、选择轨迹、构造批次 |
| [gateway/](gateway/) | 请求协议、模型生成、会话前缀与多轮 token 记录 |
| [tasks/](tasks/) | 上游的任务接口、结果类型及内置任务 |
| [agents/](agents/) | 上游 Agent 接口、注册表及实现 |
| [sandbox/](sandbox/) 和 [tools/](tools/) | 上游提供的执行环境和工具接口 |
| [agent_aware_router/](agent_aware_router/) | 推理路由、负载分配和运行状态收集 |
| [logging/](logging/) 和 [rl_insight/](rl_insight/) | 日志与训练观测辅助模块 |
| [vllm_plugins/](vllm_plugins/) | vLLM 扩展 |
| [utils.py](utils.py)、[version/](version/) 和 [__init__.py](__init__.py) | 共用函数和包版本 |

找本项目的业务代码时，直接看 [Office 执行器](../../training/office/runner.py) 或 [RUA 执行器](../../training/rua/runner.py)。框架内的定制见 [CHANGES.md](../CHANGES.md)。
