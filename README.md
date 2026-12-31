<p align="center">
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/"><img src="assets/atlas-cover.svg" width="100%" alt="Agent RL Atlas · 从数据合成、监督微调到 Harness RL 的中文实践指南"></a>
</p>

<p align="center">
  <strong><a href="https://neuqrui.github.io/Agent-RL-Atlas/">在线阅读 ↗</a></strong>　·　
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/#compare">技术报告</a>　·　
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks">Agent 评测</a>　·　
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algorithm">算法地图</a>　·　
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/#practice-overview">四卡实战</a>　·　
  <a href="harness-rl/">训练代码</a> · <a href="rua_console/">机械臂控制台</a>
</p>

**Agent RL Atlas** 是一份中文指南，适合刚接触后训练或想转向 Agent RL 的开发者。我们拆解了 MiniMax-M4、MiMo-V2.6 等 **5 份技术报告**，梳理了 **5 类 Agent 评测** 和 **23 个后训练专题**，再用办公任务和机械臂操作两组实验，走完从数据合成、监督微调（SFT）到强化学习（RL）和评测的全过程。

办公实验让 Qwen3.5-4B 学习处理文件、调用工具，并根据交付结果改进策略。**Harness RL 在单机 4 张 H200 上运行**，示范采集和评判使用单独部署的本地 27B 模型，**无需外部模型 API**。

[![Qwen3.5-4B 在 OfficeQA Pro 上从 SFT v3 的 30.08% 提升至 GRPO 第 98 步的 35.34%。右图为 98 步训练原始奖励及 10 步移动平均。](assets/atlas-results.svg)](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work)

在 [OfficeQA Pro 标准评测](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/results/scores.csv)中，Qwen3.5-4B 的正确率从 RL 前的 **30.08%**（SFT v3，40/133）提高到 **35.34%**（GRPO 第 98 步，47/133），多答对 7 题，提升 **5.26 个百分点**。右图展示[训练任务的原始奖励](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/results/rl.csv)，深色线取最近 10 步的均值。

## 01 · 前沿技术报告

