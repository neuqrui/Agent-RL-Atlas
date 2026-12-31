# LIBERO 语音控制台

[Duplex 源码导览](harness/) · [全双工主循环](harness/pyrualean/skydive/duplex_runtime.py#L590) · [流式解析](harness/pyrualean/skydive/stream_parser.py#L149) · [指令打断](harness/pyrualean/skydive/reflex.py#L76) · [控制台接入](worker/episode.py#L384-L422)

浏览器显示主视角和腕部画面，支持连续任务、中途改令、暂停和恢复。识别文字、模型生成的代码、策略耗时与通信往返时间可分开查看。此版本只连接 LIBERO 仿真。

![主相机与模型逐轮输出](preview.jpg)

左侧为主相机，点击右下角腕部画面可交换视角。右侧「逐轮输出」显示生成的代码、工具返回与图片。「初始 Prompt」显示首轮请求及工具定义。「跟随最新」开启时自动跟进当前轮。手机窄屏将轨迹放在操作栏下方。

顶部「计时详情」可查看策略耗时、首个动作帧、通信往返和画面传输估计，并导出当前服务会话的 CSV。历史菜单列出本次服务启动后执行的任务，重置场景仍能回看。图片和历史轨迹按需从仿真机读取。

## 文件导览

在 Atlas 根目录运行 `python -m rua_console.server`。浏览器连接本机的 Python 服务，本机服务再通过标准输入输出与仿真进程通信。模拟器可以在同一台机器上，也可以通过 SSH 运行在另一台机器上。

| 文件或目录 | 职责 |
|---|---|
| [server.py](server.py) | 启动网页、管理场景与命令、接收仿真状态 |
| [static/](static/) | 主相机、腕部小窗、右侧模型轨迹、计时和麦克风 |
| [voice.py](voice.py) | 接收音频块、增量识别和断句 |
| [timing.py](timing.py) | 汇总本地与仿真机计时，计算暂停时长并导出 CSV |
| [trace_store.py](trace_store.py) | 合并实时轨迹，按需读取历史请求和图片 |
| [harness/](harness/) | 内置 PyRUA-Duplex，解析 Python 语句、调度机械臂、处理中断并更新执行历史 |
| [worker/](worker/) | 加载 LIBERO，执行模型代码，响应改令，回传相机和工具结果 |
| [requirements.txt](requirements.txt) | 语音识别所需的本地依赖 |
| [test_console.py](test_console.py) | 检查场景、指令切换、历史记录和暂停计时 |

想增加任务时先看 [scenes.json](static/scenes.json)。想切换定位方法时先看 [config.example](worker/config.example)。控制台不需要启动训练进程。可以先用 `python -m unittest rua_console.test_console` 检查本地代码，无需连接 GPU。

## LIBERO

在 Linux 仿真机，从 Atlas 仓库根目录执行。准备好 Git、Python 3.11 和上游渲染依赖。部署控制台时无需安装训练框架。

```bash
bash harness-rl/setup.sh rua_console
(
  cd harness-rl/.deps/coder
  PYTHON=python3.11 bash install/libero.sh "$PWD/.envs/libero"
  .envs/libero/bin/python -c 'import cv2' || .envs/libero/bin/python -m pip install 'opencv-python-headless<4.12'
)
bash rua_console/worker/start.sh --check-harness
```

安装脚本拉取 Coder 来准备 LIBERO。控制台复用这个 Python 环境，默认从仓库里的 [harness/pyrualean/](harness/pyrualean/) 加载 Duplex，无需额外下载 Duplex。最后一条命令打印实际加载的源码路径。旧版的 `harness-rl/.deps/duplex` 可保留，默认启动时不会读取它。

**使用 SAM 3 时**，需先获准访问权重，按上游说明配置下载或指定 `SAM3_CHECKPOINT_PATH`。另开终端启动服务，下面的 GPU 编号按实际资源调整。仅运行默认深度定位控制台可跳过此步。

```bash
cd harness-rl/.deps/coder
PYTHON=python3.11 bash install/sam3.sh "$PWD/.envs/sam3" "$PWD/.envs/sam3-checkpoint"
source .envs/sam3/pyrua-sam3.env
python -m pyrualean.hosts.sam3_service --host 127.0.0.1 --port 8455 --gpu 0
```

## 策略与定位

用支持图像和流式工具调用的推理服务加载自己的 Hugging Face 格式策略权重。例如在安装了兼容 vLLM 的环境中运行以下命令。此处的服务名是本地别名。

```bash
vllm serve /models/rua-4b-rl --host 127.0.0.1 --port 8000 \
  --served-model-name rua-4b-rl --max-model-len 65536 \
  --enable-auto-tool-choice --tool-call-parser qwen3_coder
```

在仿真机的 Atlas 根目录执行 `cp -n rua_console/worker/config.example rua_console/worker/config.local`。编辑本机的 `config.local`，每次加载场景时工作进程都会读取它。

| 设置 | 用途 |
|---|---|
| `RUA_URL`、`RUA_MODEL` | 策略服务的 /v1 地址和服务名 |
| `RUA_LOCATOR=depth` | VLM 提框，去除桌面和机械臂后，在相邻像素的三维距离小于 1 cm 时连边，保留最大连通区域 |
| `LOCATOR_URL`、`LOCATOR_MODEL` | 可单独配置定位模型，默认复用策略服务。网页改令实录使用 4B RL 第 35 步规划、4B SFT 第 183 步定位 |
| `RUA_LOCATOR=sam3`、`SAM3_ENDPOINT` | 让分割服务根据文字和图像返回目标掩码 |
| `LIBERO_ENV` | 指向已安装的 LIBERO 环境目录，里面应有 `pyrua-libero.env` |
| `DUPLEX_ROOT` | 默认留空。只有要切换到外部 Duplex 版本时，才指定含 `src/pyrualean/` 的上游仓库根目录 |

## 浏览器

在电脑上进入 Atlas 仓库根目录。文字控制只依赖 Python 标准库。语音使用本机 CPU，需要提前缓存模型。可只下载要用的语言。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r rua_console/requirements.txt
python -c 'from faster_whisper import WhisperModel; [WhisperModel(n,device="cpu",compute_type="int8") for n in ("base","base.en")]'
# 如果模拟器就在本机，请跳过下面两行。SSH 别名应当支持非交互登录。
export RUA_SSH=robot-gpu
export RUA_REMOTE_DIR=/absolute/path/to/Agent-RL-Atlas
python -m rua_console.server
```

如果之前在 `harness-rl/` 启动控制台，迁移后请在两端都从仓库根目录启动。将本地配置移到 `rua_console/worker/config.local`，并把 `RUA_REMOTE_DIR` 设为远端仓库根目录。

打开 [127.0.0.1:8836](http://127.0.0.1:8836/)。端口已占用时可改用 `RUA_PORT=8848 python -m rua_console.server`。可用 `RUA_SCENE` 指定默认场景序号，从 0 开始。网页只监听本机。远程模式通过 SSH 启动工作进程并收发状态与画面，远端无需开放网页端口。

1. 选择一个场景，等待主画面出现。点击「填入示例」确认模拟器原始指令，点击「执行任务」。
2. 执行中可直接发送新目标。控制台取消待执行动作，保留当前物理状态。完成后可以继续下一个任务，点「重置」才重新初始化。
3. 选择语言，允许使用麦克风。默认仅转写，勾选「自动执行和改令」才会直接发送。音频在本机处理，确认后的文本会送给策略。
4. 计时从推理开始。通信往返是单独测量的样本，不能直接从整条轨迹耗时中扣除。自定义任务由用户看画面核实，模拟器原始目标的成功标记只对应原任务。

[场景表](static/scenes.json) 中的八组 suite、task 和 seed 来自有终局成功记录的初始场景。示例包含食品入篮、整理餐具和打开抽屉。初次体验建议从牛奶入篮开始。使用第 35 步 4B RL 策略和深度定位做单次复测时，牛奶入篮达标，开中层抽屉未达标。其余六个场景未用此配置复测。每次都从初始状态重新推理。添加场景时配套提供同名 JPG 缩略图，重启网页服务即可。运行记录留在仿真机的 `runs/console/`，请勿将其随源码提交。
