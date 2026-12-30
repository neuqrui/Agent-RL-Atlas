# 训练框架补丁

[verl/](verl/) 存放对固定版本 veRL 的两处修改。安装时，[setup.sh](../setup.sh) 把补丁应用到本地 `uni-agent/verl/`。GitHub 上能看到差异，安装后可查看完整训练器。

Uni-Agent 的修改已直接包含在 [uni_agent/](../uni-agent/uni_agent/) 源码中。排查 OpenCode 误回滚或 RUA 采样分布对齐时，请看 [CHANGES.md](../uni-agent/CHANGES.md)。