同样要让一个模型学会多种工作，哪些能力适合一起训练，哪些值得单独训练？先读 [五条后训练路线对照](https://neuqrui.github.io/Agent-RL-Atlas/#compare)，再选一份报告追踪任务、奖励和训练方法。

| 报告解读 | 训练路线 | 值得追问的细节 |
| :--- | :--- | :--- |
| [**MiniMax-M4**](https://neuqrui.github.io/Agent-RL-Atlas/#minimax-m4) | 共享 SFT 起点，分域 RL，再做 MOPD | 28 个专家怎样教同一个学生？为什么先蒸馏短轨迹？ |
| [**MiMo-V2.6**](https://neuqrui.github.io/Agent-RL-Atlas/#mimo) | 多领域混合 RL，组内评分，MOPD² | 怎样利用已有示范，让学生从长任务的中途开始练习？ |
| [Kimi K3](https://neuqrui.github.io/Agent-RL-Atlas/#k3) | 按领域和推理预算训练 9 个专家 | 如何让同一个模型学会用不同的预算完成任务？ |
| [K2-Horizon](https://neuqrui.github.io/Agent-RL-Atlas/#k2) | 分域 RL，ISO-RAM 合并，最后做 SFT | 为什么把一轮监督微调放在 RL 之后？ |
| [IQuest-Q1](https://neuqrui.github.io/Agent-RL-Atlas/#iquest) | 两阶段 SFT，多种 Harness，蒸馏与残差合并 | 工具接口和执行环境变了，怎样保留已学会的能力？ |

## 02 · Agent 评测与题例

从 [OfficeQA Pro 的一道真题](https://neuqrui.github.io/Agent-RL-Atlas/#officeqa) 开始。Agent 要从历年财政公报中找到目标表格，核对列名和单位，提取数据，再做线性回归。如果直接给它命中的页面，就省去了检索这一步。读榜单时，先看 **Agent 能看到什么、能用哪些工具、最后验收什么**。

| 任务类型 | 代表性 Benchmark | 怎样才算完成 |
| :--- | :--- | :--- |
| [编程](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-coding) | SWE-bench、Terminal-Bench | 补丁通过测试，命令执行结果符合要求 |
| [工具调用与自动化](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-tools) | AutomationBench、MCPMark | 目标记录正确更新，其他记录保持不变 |
| [搜索与研究](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-search) | OfficeQA Pro、BrowseComp | 找到所需事实，计算结果符合评分规则 |
| [电脑操作](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-computer) | OSWorld、WebArena | 桌面应用或网页进入指定状态 |
| [专业工作](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-work) | SkillsBench、GDPval | 交付文件可用，内容和功能满足任务要求 |

## 03 · 后训练算法地图

[![23 个后训练专题，按策略优化、奖励与优势、SFT 与蒸馏、模型合并四条线路分组。点击进入算法导读。](assets/atlas-algorithms.svg)](https://neuqrui.github.io/Agent-RL-Atlas/#algorithm)

**同一道题做 8 次，8 次全对，模型还能学到什么？** 先看紫色和绿色两条线，再读蒸馏和模型合并。

- **策略优化**　[GRPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-grpo) 用同题多次尝试的分数估计相对优势。全组同分时，奖励无法区分这些尝试。看 [DAPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-dapo) 如何筛选题组，再比较 [GSPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-gspo) 和 [CISPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-cispo) 分别怎样限制更新幅度。
- **奖励与优势**　同样完成任务，一种解法调用工具 5 次，另一种调用 20 次。[推理与轮次联合惩罚](https://neuqrui.github.io/Agent-RL-Atlas/#algo-turns)把这种差异纳入奖励。当同组补丁只有部分通过测试时，[GAR](https://neuqrui.github.io/Agent-RL-Atlas/#algo-gar) 还会按补丁质量重新分配成功解的正优势。
- **SFT 与蒸馏**　[SFT](https://neuqrui.github.io/Agent-RL-Atlas/#algo-sft) 让学生模仿示范中的下一步。[MOPD](https://neuqrui.github.io/Agent-RL-Atlas/#algo-mopd) 让不同领域的教师点评学生自己生成的动作。[MOPD²](https://neuqrui.github.io/Agent-RL-Atlas/#algo-mopd2) 还允许学生从示范中途接手。
- **模型合并**　多个专家从同一份权重出发，训练后各自改动了哪些参数？[残差合并](https://neuqrui.github.io/Agent-RL-Atlas/#algo-residual)与 [ISO-RAM](https://neuqrui.github.io/Agent-RL-Atlas/#algo-iso-ram) 介绍了两种组合这些变化的方法。

## 04 · Harness RL 实战

[General Work 实验](https://neuqrui.github.io/Agent-RL-Atlas/#practice-overview)围绕两类工作展开。Office 任务要交付可编辑的文件，MCP 任务要通过工具修改业务记录。[Harness](https://neuqrui.github.io/Agent-RL-Atlas/#harness) 负责把模型接到工具和环境上，让模型看到每次操作的实际结果，再决定下一步。

1. **[合成任务](https://neuqrui.github.io/Agent-RL-Atlas/#practice-synthesis)**　把题面、可重置的工作区和验收规则打包成 [Harbor 任务](https://neuqrui.github.io/Agent-RL-Atlas/#harbor)。让本地 Qwen3.8-27B 在 OpenCode 中执行，收集 1,278 条记录。
2. **[多轮 SFT](https://neuqrui.github.io/Agent-RL-Atlas/#practice-sft)**　筛出 207 条 Office 和 265 条 MCP 示范。保留工具返回作为上下文，只对模型应生成的内容计算损失，用 472 条轨迹训练 Qwen3.5-4B。
3. **[在线 GRPO](https://neuqrui.github.io/Agent-RL-Atlas/#practice-rl)**　在 398 个任务环境中，每题从相同初态独立尝试 8 次。根据文件和业务状态[计算奖励](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/examples/office_grpo/rubric_judge.py)，再对完成质量相近的解法比较[生成长度和交互轮数](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/examples/office_grpo/length_turn_penalty.py)。
4. **[评测与复盘](https://neuqrui.github.io/Agent-RL-Atlas/#rl-eval)**　用相同的 [ToolSpace 评测流程](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work/eval)跑完 133 道 OfficeQA Pro 题，未交答案计零分。再按题号对齐结果，检查哪些题从做错变成了做对。

[数据合成](https://github.com/neuqrui/agent-data-synthesis) · [办公训练代码](harness-rl/training/office/) · [评测代码](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work/eval) · [Uni-Agent 与 Harness RL](https://neuqrui.github.io/Agent-RL-Atlas/#uni) · [异步训练](https://neuqrui.github.io/Agent-RL-Atlas/#async) · [训练曲线](https://neuqrui.github.io/Agent-RL-Atlas/#rl-curves)

### RUA · 机械臂操作

在[实验概览](https://neuqrui.github.io/Agent-RL-Atlas/#rua-overview)中比较 VLA, WAM 与 RUA, 再看我们如何[采集教师示范](https://neuqrui.github.io/Agent-RL-Atlas/#rua-synthesis), 训练 4B 模型[编写 Python](https://neuqrui.github.io/Agent-RL-Atlas/#rua-sft), 用[模拟器奖励做在线 RL](https://neuqrui.github.io/Agent-RL-Atlas/#rua-rl), 最后[逐题比较两个检查点](https://neuqrui.github.io/Agent-RL-Atlas/#rua-eval).

## 05 · 代码与本地运行

```text
Agent-RL-Atlas/
├── harness-rl/              Office 和 RUA 的训练入口
│   ├── configs/             两组实验的默认参数
│   ├── training/            共用配置、数据处理和任务执行器
│   ├── uni-agent/           网关与轨迹采集源码
│   ├── patches/verl/        安装时应用的 veRL 补丁
│   └── tests/               无需 GPU 的训练流程测试
├── rua_console/             可独立启动的机械臂控制台
│   ├── harness/             PyRUA-Duplex 源码与测试
│   ├── static/              浏览器界面、麦克风和场景列表
│   └── worker/              在仿真机上执行指令
├── assets/rua/              演示视频、训练曲线和逐题评测数据
└── index.html               学习笔记入口，搭配 script.js 和 styles.css
```

想追踪一次训练请求，可以从[两个任务的执行流程](harness-rl/training/)读起。想看我们改过的框架代码，可以直接读 [Uni-Agent 改动说明](harness-rl/uni-agent/CHANGES.md)和 [veRL 补丁说明](harness-rl/patches/verl/)。只想运行机械臂时，从[控制台部署](rua_console/)开始。

[Harness RL 使用说明](harness-rl/) · [观看六段实验回放](https://neuqrui.github.io/Agent-RL-Atlas/#rua-demo)

| 目录 | 内容 |
| --- | --- |
| [Office / MCP](harness-rl/training/office/) | 核对 449 条示范与 398 个训练任务，运行 OpenCode 并验证交付物 |
| [RUA](harness-rl/training/rua/) | 采集 LIBERO 成功示范，准备 LIBERO-PRO 初态，运行多轮 GRPO |
| [Uni-Agent 源码](harness-rl/uni-agent/uni_agent/) | [请求网关](harness-rl/uni-agent/uni_agent/gateway/) 与 [多轮采样](harness-rl/uni-agent/uni_agent/framework/) |
| [公共训练入口](harness-rl/run.sh) | 共用 Uni-Agent 和 veRL，按任务加载环境与奖励 |
| [全双工控制台](rua_console/) | 在浏览器并排查看仿真画面、逐轮代码与视觉观测，执行中可语音改令 |
| [Duplex Harness](rua_console/harness/) | 从[执行主循环](rua_console/harness/pyrualean/skydive/duplex_runtime.py#L590)追踪模型如何边生成边执行，以及收到新指令后如何切换目标 |

```bash
cd harness-rl
bash run.sh office plan
bash run.sh rua plan
```

这两条命令只打印训练配置。运行机械臂需要在仿真机准备 LIBERO 和模型服务，详见[部署步骤](rua_console/README.md)。

[![左右并排的 LIBERO 相机与模型轨迹](rua_console/preview.jpg)](rua_console/)

---

<details>
<summary><strong>本地阅读与贡献</strong></summary>

文档是静态页面。可以直接打开 [index.html](index.html)，也可以在仓库根目录运行以下命令，然后访问 [localhost:8080](http://localhost:8080)。

```bash
python3 -m http.server 8080
```

按 <kbd>/</kbd> 全文搜索，点击小节标题旁的 <kbd>¶</kbd> 后可从地址栏复制直达链接。正文在 [index.html](index.html)，样式和交互分别在 [styles.css](styles.css) 和 [script.js](script.js)。

欢迎通过 [Issues](https://github.com/neuqrui/Agent-RL-Atlas/issues) 补充报告、指出公式问题或分享复现实验。反馈评测差异时，请附上模型版本、任务集、执行环境和评分方式。

</details>

<p align="center">
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/"><strong>开始阅读 Agent RL Atlas ↗</strong></a>
</p>
