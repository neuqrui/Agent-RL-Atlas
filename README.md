<p align="center">
<a href="https://neuqrui.github.io/Agent-RL-Atlas/">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/atlas-mobile.jpg">
    <img src="assets/atlas-wide.jpg" width="100%" alt="Agent RL Atlas · 智能体后训练笔记，从数据合成、监督微调到 Harness RL">
  </picture>
</a>
</p>

<p align="center">
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/"><strong>在线阅读 ↗</strong></a> &nbsp;·&nbsp; <a href="#笔记导航">目录</a> &nbsp;·&nbsp; <a href="harness-rl/">训练代码</a> &nbsp;·&nbsp; <a href="#全双工演示">演示</a>
</p>

**Agent RL Atlas** 是一份智能体后训练笔记。我们对照 5 份技术报告，梳理评测方法、训练系统与算法，并公开基于 **Qwen3.5-4B** 的办公与机械臂实验，附训练代码和逐题结果。

## 两组后训练实验

我们先用示范轨迹做多轮监督微调（SFT），再根据模型在环境中的执行结果做在线强化学习（RL）。下图分别比较办公问答的正确率和机械臂在给定预算内的任务成功率。

<picture>
  <source media="(max-width: 600px)" srcset="assets/atlas-scores-mobile.svg">
  <img src="assets/atlas-scores.svg" width="100%" alt="OfficeQA-Pro 标准流程正确率从 30.08% 提升到 35.34%，增加 5.26 个百分点。LIBERO-PRO 预算内成功率从 51.88% 提升到 63.63%，增加 11.75 个百分点。">
</picture>

### Work · 办公与业务操作

我们在 398 个任务环境中运行 OpenCode，让模型编辑文档、执行脚本和调用 MCP 工具，再根据交付文件和业务记录打分。在 OfficeQA-Pro 的 133 道题上，**评测流程会影响检查点的选择**。标准流程下第 98 步的正确率最高（35.34%），换用 OpenCode 后第 31 步最高（17.29%）。

