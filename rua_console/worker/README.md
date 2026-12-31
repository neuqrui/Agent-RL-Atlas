# LIBERO 仿真进程

[server.py](../server.py) 在选定场景后启动 [start.sh](start.sh)。脚本读取 `config.local`，加载模拟器环境，调用 [episode.py](episode.py)。同一场景可接收多条指令，任务结束后保留当前物体位置。切换或重置场景会重新加载环境。

[episode.py](episode.py#L384-L422) 设置执行参数并调用 [Duplex Harness](../harness/)。在仿真机装好 LIBERO 后，从仓库根目录执行 `bash rua_console/worker/start.sh --check-harness`，可检查运行时、解析器和打断模块的实际路径。

| 文件 | 需要查看它的情况 |
|---|---|
| [config.example](config.example) | 指定策略服务、独立定位模型、SAM 3 地址或已有环境路径 |
| [start.sh](start.sh) | 检查 Python 解释器、Duplex 源码路径和历史读取入口 |
| [episode.py](episode.py) | 跟踪命令处理、相机采集、动作执行、暂停和中途改令 |
| [locator.py](locator.py) | 查看视觉模型如何返回物体框并调用深度处理 |
| [depth_filter.py](depth_filter.py) | 查看框内点的过滤、相邻点的三维距离和连通区域选择 |
| [settle.py](settle.py) | 松爪后物体仍在移动时，补充少量物理仿真步 |
| [rollout.py](rollout.py) | 记录流式模型输入、输出、工具调用和图像 |
| [archive.py](archive.py) | 为浏览器历史面板读取已保存的轨迹 |

从仓库根目录复制配置，按[定位方式说明](../README.md#策略与定位)修改。`config.local` 和 `runs/` 保留在本机。训练使用独立的 [RUA 执行器](../../harness-rl/training/rua/runner.py)，此处的交互设置仅影响控制台。

```bash
cp -n rua_console/worker/config.example rua_console/worker/config.local
```
