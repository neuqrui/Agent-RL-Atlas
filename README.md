<p align="center">
  <a href="https://neuqrui.github.io/Agent-RL-Atlas/"><img src="assets/readme/atlas.webp" width="100%" alt="Agent RL Atlas 内容地图。技术报告、评测、系统与算法，贯穿数据合成、多轮 SFT 和 Harness RL，并应用于 Work 与 RUA。"></a>
</p>

<p align="center">
  <strong><a href="https://neuqrui.github.io/Agent-RL-Atlas/">在线笔记 ↗</a></strong> &nbsp;·&nbsp;
  <strong><a href="harness-rl/">训练代码</a></strong> &nbsp;·&nbsp;
  <strong><a href="rua_console/">机械臂控制台</a></strong>
</p>

**Agent RL Atlas** 解读多篇技术报告中的 Agent 后训练方案，梳理常用的后训练算法。笔记重点介绍如何通过**数据合成**构建可执行、可验证的任务，以及如何用 **Harness RL** 让模型从环境反馈中学习。

我们基于 **Qwen3.5-4B**，在 **Work**（办公与业务操作）和 **RUA**（机械臂控制）两个场景跑通了从示范采集、多轮 SFT、在线 RL 到逐题评测的完整流程。两组实验共用一套训练框架，代码、训练曲线和评测记录均已公开。

## <img src="assets/readme/news.svg" width="28" height="28" align="top" alt=""> News

