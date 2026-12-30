# Harness RL · RUA 与办公智能体

这套代码让同一个多轮训练框架执行两类任务。机械臂策略生成 Python，在 LIBERO 中移动和抓取。办公策略通过 OpenCode 操作文件或 MCP 工具。两者共用 Uni-Agent 的请求网关、轨迹采集和 veRL 的参数更新。

[Uni-Agent 源码](uni-agent/uni_agent/) · [网关与训练入口](uni-agent/README.md) · [观看实录与实验结果](https://neuqrui.github.io/Agent-RL-Atlas/#rua-demo) · [本地语音控制台](../rua_console/README.md) · [上游依赖与改动](THIRD_PARTY.md)

## 代码导览

从 [run.sh](run.sh) 开始。第一个参数 `office` 或 `rua` 选择任务，第二个参数选择数据准备、训练或配置检查。两个任务用同一个训练入口。

| 要找的内容 | 位置 |
|---|---|
| 模型路径、GPU 数、上下文长度和采样规模 | [configs/](configs/) |
| 一条任务如何变成训练样本，两个执行器有何区别 | [training/](training/) |
| 模型请求、历史前缀比较和多轮轨迹 | [uni-agent/](uni-agent/) · [我们改过的五个文件](uni-agent/CHANGES.md) |
| 安装 veRL、应用训练补丁 | [setup.sh](setup.sh) · [patches/verl/](patches/verl/) |
| 不启动训练就能检查的行为 | [tests/](tests/) |
| 外部仓库版本和许可 | [THIRD_PARTY.md](THIRD_PARTY.md) · [LICENSES/](LICENSES/) |

## 两组实验

| 环节 | RUA | Office / MCP |
|---|---|---|
| 示范 | 40 个 LIBERO 任务，各取 30 个初始状态 | General Work 公共数据集的 449 条示范 |
| SFT | 图像、指令、Python 调用和环境反馈，关闭 thinking | 保留推理和工具调用，监督 assistant 输出 |
| GRPO | 160 种 PRO 变体，5,600 个训练初态，终局成功奖励 | 398 个训练环境，程序验证，可加 rubric 评分和长度惩罚 |
| 每批采样 | 32 个初态，每个 8 次 | 8 个任务，每个 8 次 |
| 更新 | 冻结视觉模块，使用 Score Centering，按序列平均 | 按 token 平均，按组处理长度与轮数惩罚 |
| 默认 GPU | SFT 4 张，RL 2 张 | SFT 2 张，RL 4 张 |

## 先查看配置

从仓库根目录进入 `harness-rl/` 后执行。只查看配置需要 Bash。单元测试另需 Python 3.12 和 NumPy。

```bash
bash run.sh rua plan
bash run.sh office plan
python -m unittest discover -s tests -v
```

训练机使用 Linux、CUDA、Git、uv。两类训练都直接加载仓库中的 `uni-agent/uni_agent/`。`setup.sh train` 将 veRL 安装到 `uni-agent/verl/` 并应用训练补丁。办公和机器人环境的外部依赖仍在 `.deps/`。

```bash
bash setup.sh train
(cd uni-agent && uv sync --frozen --all-packages --python 3.12 --extra fsdp --extra vllm)
export PYTHON="$PWD/uni-agent/.venv/bin/python"
bash run.sh rua config
bash run.sh office config
```

`plan` 打印参数，`config` 用 Hydra 解析完整配置，两者都不启动训练。`sft` 和 `rl` 会实际占用 GPU。下文中的模型路径、服务地址和 GPU 编号都按本机调整。默认输出在 `runs/<domain>/`，用 `SFT_OUT` 或 `RUN_DIR` 指定新实验的独立目录。

## RUA

### 1. 采集成功示范

在仓库根目录按[模拟器安装步骤](../rua_console/README.md#libero)准备 LIBERO，回到 `harness-rl/`，并启动 SAM 3 与兼容 OpenAI 工具调用的教师模型服务。以下命令使用独立的模拟器 Python。调试时可在采集命令后加 `--limit 1`。

```bash
export SAM3_ENDPOINT=127.0.0.1:8455
(
  source .deps/coder/.envs/libero/pyrua-libero.env
  python -m training.rua.collect --model PyRUA-Coder-1.0 --base-url http://127.0.0.1:8000/v1
)
bash run.sh rua demos data/rua/teacher
bash run.sh rua prepare
```

已有逐条轨迹时，直接把含有 `result.json` 和观测文件的父目录传给 `demos`。默认只收录环境终局成功的记录，随机留出 5% 作为 SFT 验证。使用 `--embed-bytes` 可把图片写进 Parquet，省去迁移机器时的路径依赖。原实验的 1,200 次采样得到 1,042 条成功示范，990 条训练、52 条验证。重新采样时以实际统计为准。

### 2. 从 SFT 进入 GRPO

```bash
MODEL_PATH=/models/Qwen3.5-4B bash run.sh rua sft
MODEL_PATH="$PWD/runs/rua/sft/global_step_61/huggingface" bash run.sh rua rl
```

原实验从 SFT 第 1 轮结束的权重开始。换过数据量或 batch 后，请按实际产出的 checkpoint 设置 `MODEL_PATH`。RL 期间保持 SAM 3 服务运行。每 5 步验证，默认训练 40 步。排查轨迹时设置 `ROBOT_GRPO_KEEP_ROLLOUTS=1`，默认会在提取训练分数后清理本轮仿真文件。每条轨迹最多 30 轮交互，策略在 Uni-Agent 网关采样，LIBERO 子进程负责执行和判分。

`prepare` 从上游 LIBERO-PRO 协议读取 160 个任务变体，每个变体用初态 5–39 训练、0 验证、1–4 留出测试。三组共享任务变体。网站报告的 800 条完整协议包含 160 条验证初态。按完整协议，4B SFT 解出 415 条，RL 第 35 步解出 509 条。控制台的演示不计入该评测。

## Office / MCP

```bash
bash setup.sh office
hf download neuqrui/general-work-qwen38-27b --repo-type dataset --local-dir "$PWD/data/office"
bash run.sh office prepare
MODEL_PATH=/models/Qwen3.5-4B bash run.sh office sft
```

首次使用时将数据下载到空目录，下载命令需要 Hugging Face CLI。`prepare` 核对文件哈希、任务 ID 和 SFT 顺序，从任务包重建 RL 输入并逐列比较。Office 30 题和 MCP 23 题均独立于两阶段训练 ID。已有解包数据可运行 `bash run.sh office prepare --check-only`。

RL 需要 Docker 和 iproute2。按[上游镜像说明](https://github.com/neuqrui/agent-data-synthesis#在新服务器准备)在训练机准备 `office-runtime:1`、`office-synth:1` 和 `office-mcp-synth:1`。MCP 镜像需要另备有使用权限的环境引擎。先确认容器能连接训练机的推理网关。

```bash
(cd .deps/synthesis && bash data-synthesis/docker/build.sh)
# 可选。复现实验中的混合判分时，设置本地评审服务。
export RUBRIC_JUDGE_URL=http://127.0.0.1:8035/v1
export RUBRIC_JUDGE_MODEL=Qwen3.8-27B
MODEL_PATH="$PWD/runs/office/sft/global_step_168/huggingface" bash run.sh office rl
```

不设置 `RUBRIC_JUDGE_URL` 时使用程序判分。配置评审服务后，支持 rubric 的任务还会检查交付物内容。若需要提取 PDF 正文，在训练环境中安装 `pypdf`。请只向可信服务发送任务材料。默认每组 8 条采样，长度与轮数惩罚上限 0.10，可用 `GRPO_LENGTH_TURN_PENALTY_MAX=0` 关闭。

## 修改实验

- [run.sh](run.sh) 统一处理数据准备、SFT、GRPO、目录和训练前检查。[training/common/options.sh](training/common/options.sh) 保存公共训练配置。
- [training/rua](training/rua) 与 [training/office](training/office) 各自实现数据转换、环境运行、奖励和专用参数。切换任务无需复制训练器。
- 环境变量 `GPUS`、`ROLLOUT_CONCURRENCY`、`TRAIN_PROMPTS`、`MINI_BATCH`、`ROLLOUTS` 和 `TOTAL_STEPS` 控制规模。使用 `bash run.sh rua plan` 检查参数。办公任务需要保持 `MINI_BATCH=TRAIN_PROMPTS`。资源预算还需计入视觉服务或评审服务。
- 使用可信模型与任务包，在独立环境中执行模型生成的程序。默认只写本地日志。权重、数据、音频和运行目录均不随源码分发。
