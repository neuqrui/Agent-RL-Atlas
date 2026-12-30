# 控制台前端

浏览器从 [server.py](../server.py) 加载这些静态文件，无需 Node.js 构建。启动命令和仿真机配置见[控制台说明](../README.md)。

| 文件 | 在页面上负责什么 |
|---|---|
| [index.html](index.html) 和 [style.css](style.css) | 页面结构、左右布局、相机和操作栏样式 |
| [app.js](app.js) | 收取状态和画面，提交任务、暂停、恢复和改令，管理麦克风输入 |
| [pcm.js](pcm.js) | 在 AudioWorklet 中把麦克风采样转换为音频块，交给主线程 |
| [trace.js](trace.js) 和 [trace.css](trace.css) | 右侧逐轮输出、初始 Prompt、历史任务与图片 |
| [timing.js](timing.js) | 计时详情、历史时长和导出操作 |
| [scenes.json](scenes.json) 和 [scenes/](scenes/) | 八个场景的元数据和选择界面的缩略图 |

## 添加场景

在 `scenes.json` 中追加一条记录，提供唯一的 `tag`、LIBERO 的 `suite`、`task`、`seed` 和界面显示的 `name`、`category`。将同名 JPG 放到 `scenes/`，例如 `libero_object_t7_s43.jpg`。初始画面由模拟器生成，缩略图仅用于选择场景。

变更场景数量时，同步更新 [test_console.py](../test_console.py) 中的数量断言。重启控制台后再检查新场景的初始状态和原始指令。