- **2026-12-31**　开源 [Work 与 RUA 的训练代码](harness-rl/)，发布 [RUA 中英双语笔记](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-overview)和支持语音打断的 [LIBERO 控制台](rua_console/)。
- **2026-12-30**　[Agent RL Atlas](https://neuqrui.github.io/Agent-RL-Atlas/) 上线，发布[五份技术报告对照](https://neuqrui.github.io/Agent-RL-Atlas/#compare)、[评测基准](https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks)和[算法导读](https://neuqrui.github.io/Agent-RL-Atlas/#algorithm)。

## <img src="assets/readme/notes.svg" width="28" height="28" align="top" alt=""> 笔记导览

<table>
  <thead><tr><th align="left" width="110">主题</th><th align="left">阅读入口</th></tr></thead>
  <tbody>
    <tr>
      <td><strong>技术报告</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#compare">五份报告对照</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#minimax-m4">MiniMax-M4</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#mimo">MiMo-V2.6</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#k3">Kimi K3</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#k2">K2-Horizon</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#iquest">IQuest-Q1</a></td>
    </tr>
    <tr>
      <td><strong>评测基准</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-coding">编程</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-tools">工具调用与自动化</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-search">搜索与研究</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-computer">电脑操作</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#benchmarks-work">专业工作</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#officeqa">OfficeQA-Pro 题例</a></td>
    </tr>
    <tr>
      <td><strong>训练系统</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#harbor">Harbor</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#harness">Agent Harness</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#uni">Uni-Agent</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#async">异步 RL</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#partial">Partial Rollout</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#loss-aggregation">损失聚合</a></td>
    </tr>
    <tr>
      <td><strong>Work 实践</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#practice-overview">实验概览</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#practice-synthesis">数据合成</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#practice-sft">多轮 SFT</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#practice-rl">Harness RL</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#practice-eval">评测分析</a></td>
    </tr>
    <tr>
      <td><strong>RUA 实践</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-overview">RUA 概览</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-synthesis">示范采集</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-sft">多轮 SFT</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-rl">在线 RL</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-eval">评测分析</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-streaming">全双工执行</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=en#rua-overview">English</a></td>
    </tr>
  </tbody>
</table>

### 常用后训练算法

[算法导读](https://neuqrui.github.io/Agent-RL-Atlas/#algorithm)按训练环节组织公式、例题和实现细节。例如，同一任务的 8 次尝试得分相同时，[GRPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-grpo) 的组内优势为零。[DAPO](https://neuqrui.github.io/Agent-RL-Atlas/#algo-dapo) 通过动态采样保留组内得分有差异的任务。

<table>
  <thead><tr><th align="left" width="110">方向</th><th align="left">方法与专题</th></tr></thead>
  <tbody>
    <tr>
      <td><strong>策略优化</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-ppo">PPO</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-grpo">GRPO</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-dapo">DAPO</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-gspo">GSPO</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-cispo">CISPO</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-icepop">IcePop</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-direct-is">双侧重要性采样</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-sapo">SAPO</a> · <a href="harness-rl/uni-agent/CHANGES.md#score-centering">Score Centering 实现</a></td>
    </tr>
    <tr>
      <td><strong>奖励与优势</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-grm">Agentic GRM</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-grs">GRS</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-gar">GAR</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-segment">分段行为惩罚</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-length">组相对长度惩罚</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-effort">推理预算</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-turns">长度与轮次联合惩罚</a></td>
    </tr>
    <tr>
      <td><strong>微调与蒸馏</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-sft">SFT</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-ftpo">FTPO</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-opd">OPD</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-mopd">MOPD</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-mopd2">MOPD²</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-horizon">分阶段延长轨迹</a></td>
    </tr>
    <tr>
      <td><strong>模型合并</strong></td>
      <td><a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-residual">残差合并</a> · <a href="https://neuqrui.github.io/Agent-RL-Atlas/#algo-iso-ram">ISO-RAM</a></td>
    </tr>
  </tbody>
</table>

## <img src="assets/readme/research.svg" width="28" height="28" align="top" alt=""> Work 与 RUA 后训练实验

两组实验都用 Uni-Agent 采集多轮轨迹，用 veRL 更新策略。在线训练时，我们将任务环境重置到同一初态，独立采样 8 条轨迹，再根据组内得分差异估计每条轨迹的相对优势。

| 环节 | Work · 办公智能体 | RUA · 机械臂控制 |
| :--- | :--- | :--- |
| 任务 | 编辑文档、执行脚本、更新业务记录 | 编写 Python 程序控制机械臂抓取和放置物体 |
| 示范 | 从 OpenCode 轨迹中筛选出 472 条训练示范 | 在 LIBERO 中采集并筛选出 990 条训练示范 |
| RL 环境 | 398 个可重置的任务环境 | LIBERO-PRO 的 5,600 个训练初态 |
| 奖励 | 检查交付文件和业务记录，结合评分细则打分 | 模型提交成功且终局达标得 1 分，否则得 0 分 |
| 复现 | [训练代码](harness-rl/training/office/) · [逐题得分](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/results/scores.csv) | [训练代码](harness-rl/training/rua/) · [逐题得分](assets/rua/pro-800.csv) |

Work 的[公开任务包](https://huggingface.co/datasets/neuqrui/general-work-qwen38-27b)剔除了与 MCP 评测集重合的 23 条示范，保留 449 条。

### 评测结果

以 SFT 为基线，在线 RL 使 OfficeQA-Pro 标准流程的正确率提高了 **5.26 个百分点**，LIBERO-PRO 的预算内成功率提高了 **11.75 个百分点**。

<p align="center">
<picture>
  <source media="(max-width: 600px)" srcset="assets/atlas-scores-mobile.svg">
  <img src="assets/atlas-scores.svg" width="100%" alt="OfficeQA-Pro 正确率，Base 24.06%、SFT 30.08%、RL 35.34%。LIBERO-PRO 预算内成功率，SFT 51.88%、RL 63.63%。增幅均以 SFT 为基线。">
</picture>
</p>

- **[OfficeQA-Pro](https://neuqrui.github.io/Agent-RL-Atlas/#practice-eval)**　评测覆盖全部 133 道题，未提交答案计零分。从 Base 到 RL，正确率由 24.06% 提升至 35.34%。
- **[LIBERO-PRO](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-eval)**　图中汇总了 800 个初态，其中 160 个用于选模。单看其余 640 个留出初态，成功率由 52.19% 提升至 64.22%。

### 训练奖励

<p align="center">
<picture>
  <source media="(max-width: 600px)" srcset="assets/readme/atlas-rewards-mobile.png">
  <img src="assets/readme/atlas-rewards.png" width="100%" alt="首尾两个完整窗口对比，Work 的平均奖励从 0.300 升至 0.442，RUA 从 0.504 升至 0.619。">
</picture>
</p>

浅色线表示每次更新的平均奖励，粗线表示滑动均值。Work 统计扣除长度与轮次惩罚前的任务得分，窗口为 10 次更新。RUA 展示冻结视觉编码器并使用 Score Centering 的训练结果，窗口为 5 次更新。两图的纵轴范围不同。

[Work 训练记录](https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/results/rl.csv) · [RUA 训练记录](assets/rua/training.csv) · [Python 绘图脚本](assets/readme/plot_rewards.py)

## <img src="assets/readme/motion.svg" width="28" height="28" align="top" alt=""> RUA 演示

<p align="center">
<a href="https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-demo">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/readme/rua-tasks.jpg">
    <img src="assets/readme/rua-tasks.webp" width="100%" alt="LIBERO-PRO 中三条 4B RL 成功轨迹。左侧把碗放到盘子上，中间把汤罐放进篮子，右侧摆放杯子和布丁。">
  </picture>
</a>
</p>

**4B RL 策略 · 4 倍速仿真回放**　从左到右依次为放碗入盘、汤罐入篮、摆放杯子与布丁。三条轨迹均通过终局判定。回放省略了模型推理等待。点击动图可查看[同一初态下的 SFT 与 RL 对照](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-demo)。

<details>
<summary><strong>全双工控制 · 抓取途中改变放置目标</strong></summary>

两侧使用相同的 4B RL 模型。左侧按顺序执行两条指令。右侧采用全双工执行器，模型每生成一条完整的 Python 语句，执行器就可以调度它。收到新指令后，系统丢弃尚未执行的动作，保持抓握并重新规划。

[![左侧按顺序完成两条指令。右侧在牛奶放进篮子前接收改令，保持抓握并直接放到篮子前方。](assets/rua/redirect-preview.webp)](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-redirect)

</details>

[语音改令回放](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-redirect) · [串行与流式执行](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-streaming) · [RoboDojo 抓取](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-dojo) · [部署控制台](rua_console/)

## <img src="assets/readme/code.svg" width="28" height="28" align="top" alt=""> 代码与复现

[Harness RL](harness-rl/) 提供共用的训练入口。先在仓库根目录运行下面的命令即可检查两个场景的配置，无需 GPU。

```bash
cd harness-rl
bash run.sh office plan
bash run.sh rua plan
```

| 入口 | 代码与数据 |
| :--- | :--- |
| [训练脚本](harness-rl/run.sh) | [默认配置](harness-rl/configs/) · [公共训练逻辑](harness-rl/training/common/) · [单元测试](harness-rl/tests/) |
| [Work](harness-rl/training/office/) | [数据合成](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work) · [公开任务包](https://huggingface.co/datasets/neuqrui/general-work-qwen38-27b) · [交付物评分](harness-rl/training/office/rubric_judge.py) · [评测脚本](https://github.com/neuqrui/agent-data-synthesis/tree/main/general-work/eval) |
| [RUA](harness-rl/training/rua/) | [训练配置](https://neuqrui.github.io/Agent-RL-Atlas/?ruaLang=cn#rua-rl-config) · [训练曲线与逐题记录](assets/rua/) · [运行器](harness-rl/training/rua/runner.py) · [仿真环境](rua_console/worker/) |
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
