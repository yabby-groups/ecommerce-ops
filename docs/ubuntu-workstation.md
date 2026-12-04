# Ubuntu 26.04 GNOME 工作站

在有 sudo 的普通运营账号下检出仓库的 `main`，从根目录运行。

```bash
bash deploy/ubuntu/bootstrap.sh --dry-run
bash deploy/ubuntu/bootstrap.sh
bash deploy/ubuntu/doctor.sh --json
```

现有可用桌面自动复用。用 `--no-desktop` 跳过桌面包安装。引导器调用原有
`setup.sh`，安装 Desktop Minimal 所需软件包、官方 Chrome Stable、项目级
Codex 和锁定的 MCP。项目 Node 保持版本固定，Ubuntu 工作站可复用兼容的系统 Python。
旧版原生 Desktop 部署沿用项目数据。若正在运行旧 X11 Server 服务，先按
[Server 切换手册](ubuntu-deployment.md) 正常停止与注销旧服务再迁移。

## 登录、远程和重启

登录主机现有 GNOME 会话。XDG 登录入口启动项目的 systemd 用户服务。可在终端用
`bash deploy/ubuntu/start.sh` 手动恢复。在 GNOME 应用搜索中打开 **Ecommerce Codex**。使用第三方 API 时，在 Ubuntu 用户的
`~/.codex/config.toml` 中设置 `model`、`model_provider` 和对应服务商的 `env_key`。
GNOME 启动器通过交互式 Bash 加载 `~/.bashrc`，Codex 读取其中导出的 API Key 环境变量。进入受信任项目后执行 MCP `list_pages`。使用
`bash deploy/ubuntu/stop.sh` 停调度器，追加 `--all` 同时关闭项目 Chrome。
服务日志可从 `systemctl --user list-units 'ecommerce-*'` 定位并用
`journalctl --user -u UNIT` 查看。登录前机器报告 WAITING_FOR_DESKTOP。

仅在操作员选择时运行 `bootstrap.sh --enable-autologin` 或
`bootstrap.sh --disable-autologin`。设置在 GDM 下次启动时生效。维护窗口重启后重新运行
doctor。登录密钥链锁定时在 GNOME 中解锁。电源配置默认禁止交流电空闲挂起，息屏和锁屏
可由运营账号在 GNOME 设置中选择。无显示器时查看 `/sys/class/drm/card*-*/status`，
连接物理显示器或兼容的显示模拟器并验证 seat0 实际出现 Wayland 会话。

`bootstrap.sh --remote-desktop` 安装 GNOME Remote Desktop 并给出设置步骤。
在 GNOME 的「设置 → 系统 → 远程桌面 → 桌面共享」中启用共享并填写 RDP 凭据。
Remote Login 会建立远程登录会话。共享验收要求在现有本地会话上打开。
开通前核对现有防火墙、路由和远程登录监听，仅允许受信任 LAN 或 Tailscale 来源。
使用 macOS Windows App、Windows 远程桌面连接或 Ubuntu Remmina，地址以 GNOME
显示的实际主机和端口为准。Tailscale 网络配置由操作员管理。
`--no-remote-desktop` 在运营用户的 GNOME 会话中禁用 RDP 桌面共享。

## Profile 持久化、迁移和回滚

Chrome 用 `.runtime/browser/profiles/default`。默认由系统分配 loopback 调试端口。
停服务与 Chrome 后可写入 `.runtime/browser/debug-port` 选择固定端口，填 0 恢复动态分配。
若要把浏览器数据放到另一磁盘，停止所有使用该目录的服务，复制完整
`.runtime/browser` 到运营用户独占且权限为 0700 的本地持久盘，再用同名目录链接接回。
确认挂载后再启动。先保留原目录，直到完成读写和重新登录验收。

```bash
bash deploy/ubuntu/stop.sh --all
.venv/bin/python -m ecommerce_ops browser backup
.venv/bin/python -m ecommerce_ops browser restore NAME --confirm replace-profile
```

快照存于 `.runtime/browser/backups`，包含 Chrome 本地状态，只存放在受控磁盘。
恢复先核对校验，再切换目录并保留原 Profile。重装系统或跨设备时按
[迁移手册](browser-migration.md) 使用官方同步或受支持的离线导入。登录状态依赖本机
密钥链和网站策略，现场重验。可选的现有 Chrome autoConnect 需要 Chrome 144+ 及授权。

APT 或下载中断时查看 `.runtime/logs/host-setup.log` 和 `.runtime/host/stage`，
处理网络或 dpkg 问题后运行 `bootstrap.sh --resume`。更新前先备份业务和 Profile。
切回旧代码后重新安装对应锁文件的运行时。卸载项目入口用
`bash deploy/ubuntu/uninstall.sh --apply`，主机 GDM 设置用已确认的对应登录选项调整。

## 验收

从实际桌面运行 `bash deploy/ubuntu/acceptance-desktop.sh`。手动打开本地测试页，
用 MCP 查到相同标签页，再由 MCP 打开新的本地测试页并现场确认可见。
验证任务接管、回到自动化、Chrome 重启后的测试登录、RDP 共享、系统重启和密钥链解锁。
记录用到的会话类型和主机，区分实际运行、静态配置和 UNKNOWN。

## 更新 Codex CLI

从项目目录运行 `bash deploy/ubuntu/update-codex.sh`。脚本查询官方稳定版，
校验安装包的 SHA-256 并检查 CLI 版本，再切换项目的 Codex 入口。
关闭并重新打开终端中的 Codex 或 **Ecommerce Codex** 即可使用更新后的版本。
项目部署会复用已经安装的 Codex。

实机软件及补充配置见 [Ubuntu 工作站安装记录](ubuntu-install-inventory.md)。

### Codex 与 Chrome 交互验收

修改启动器、认证环境、MCP 或浏览器配置后，从 GNOME 应用菜单实际打开
**Ecommerce Codex**，确认模型回复，然后让 Codex 在回环测试页依次打开页面、读取快照、
填写测试值、点击保存并重载回读。现场核对人工和 Codex 操作的是运营 Chrome 中同一个标签页。
遇到共享 Profile 已被 MCP 占用时，保留现有会话。可在同一桌面使用独立 Profile 运行
`python -m scripts.smoke --profile workstation-acceptance` 验证 MCP 交互，并单独记录
运营 Profile 的现场验收状态。

2026-12-02 在 Ubuntu Wayland 桌面使用 `workstation-acceptance` 实测通过打开页面、
快照、输入、点击、截图、重载回读、暂停恢复、MCP 重连及 Chrome 重启后的本地存储。
运营 Profile 已被另一条 MCP 会话占用，GNOME 启动的 Codex 对运营 Chrome 的同窗交互
仍待现场核对。自动化报告位于 Ubuntu 的 `.runtime/logs/mcp-smoke.json`。
