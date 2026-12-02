# Ubuntu Desktop 26.04 LTS 部署

## 新系统

1. 在 Ubuntu Desktop 26.04 LTS amd64 上登录预期开展运营的普通用户。用终端进入项目根目录。通过 Ubuntu APT 安装 Git 或复制已获取的仓库。
2. 查看自动识别结果与变更计划。运行无参模式交互批准基础依赖，或在批准后使用 `--apply`。

   ```bash
   bash deploy/ubuntu/setup.sh --plan
   bash deploy/ubuntu/setup-desktop.sh
   bash deploy/ubuntu/agent.sh login
   bash deploy/ubuntu/setup-desktop.sh --check
   ```

3. 在可见运营 Chrome 完成店铺登录，按既有工作流核对身份和绑定页面。通过项目根目录启动 `bash deploy/ubuntu/agent.sh`，在 Codex 中用 `/mcp` 核对项目 MCP，调用 `list_pages` 检查同一标签页。
4. 若从 SSH 安装且当前终端缺少原生图形会话环境，运行时仍可落盘。出现 `WAITING_FOR_DESKTOP` 时，从 Ubuntu 本地图形终端运行 `setup-desktop.sh --resume`。如有错误，查阅 `.runtime/logs/host-setup.log` 和 `.runtime/host/stage`。

部署优先复用系统 Google Chrome 和当前桌面。Chrome 缺失时，从官方 DEB 解包至项目工具目录，真实沙盒和 MCP 由运行检查确认。Ubuntu 的 AppArmor 或主机库可能阻止项目路径的 Chrome。若本地 Chrome 启动失败，保留日志，经授权使用官方系统包，并重跑 `setup-desktop.sh --resume --allow-system-chrome`。系统包可能注册 Google 的 APT 更新源。Chrome 以普通用户运行并使用沙盒，DevTools 仅绑定 loopback。

Codex、Python、Node、uv、npm 依赖、MCP 配置、Skills、Profile、SQLite、日志和业务文件落在 checkout。Desktop 使用当前用户的本地活动会话及 D-Bus。Wayland 和 X11 分别传入各自的套接字或显示环境，Chrome 以相应的 Ozone 后端启动。项目部署复用系统桌面和系统电源策略。

## 登录启动及操作

部署生成 `.runtime/host/shortcuts/` 下五个入口。Ecommerce Browser 请求在已有实例中激活标签页，实际窗口前置由桌面焦点策略决定。Ecommerce Pause 等待在途 MCP 调用结束并暂停队列，Chrome 可继续人工操作。Ecommerce Resume 解除接管和队列暂停，下一次任务重新核对目标。

经用户授权可选安装应用程序菜单和登录后自启动。移除入口使用 `uninstall.sh --apply`。

```bash
bash deploy/ubuntu/desktop/integrate.sh --install-menu
bash deploy/ubuntu/desktop/integrate.sh --install-autostart
```

Chrome 与调度器由临时 systemd 用户服务管理。Codex 退出后 Chrome 继续运行。成功登录并有图形会话后，手动启动或获授权的 XDG Autostart 启动 Chrome，随后检查 DevTools、MCP 和 Codex 认证，再派发任务。锁屏或活动会话丢失时暂停新任务派发。注销后关闭会话 Chrome，重登后经自启动或手动启动恢复服务。SQLite 保留暂停和任务状态，中断任务依既有恢复逻辑转入待核验状态。需要无本地登录开机恢复时使用 Server 部署。自动登录、休眠和锁屏选项属于独立的主机安全决策。无人值守配置前记录设备访问权限、重启登录与睡眠实际行为，再由操作员批准系统变更。

## 远程共享当前桌面

经授权在 GNOME 设置中检查 **Remote Desktop → Desktop Sharing**，配置桌面共享身份验证，按需允许远程控制。先核对目标地址监听范围与网络策略，使用已有受限私网（例如 Tailscale）或通过已有 SSH 服务建立本地隧道。只在已有访问控制限制了主机端 RDP 访问时使用隧道。GNOME 的 Remote Login 可能创建另一个会话，当前桌面接管使用 Desktop Sharing。 [Ubuntu Desktop Sharing](https://documentation.ubuntu.com/desktop/en/latest/how-to/share-your-desktop-remotely/)

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:13389:127.0.0.1:3389 operator@DESKTOP
```

把 3389 换成实际桌面共享端口。macOS 使用 Windows App，Windows 使用远程桌面连接，Ubuntu 使用 Remmina，分别连接 `127.0.0.1:13389`，核对证书指纹和运营 Profile。只通过受限网络访问 RDP，禁止对公网开放 RDP、VNC 或 DevTools。桌面共享功能依赖 GNOME 版本、登录会话和锁屏状态。分别验证锁定、断开、注销和会话切换。无法共享时回到本地解锁或重新登录，重新确认同一个项目 Chrome。需要稳定无登录远程桌面时走 Server 方案。 [GNOME Desktop Sharing](https://help.gnome.org/users/gnome-help/stable/sharing-desktop.html.en)

## 目标主机验收

从新装 26.04 LTS amd64 开始，在 GNOME Wayland 和实际支持的 X11 桌面各执行一次。保存安装前后包清单和 Chrome 路径，核对自动选 Desktop、原桌面和系统 Chrome 复用、未新增 XFCE/TigerVNC，并重复执行部署。系统 Chrome 缺失路径应另行实测。使用验收店铺或本地测试页。

```bash
bash deploy/ubuntu/acceptance-desktop.sh
```

关闭已接入 MCP 的 Codex 会话后运行验收，Chrome 继续运行。入口读取实际 MCP `list_pages`、Profile、端口、调度状态、认证和隔离。结果位于 `.runtime/logs/desktop-acceptance-{wayland,x11}.txt`。另记录以下实测并附 commit、系统版本和会话类型。

| 验收 | 操作与证据 |
| --- | --- |
| 本地窗口与接管 | 在可见 Chrome 打开测试页。Codex `list_pages`、`take_snapshot`。人工暂停并编辑测试页，恢复后 Codex 再取快照。核对同一 PID、Profile、窗口、标签和页面状态。 |
| Codex 重连 | 退出并重开 Codex。记录 Chrome PID、标签与已登录会话延续。 |
| 三端远程 | macOS、Windows、Ubuntu 分别连接。用本地与远程交替操作同一测试标签页，验证网络范围及远端断开影响。 |
| 调度与恢复 | 配置只读验收任务。核对成功证据，暂停后检查新任务未领取，并验证中断任务恢复、重复部署与备份。 |
| 锁定、注销、开机 | 各阶段核对是否派发、Chrome 状态、远端共享、恢复任务和人工暂停是否保留。开机登录前预期无图形运营，登录后核对获授权的自动启动。 |
| 平台回归 | 在 Server 跑独立验收，macOS 和 Windows 跑原 bootstrap 和本地 MCP 验收。 |

用 PASS、FAIL、BLOCKED、UNKNOWN 记录结果。不写入认证信息、个人资料、完整业务 URL 或诊断页面内容。

Ubuntu Server 安装 GNOME、登录恢复及共享 Profile 快照见 [GNOME 工作站手册](ubuntu-workstation.md)。
