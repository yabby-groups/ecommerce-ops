# Ubuntu Server 26.04 LTS 部署

生产目标为 Ubuntu Server 26.04 LTS amd64。官方发布说明列出 26.04.1。持久化 XFCE/X11 虚拟桌面由 systemd 管理，安装完成后，主机开机即可创建会话。arm64 对本项目采用的 Google Chrome Stable Linux 发行渠道标记 BLOCKED，Codex CLI 自身有 Linux arm64 资产。 [Ubuntu](https://documentation.ubuntu.com/release-notes/26.04/) · [Chrome](https://support.google.com/chrome/a/answer/7100626) · [Codex](https://github.com/openai/codex/releases/tag/rust-v0.173.0)

使用普通 sudo 账户。在需要 Git 获取仓库时，可使用 Ubuntu APT 安装 Git，或将已获取的仓库复制到新主机。进入仓库根目录后运行。

```bash
bash deploy/ubuntu/setup-server.sh --plan
bash deploy/ubuntu/setup-server.sh
bash deploy/ubuntu/agent.sh login
bash deploy/ubuntu/setup.sh --check
```

交互部署显示变更并询问确认，然后提示设置 VNC 密码。已准备 VNC 密码文件时可使用 `--apply`。失败后检查 `.runtime/logs/host-setup.log` 和 `.runtime/host/stage`，修复原因后使用 `--resume` 重跑幂等阶段。

APT 从主机当前 Ubuntu 源解析 XFCE、TigerVNC、中文字体、IBus 和宿主引导 Python。Chrome 优先复用系统 Stable，否则安装官方 amd64 DEB，依赖由 APT 解析。Google DEB 的维护脚本可能注册自身更新源。项目锁定 Node 24.23.0、Python 3.14.2、uv 0.9.16、Chrome DevTools MCP 1.14.0 和 Codex CLI 0.173.0。Codex 认证通过自身流程生成，认证和操作系统日志属于外部边界。项目目录隔离是路径和生命周期约定。 [MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) · [Codex 非交互模式](https://developers.openai.com/codex/noninteractive/)

## 远程连接

在 macOS Terminal、Windows PowerShell 或 Ubuntu Terminal 的 OpenSSH 客户端执行，将用户和地址换成实际值。已有私网可提供 SSH 地址。

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5919:127.0.0.1:5919 operator@SERVER
```

保持隧道开启，用 TigerVNC Viewer 连接 `127.0.0.1::5919`，输入部署时设置的密码。若本地端口冲突，将前一个 5919 改为 15919，Viewer 连接 `127.0.0.1::15919`。使用已打开的运营 Chrome。可用 Viewer 远端调整选项或 XFCE 显示面板测试分辨率。


## 开机与人工接管

系统服务随开机启动，支持无显示器和无本地登录。Chrome 属于普通部署用户。Codex 认证、店铺登录失效或人工接管仍需人工处理。通过 VNC 使用原有窗口和标签页。接管前运行队列 handoff，恢复前核对店铺和绑定页面。运行目标主机验收检查开机、备份和调度恢复。

```bash
bash deploy/ubuntu/acceptance.sh --test-profile
```

在专用验收 checkout 执行，详见 [Ubuntu Server 验收](ubuntu-acceptance.md)。