[任务合成](https://neuqrui.github.io/Agent-RL-Atlas/#practice-synthesis) · [多轮 SFT](https://neuqrui.github.io/Agent-RL-Atlas/#practice-sft) · [在线 GRPO](https://neuqrui.github.io/Agent-RL-Atlas/#practice-rl) · [评测分析](https://neuqrui.github.io/Agent-RL-Atlas/#practice-eval) · [逐题得分](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/results/scores.csv) · [训练曲线](https://neuqrui.github.io/Agent-RL-Atlas/#rl-curves) · [训练代码](harness-rl/training/office/)

### RUA · 机械臂控制

模型根据相机画面和机械臂状态编写 Python 程序，调用视觉定位和运动控制工具。我们用 990 条 LIBERO 示范训练初始策略，再用模拟器的任务判定做在线 RL。上图汇总了 LIBERO-PRO 的 800 个初始场景，其中 160 个用于选模。单看**其余 640 个留出场景**，成功率从 52.19% 提升到 64.22%。

[视觉定位](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-interface) · [示范与 SFT](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-sft) · [在线 RL](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-rl) · [评测分析](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-eval) · [逐题得分](assets/rua/pro-800.csv) · [配对回放](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-demo) · [训练代码](harness-rl/training/rua/)

## 笔记导航

| 章节 | 阅读路径 |
| :--- | :--- |
| **技术报告** | 从[五份报告对照](https://neuqrui.github.io/Agent-RL-Atlas/#compare)入手，比较 [MiniMax-M4](https://neuqrui.github.io/Agent-RL-Atlas/#minimax-m4) 和 [MiMo-V2.6](https://neuqrui.github.io/Agent-RL-Atlas/#mimo) 如何训练多领域模型。 |
| **评测基准** | 对照[五类任务的验收方式](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks)，用一道 [OfficeQA-Pro 真题](https://neuqrui.github.io/Agent-RL-Atlas/#officeqa)区分检索、计算和提交。 |
| **训练系统** | 从 [Harness](https://neuqrui.github.io/Agent-RL-Atlas/#harness) 执行一次工具调用，到 [Uni-Agent](https://neuqrui.github.io/Agent-RL-Atlas/#uni) 采集完整轨迹，再到[异步训练](https://neuqrui.github.io/Agent-RL-Atlas/#async)。 |
| **算法原理** | 查阅[算法地图](https://neuqrui.github.io/Agent-RL-Atlas/#algorithm)，跟着 [GRPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-grpo) 计算组内优势，比较 [DAPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-dapo) 如何处理整组同分。 |
| **实验复现** | 复现 [Work](https://neuqrui.github.io/Agent-RL-Atlas/#practice-overview) 时可先估算[算力与耗时](https://neuqrui.github.io/Agent-RL-Atlas/#overview-resources)。RUA 提供[中文笔记](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-overview)和[英文版](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=en#rua-overview)。 |

<details>
<summary><strong>展开技术报告与评测基准索引</strong></summary>

- [K2-Horizon](https://neuqrui.github.io/Agent-RL-Atlas/#k2) 将分领域 RL 训练的专家合并，再进行一轮监督微调。
- [MiMo-V2.6](https://neuqrui.github.io/Agent-RL-Atlas/#mimo) 混合多领域任务，允许学生从示范中途接手。
- [Kimi K3](https://neuqrui.github.io/Agent-RL-Atlas/#k3) 按任务领域和推理预算训练专家。
- [IQuest-Q1](https://neuqrui.github.io/Agent-RL-Atlas/#iquest) 在多种执行环境中训练，通过蒸馏和残差合并整合能力。
- [MiniMax-M4](https://neuqrui.github.io/Agent-RL-Atlas/#minimax-m4) 从共享的 SFT 模型出发，分领域训练 28 个专家，再分阶段蒸馏。

**评测基准**　[编程](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-coding) · [工具调用与自动化](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-tools) · [搜索与研究](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-search) · [电脑操作](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-computer) · [专业工作](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-work)

</details>

<details>
<summary><strong>展开训练系统与算法索引</strong></summary>

- **训练系统**　[Harbor 任务环境](https://neuqrui.github.io/Agent-RL-Atlas/#harbor) · [Agent Harness](https://neuqrui.github.io/Agent-RL-Atlas/#harness) · [Harness RL](https://neuqrui.github.io/Agent-RL-Atlas/#uni) · [异步训练](https://neuqrui.github.io/Agent-RL-Atlas/#async) · [Partial Rollout](https://neuqrui.github.io/Agent-RL-Atlas/#partial) · [损失聚合](https://neuqrui.github.io/Agent-RL-Atlas/#loss-aggregation)
- **策略优化**　[PPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-ppo) · [GRPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-grpo) · [DAPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-dapo) · [GSPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-gspo) · [CISPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-cispo) · [IcePop](https://neuqrui.github.io/Agent-RL-Atlas/#algo-icepop) · [双侧重要性采样](https://neuqrui.github.io/Agent-RL-Atlas/#algo-direct-is) · [SAPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-sapo) · [Score Centering 采样对齐](harness-rl/uni-agent/CHANGES.md#score-centering)
- **奖励与优势**　[Agentic GRM](https://neuqrui.github.io/Agent-RL-Atlas/#algo-grm) · [GRS](https://neuqrui.github.io/Agent-RL-Atlas/#algo-grs) · [GAR](https://neuqrui.github.io/Agent-RL-Atlas/#algo-gar) · [分段行为惩罚](https://neuqrui.github.io/Agent-RL-Atlas/#algo-segment) · [组相对长度惩罚](https://neuqrui.github.io/Agent-RL-Atlas/#algo-length) · [推理预算](https://neuqrui.github.io/Agent-RL-Atlas/#algo-effort) · [长度与轮次惩罚](https://neuqrui.github.io/Agent-RL-Atlas/#algo-turns)
- **监督微调与蒸馏**　[SFT](https://neuqrui.github.io/Agent-RL-Atlas/#algo-sft) · [FTPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-ftpo) · [OPD](https://neuqrui.github.io/Agent-RL-Atlas/#algo-opd) · [MOPD](https://neuqrui.github.io/Agent-RL-Atlas/#algo-mopd) · [MOPD²](https://neuqrui.github.io/Agent-RL-Atlas/#algo-mopd2) · [分阶段延长轨迹](https://neuqrui.github.io/Agent-RL-Atlas/#algo-horizon)
- **模型合并**　[残差合并](https://neuqrui.github.io/Agent-RL-Atlas/#algo-residual) · [ISO-RAM](https://neuqrui.github.io/Agent-RL-Atlas/#algo-iso-ram)

</details>

## 全双工演示

我们固定 4B 模型的权重（RL 第 35 步），改造代码执行器。全双工模式下，机械臂可以在模型生成后续代码时执行已经完整的语句，也能在运动途中接收新指令。

牛奶已经夹起，用户把目标从「放进篮子」改为「放在篮子前方 15 厘米」。**左侧**先把牛奶放入篮子，再取出。**右侧**保持抓握，直接改变落点。

<a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-redirect">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/rua/rl35-redirect.jpg">
    <img src="assets/rua/redirect-preview.webp" width="100%" alt="LIBERO 仿真对照，左侧按顺序完成两条指令，右侧在抓取途中改为放到篮子前方。点击观看带声音的回放。">
  </picture>
</a>
</p>

<p align="center">
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-redirect"><strong>有声回放 ↗</strong></a> ·
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-streaming">流式执行</a> ·
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-dojo">RoboDojo</a>
</p>

## 代码与本地运行

[Harness RL](harness-rl/) 通过 Uni-Agent 网关采集多轮轨迹，使用 veRL 更新模型。两组实验共用训练入口，分别实现环境交互与奖励计算。可以先在仓库根目录执行以下命令检查配置，无需 GPU。

```bash
cd harness-rl
bash run.sh office plan
bash run.sh rua plan
```

| 入口 | 代码与数据 |
| :--- | :--- |
| [训练脚本](harness-rl/run.sh) | [默认配置](harness-rl/configs/) · [公共训练逻辑](harness-rl/training/common/) · [单元测试](harness-rl/tests/) |
| [Work](harness-rl/training/office/) | [数据合成](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work) · [公开任务包](https://huggingface.co/datasets/neuqrui/general-work-qwen38-27b) · [交付物评分](harness-rl/training/office/rubric_judge.py) · [评测脚本](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work/eval) |
| [RUA](harness-rl/training/rua/) | [训练配置](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-rl-config) · [训练曲线与逐题记录](assets/rua/) · [运行器](harness-rl/training/rua/runner.py) · [视觉定位与控制](rua_console/worker/) |
| [Uni-Agent](harness-rl/uni-agent/) | [请求网关](harness-rl/uni-agent/uni_agent/gateway/) · [多轮采样](harness-rl/uni-agent/uni_agent/framework/) · [回滚处理](harness-rl/uni-agent/CHANGES.md) · [veRL 补丁](harness-rl/patches/verl/) |
| [LIBERO 控制台](rua_console/) | [本地部署](rua_console/README.md) · [Duplex Harness](rua_console/harness/) · [执行主循环](rua_console/harness/pyrualean/skydive/duplex_runtime.py#L590) · [指令打断](rua_console/harness/pyrualean/skydive/reflex.py#L76) |

<details>
<summary><strong>查看控制台界面</strong></summary>

左侧显示主相机和腕部画面，右侧保留逐轮代码、工具返回和视觉观测。控制台支持连续任务、语音改令与计时分析，可独立于训练框架运行。

[![LIBERO 仿真画面与模型轨迹](rua_console/preview.jpg)](rua_console/)

</details>

<details>
<summary><strong>本地阅读与贡献</strong></summary>

在仓库根目录启动静态服务，访问 [localhost:8080](http://localhost:8080)。

```bash
python3 -m http.server 8080
```

按 <kbd>/</kbd> 搜索全文，通过标题旁的 <kbd>¶</kbd> 获取小节链接。RUA 章节支持中英文切换。笔记正文、样式与交互分别位于 [index.html](index.html)、[styles.css](styles.css) 和 [script.js](script.js)。

欢迎通过 [Issues](https://github.com/neuqrui/Agent-RL-Atlas/issues) 补充资料、指出公式问题或分享复现实验。反馈评测差异时，请附上模型版本、任务集、执行环境和评分方式。

</details>
