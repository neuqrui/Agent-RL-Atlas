# Office 和 RUA 如何共用训练器

[run.sh](../run.sh) 选择任务并加载[默认参数](../configs/)。多轮 SFT 直接读取整理好的示范。在线 RL 让当前模型调用工具，在环境里完成一次任务后获得分数。

| 阶段 | [Office / MCP](office/) | [RUA](rua/) |
|---|---|---|
| 数据准备 | [prepare.py](office/prepare.py) 检查任务包，按 [splits.py](office/splits.py) 划分 | [collect.py](rua/collect.py) 收集教师示范，[pro.py](rua/pro.py) 划分 RL 场景 |
| SFT 样本 | [dataset.py](office/dataset.py) 编码工具对话与监督位置 | [sft.py](rua/sft.py) 对齐图像、程序和工具返回值 |
| RL 执行器 | [runner.py](office/runner.py) 在任务容器中运行 OpenCode | [runner.py](rua/runner.py) 启动 LIBERO 进程执行 Python |
| 评分 | 读取程序验证结果，可启用 [rubric_judge.py](office/rubric_judge.py) | 默认由模拟器终局判定给出 0 或 1 |
| 更新时的额外处理 | [长度与轮次惩罚](office/length_turn_penalty.py) | [Score Centering 采样分布对齐](rua/sc_heads.py) |

## 跟踪一次在线 RL 请求

1. [common/options.sh](common/options.sh) 注册 Uni-Agent 的 `AgentFrameworkRolloutAdapter`。各任务的 [office/options.sh](office/options.sh) 或 [rua/options.sh](rua/options.sh) 指定执行器函数和轨迹选择函数。
2. [framework/](../uni-agent/uni_agent/framework/) 为任务分配会话。执行器通过 [gateway/](../uni-agent/uni_agent/gateway/) 访问当前策略，网关保存多轮生成记录。
3. 执行器返回任务结果。框架选择工作轨迹，把模型生成的位置与环境反馈分开，再把训练批次交给 veRL。底层改动见 [veRL 补丁](../patches/verl/)。

本目录的 `__init__.py` 让 Python 可以按 `training.office` 和 `training.rua` 导入两个任务包。首次阅读可选一列，按表从上到下看完一个任务。
