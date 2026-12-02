# Ubuntu 26.04 LTS 生产部署

专用部署支持 amd64。新建 checkout 自动参考当前活动图形会话、显示管理器和已安装桌面组件。已部署 checkout 优先使用 `.runtime/host/mode`。其他环境继续使用跨平台 bootstrap。

```bash
bash deploy/ubuntu/setup.sh --plan
bash deploy/ubuntu/setup.sh
bash deploy/ubuntu/setup.sh --check
```

`--mode desktop` 和 `--mode server` 可显式选择。等价入口为 `setup-desktop.sh` 和 `setup-server.sh`。各入口支持 `--plan`、`--apply`、`--resume`、`--check`。

- Desktop 使用普通登录用户当前的可见桌面，支持本地操作和经授权的活动会话远程共享。 [Desktop 部署和验收](ubuntu-desktop-deployment.md)
- Server 使用持久化虚拟 X11 桌面和 SSH 隧道内的 VNC，支持开机后在无本地登录状态下运行。 [Server 部署](ubuntu-server-deployment.md)
- 两种模式共用项目运行时、Profile、Skills、官方 Chrome DevTools MCP、SQLite、调度与备份。 [运行手册](ubuntu-operations.md)

切换前完成或安全暂停任务，通过原模式 `stop.sh --all` 和 `uninstall.sh --apply` 停止 Chrome 和移除服务入口。再显式运行目标模式部署，核对登录和页面后恢复队列。保留同一 checkout 的业务数据、登录和配置。Google Chrome 的 Linux amd64 发行包与系统沙盒受主机发行版兼容性约束。

Ubuntu Server 安装 GNOME、登录恢复及共享 Profile 快照见 [GNOME 工作站手册](ubuntu-workstation.md)。
