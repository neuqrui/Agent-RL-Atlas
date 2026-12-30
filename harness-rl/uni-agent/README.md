# Uni-Agent · Office 和 RUA 共用的训练框架

从 [run.sh](../run.sh) 启动训练时，Python 优先加载本目录的 [uni_agent/](uni_agent/)。两个任务共用请求网关和轨迹采集逻辑，各自的执行器和奖励函数保存在 [training/](../training/)。

## 从哪读起

| 想了解的内容 | 推荐入口 |
|---|---|
| 我们改过哪些上游文件 | [CHANGES.md](CHANGES.md) 对照五个文件说明改动和原因 |
| veRL 怎样把任务交给 Uni-Agent | [framework/entry.py](uni_agent/framework/entry.py) 中的 `AgentFrameworkRolloutAdapter` |
| 一次 OpenCode 请求怎样变成一段训练轨迹 | [gateway/](uni_agent/gateway/) 的协议转换、前缀比较和会话管理 |
| 轨迹怎样进入训练批次 | [framework/](uni_agent/framework/) 的轨迹选择、奖励和多模态处理 |
| 依赖与版本 | [pyproject.toml](pyproject.toml) 定义 Python 包及 veRL 工作区，[uv.lock](uv.lock) 固定依赖版本 |
| 如何运行回归测试 | [tests/](tests/) 和 [requirements-test.txt](requirements-test.txt) |

## 上游版本与安装

本目录基于 [verl-project/uni-agent 的 fbed8b5 提交](https://github.com/verl-project/uni-agent/tree/fbed8b542c190049ee8daab1dacb37eebaf83f1b)，保留 [Apache-2.0 许可](LICENSE)、Python 源码包、依赖清单及网关测试。上游文档站、示例和其他测试套件未随项目分发。

先按[训练环境说明](../README.md#先查看配置)安装。`bash setup.sh train` 在本目录创建 `verl/` 并应用[两个 veRL 补丁](../patches/verl/)。Uni-Agent 的改动已包含在当前源码中。
