# 全双工模块索引

先看 [run_skydive_duplex_agent](duplex_runtime.py#L590)。在同一轮里，[模型端](duplex_runtime.py#L1783)不断收到新代码，[机器人端](duplex_runtime.py#L1833)依次执行已经完整的语句。想追踪一次网页改令，可从[控制台的命令处理](../../../worker/episode.py#L229-L252)跳到 [submit_text](voice.py#L469)。

| 文件 | 负责什么 |
|---|---|
| [duplex_runtime.py](duplex_runtime.py) | 组织模型请求、执行队列、中断和下一轮历史 |
| [stream_parser.py](stream_parser.py) | 增量解析工具调用，用 Python 语法树识别完整语句 |
| [hooks.py](hooks.py) | 在同一次工具调用里逐句执行代码，接入机器人后端 |
| [voice.py](voice.py) | 接收语音或文字事件，处理暂停、改令和后续任务 |
| [reflex.py](reflex.py) | 传递控制事件，在动作步骤边界处理中断，监测打滑和停滞 |
| [config.py](config.py) | 定义执行选项及默认值。Atlas 的显式设置见 [episode.py](../../../worker/episode.py#L384-L391) |
| [streaming_prompts.py](streaming_prompts.py) | 构造流式提示词，识别运动指令 |
| [telemetry.py](telemetry.py) | 记录执行各阶段的时间和计数。网页展示逻辑见 [timing.py](../../../timing.py) |
| [kv_window.py](kv_window.py) | 管理历史图像窗口，压缩旧观测 |
| [frame_diff.py](frame_diff.py) | 比较相邻画面，利用 RGB-D 跟踪目标 |
| [perception.py](perception.py) | 管理感知缓存、SAM 3 预取和异步读写 |
| [safety.py](safety.py) | 检查动作轨迹及松爪条件 |
| [stdin_control.py](stdin_control.py) | 从终端读取交互命令 |
| [__init__.py](__init__.py) | 定义包入口 |

[返回执行流程](../../README.md) · [控制台配置](../../../worker/config.example)
