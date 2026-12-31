# 上游代码和数据

Uni-Agent 和 PyRUA-Duplex 的源码随仓库提供。其余外部依赖由 [setup.sh](setup.sh) 固定版本。依赖安装到本地，保留其原始版权声明、许可文件和使用条件。

| 上游 | 用途和本仓库的改动 |
|---|---|
| [Uni-Agent](https://github.com/verl-project/uni-agent/tree/fbed8b542c190049ee8daab1dacb37eebaf83f1b) · Apache-2.0 | [随仓库提供的源码和改动说明](uni-agent/CHANGES.md)包含工具调用编码、采样分布与回滚处理。 |
| [veRL](https://github.com/verl-project/verl/tree/2bc6ac46043e31855cea194236ff7548c91817c8) · Apache-2.0 | 训练器。[penalty.patch](patches/verl/penalty.patch) 接入组内惩罚与批次填充，[vision.patch](patches/verl/vision.patch) 在 FSDP2 包装前冻结视觉模块并处理激活卸载。 |
| [PyRUA-Lean Coder](https://github.com/DAGroup-PKU/PyRUA-Lean/tree/fbabc0e341b0aad39cde12dd5c49e34a112846b3) 与 [Duplex](https://github.com/DAGroup-PKU/PyRUA-Lean/tree/e5b83b2c1d096893a8d79ffa39f1c30038a8143e) | Coder 提供训练与仿真环境。[控制台内置的 Duplex](../rua_console/harness/) 保留上游源码及部分测试，附 [Apache-2.0 许可](../rua_console/harness/LICENSE) 和 [NOTICE](../rua_console/harness/NOTICE)。Atlas 单独实现控制台会话、定位与音视频接口。 |
| [Agent Data Synthesis](https://github.com/neuqrui/agent-data-synthesis/tree/686a62c1587ae41f17e082c468cee1a034cda629) | Office / MCP 的容器与验证器。将原 General Work 的数据校验、SFT 数据集和奖励模块整理到 training/office。 |

[Apache 2.0 许可文本](LICENSES/Apache-2.0.txt) 适用于相应上游材料。权重、[办公数据](https://huggingface.co/datasets/neuqrui/general-work-qwen38-27b)、语音识别模型和模拟器资源由使用者按各自条款另行取得。场景缩略图由 LIBERO 仿真渲染。
