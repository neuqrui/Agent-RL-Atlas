# PyRUA-Duplex 执行器

[主循环](pyrualean/skydive/duplex_runtime.py#L590) · [解析 Python](pyrualean/skydive/stream_parser.py#L149) · [打断与改令](pyrualean/skydive/reflex.py#L76) · [全部模块](pyrualean/skydive/) · [部署控制台](../README.md#libero)

控制台把模型生成的 Python 交给这里的执行器。模型还在写下一条语句时，机械臂就可以执行上一条完整语句。用户中途改变目标时，执行器可以停下旧计划，保留现场，让模型重新规划。

## 从一次动作读起

以「把牛奶放进篮子」为例，模型先生成 `milk = robo.locate("the milk carton")`，再根据定位结果调用 `robo.move_to(...)`。这两条语句按顺序执行。可以重叠的是模型生成后续代码的时间和机器人执行已有代码的时间。

| 顺序 | 代码入口 | 发生了什么 |
|---|---|---|
| 1 | [控制台设置](../worker/episode.py#L384-L422) → [play_episode](pyrualean/play.py#L276-L282) | Atlas 传入模型、仿真环境和指令通道，`duplex=True` 选中全双工主循环。 |
| 2 | [读取模型输出](pyrualean/skydive/duplex_runtime.py#L1783) → [工具调用解析](pyrualean/skydive/stream_parser.py#L789) | 逐块接收 OpenAI 工具调用，提取 Python 代码。 |
| 3 | [增量解析](pyrualean/skydive/stream_parser.py#L149) → [执行队列](pyrualean/skydive/duplex_runtime.py#L1833) | 识别可以执行的完整语句。模型继续解码，机器人按顺序取出语句。 |
| 4 | [执行会话](pyrualean/skydive/hooks.py#L44) → [执行语句](pyrualean/skydive/duplex_runtime.py#L1457) | 同一次调用里的语句共享变量，后续动作可以读取 `milk`。 |
| 5 | [控制台轨迹](../worker/rollout.py) → [历史记录](../trace_store.py) | 保存每轮模型输入、工具结果和图像，在网页右侧回看。 |

## 如果改成「放在篮子前面」

1. [本机语音识别](../voice.py)将麦克风音频转成文字。网页发送改令后，[仿真进程](../worker/episode.py#L229-L252)将新目标交给 [VoiceDuplexStream](pyrualean/skydive/voice.py#L469)。直接输入文字也可以改令。
2. [SteeringChannel](pyrualean/skydive/reflex.py#L76) 将事件传给执行器。执行器在可中断的步骤边界停下，跳过旧计划里还没执行的动作。已抓起的牛奶不会随着改令回到初始位置。
3. [历史更新](pyrualean/skydive/duplex_runtime.py#L2423)区分模型写了什么和机器人做了什么。如果模型已完整生成回复，执行器可以保留原文，在[工具结果](pyrualean/skydive/duplex_runtime.py#L2617)里标明跳过的部分，供下一轮规划使用。

## 控制台启用了哪些功能

[当前配置](../worker/episode.py#L384-L391)开启流式执行和中英文改令，关闭推测预取、跨轮预生成、助手回复预填和视觉人手检测。切换定位方法看 [locator.py](../worker/locator.py)。训练采样使用独立的 [RUA 训练入口](../../harness-rl/training/rua/runner.py)。

## 运行和检查

装好 [LIBERO](../README.md#libero) 后，在仓库根目录执行 `bash rua_console/worker/start.sh --check-harness`。默认应看到 `rua_console/harness/pyrualean/` 下的路径。需要试用其他上游提交时，可在 [worker 配置](../worker/config.example)中设置 `DUPLEX_ROOT`。

也可以在独立的 Python 环境里运行下面的测试，无需 GPU、权重或模拟器。

```bash
cd rua_console/harness
python -m pip install pytest numpy pillow httpx
python -m pytest -q tests
```

[模拟后端](tests/conftest.py)提供机械臂和桌面物体。[执行测试](tests/test_skydive_duplex.py)覆盖流式解析、动作执行和打断，[语音测试](tests/test_skydive_s3_voice.py)覆盖语音事件与改令。

## 源码来源

[pyrualean/](pyrualean/) 保留 [DAGroup-PKU/PyRUA-Lean 的 Duplex 提交 e5b83b2](https://github.com/DAGroup-PKU/PyRUA-Lean/tree/e5b83b2c1d096893a8d79ffa39f1c30038a8143e/src/pyrualean) 的完整 Python 包结构，便于沿相对导入追踪工具和环境。60 个 Python 源文件和选取的 3 个测试文件均沿用上游原文。许可见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。Atlas 的部署、场景、定位和网页接入代码位于 [worker/](../worker/) 与[控制台目录](../)。
