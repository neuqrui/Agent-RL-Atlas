# 训练流程测试

在 `harness-rl/` 中执行 `python -m unittest discover -s tests -v`。使用 Python 3.12 和 NumPy，无需 GPU、模型权重和 LIBERO。

[test_recipes.py](test_recipes.py) 检查两套参数、LIBERO 采集与划分、办公任务目录、终局奖励、Score Centering 的生成位置，以及示范筛选与图像顺序。

[控制台测试](../../rua_console/test_console.py) 从仓库根目录单独运行。需要训练依赖的 [Uni-Agent 网关测试](../uni-agent/tests/uni_agent/gateway/) 见[框架说明](../uni-agent/)。
