# Uni-Agent 网关回归测试

[uni_agent/gateway/](uni_agent/gateway/) 包含消息转换、工具调用、多模态输入和会话历史测试。[support.py](uni_agent/support.py) 提供模拟后端和分词器，[conftest.py](uni_agent/conftest.py) 初始化测试日志。

完成[训练环境安装](../../README.md#先查看配置)后，从 `harness-rl/uni-agent/` 运行下面的命令，检查 OpenCode 回传空推理字段时的行为。

```bash
uv run --frozen --no-sync --with pytest python -m pytest tests/uni_agent/gateway/adapters/test_openai_adapter.py -k empty_reasoning_content
```

[改动说明](../CHANGES.md#opencode)给出了触发条件。只检查 Office 和 RUA 训练参数时，运行[项目轻量测试](../../tests/)即可。
