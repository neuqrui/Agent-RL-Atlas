# 从 veRL 到任务执行器

1. [entry.py](entry.py) 提供 `AgentFrameworkRolloutAdapter`，建立框架与网关。训练入口在[共用参数](../../../training/common/options.sh)中指定这个类。
2. [base.py](base.py) 定义执行器协议。[framework.py](framework.py) 组织采样、会话与训练批次，具体任务由 [Office](../../../training/office/runner.py) 或 [RUA](../../../training/rua/runner.py) 执行。
3. [trajectory_selection.py](trajectory_selection.py) 按配置选择会话中的轨迹。OpenCode 的会话标题请求可以在这一步排除。
4. [task_runner.py](task_runner.py) 提供从执行结果读取分数的接口。[multi_modal_postprocess.py](multi_modal_postprocess.py) 处理多模态输入和位置编号。

排查 RUA 的采样分布时，查看 [framework.py 中的张量构造](framework.py#L1372-L1379)和 [Score Centering 改动说明](../../CHANGES.md#score-centering)。
