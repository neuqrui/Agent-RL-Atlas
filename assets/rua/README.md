# RUA 实验数据与回放

[训练页](https://neuqrui.github.io/Agent-RL-Atlas/#rua-rl)和[评测页](https://neuqrui.github.io/Agent-RL-Atlas/#rua-eval)展示汇总结果。本目录保存用于核对的逐步记录、逐题数据和[演示页](https://neuqrui.github.io/Agent-RL-Atlas/#rua-demo)媒体。

| 文件 | 内容 |
|---|---|
| [training.csv](training.csv) | 两次训练的逐步平均奖励、五步移动均值、验证成功率和同时出现成功与失败的组数 |
| [pro-800.csv](pro-800.csv) | SFT Step 61 与 RL Step 35 的 800 个配对场景。`seed` 为 0 的 160 题参与选模，编号 1–4 为 640 道留出题 |
| `step-*.jpg` | 放碗案例的逐轮观测，第六轮沿用第五轮图像 |
| [bowl.mp4](bowl.mp4)、[soup.mp4](soup.mp4)、[mug.mp4](mug.mp4) | 同一初态下 SFT 与 RL 的动作回放，按仿真步同步 |
| [robodojo.mp4](robodojo.mp4) | 双视角展示 RoboDojo 抓取 |
| [streaming.mp4](streaming.mp4) | 串行与流式执行的计时对照 |
| [rl35-redirect.mp4](rl35-redirect.mp4) 和 [中文字幕](rl35-redirect.zh.vtt) | 自训 RL 模型接到新指令后排队执行与中途改令的对照 |

每段视频的同名 JPG 用作封面。复算成功率时，`solved_within_budget` 表示预算内曾达标，`finish_success` 表示提交成功且终局达标。对比策略时需选用相同列和相同的初态集合。
