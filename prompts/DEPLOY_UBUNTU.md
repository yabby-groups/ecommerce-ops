在 Ubuntu 26.04 LTS amd64 仓库根目录运行 `bash deploy/ubuntu/setup.sh --plan`，核对自动识别的模式及宿主机变更。按实际目标使用统一入口或 `setup-desktop.sh`、`setup-server.sh`。使用对应部署文档。安装和注册服务前核对授权。

供 Codex 在现有项目会话中执行。收到对应的自然语言请求后，按下文直接调用适用入口、验证结果并交付回执。需要人参与时说明具体认证、授权或决策，以及随后如何续做。

Desktop 复用当前活动的本地图形会话。记录 Wayland/X11 和已有 Chrome，缺少会话时报告 WAITING_FOR_DESKTOP。Server 使用持久化虚拟桌面，人工设置 VNC 密码。两种模式均交人工完成 Codex 和店铺认证。远程共享和 Desktop 登录自启动需单独授权。

实际运行 `--check` 和对应目标主机验收脚本，记录 PASS、FAIL、BLOCKED、UNKNOWN。空缺的实机证据保留 UNKNOWN。项目运行环境和数据保存在 checkout。
