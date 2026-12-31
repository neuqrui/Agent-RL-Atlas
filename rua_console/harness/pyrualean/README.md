# PyRUA 执行路径

从 [play.py](play.py#L276-L282) 进入 [skydive/](skydive/)。[harness.py](harness.py) 负责构造 Coder 的提示词，双工调度在 [duplex_runtime.py](skydive/duplex_runtime.py#L590)。

| 想了解的部分 | 相关文件 |
|---|---|
| 模型请求、工具定义和回复格式 | [openai_runtime.py](openai_runtime.py)、[prompt.py](prompt.py)、[qwen_layout.py](qwen_layout.py) |
| 模型生成的 Python 如何运行 | [skydive/hooks.py](skydive/hooks.py#L44)、[sandbox.py](sandbox.py)、[arms.py](arms.py) |
| LIBERO 机器人接口和仿真场景 | [libero_xpl.py](libero_xpl.py)、[hosts/libero_dojo.py](hosts/libero_dojo.py)、[hosts/libero_dojo_tools.py](hosts/libero_dojo_tools.py)、[hosts/libero_scene.py](hosts/libero_scene.py) |
| Atlas 如何接入定位和记录轨迹 | [locator.py](../../worker/locator.py)、[depth_filter.py](../../worker/depth_filter.py)、[rollout.py](../../worker/rollout.py) |

包内一并保留了上游的其他机器人后端。当前[网页控制台](../../README.md)使用 LIBERO。安装方式、测试和上游版本见[执行器导览](../README.md)。
