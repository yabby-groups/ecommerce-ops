# Ubuntu 工作站安装记录

2026-12-02 在 `ssh ubuntu` 核对，系统为 Ubuntu 26.04.1 LTS amd64。

| 组件 | 实机安装版本 |
| --- | --- |
| Ubuntu Desktop Minimal | 1.570.4 |
| GDM / GNOME Remote Desktop | 50.1-0ubuntu0.1 / 50.2-0ubuntu0.1 |
| GNOME Keyring / PAM 集成 | 50.0-1 |
| Google Chrome Stable | 158.0.8127.107-1 |
| Alacritty / xdg-terminal-exec | 0.16.1-2ubuntu1 / 0.14.0-1ubuntu0.1 |
| Noto CJK 字体 | 1:20240730+repack1-1build1 |
| IBus / 智能拼音 | 1.5.34~rc2-1ubuntu0.1 / 1.16.5-2 |
| 简体中文系统及 GNOME 语言包 | 1:26.04+20260818 |
| 项目 Python / Node.js | 3.14.4 / 24.23.0 |
| Codex CLI / Chrome DevTools MCP | 0.173.0 / 1.14.0 |
| Clash Verge Rev / T3 Code | 2.5.10 / 0.1.13 |

主机项目目录的 `.runtime/host/ubuntu-install-packages.txt` 保存从 APT 历史导出的安装与升级记录，含传递依赖。项目 Python 和 Node 依赖分别见 `uv.lock` 与 `package-lock.json`。

## 部署后的配置

- GDM 使用 Wayland。修复了 `/tmp/.X11-unix` 的属主和权限，恢复为 `root:root 1777`。
- 运营桌面登录时启动共享 Chrome、调度器和备份定时器。项目 Chrome 使用持久化 Profile。
- `ubuntu` 的 GNOME 输入源包括美式键盘和智能拼音，按 Super + 空格切换。已生成 `zh_CN.UTF-8`。
- Ubuntu 应用菜单有 **Ecommerce Codex**。它加载用户的 `~/.bashrc` 和 `~/.codex/config.toml`，通过 `--no-daemon` 启动。用户的 `~/.local/bin` 里有 `codex` 和 `codex-update`。
- 应用菜单中的 **Clash Verge** 和 **T3 Code (Beta)** 由各自官方 amd64 DEB 安装。已复核 SHA-256、APT 状态与菜单文件。代理订阅连通和 T3 Code 的模型请求待应用内验证。

| 安装包 | SHA-256 |
| --- | --- |
| [Clash Verge Rev 2.5.10](https://github.com/clash-verge-rev/clash-verge-rev/releases/tag/v2.5.10) | `add8564811ba4d2305da443288d23a26c5ed19674b676a0bb58b99ec4f7d13cf` |
| [T3 Code 0.1.13](https://github.com/pingdotgg/t3code/releases/tag/v0.1.13) | `630dfe9d041b42622d9e5d5b1138b3f1068136eb12af85ec34d491e33aeaa061` |

T3 Code 从 GNOME 菜单启动时通过用户级 `~/.local/share/applications/t3code.desktop` 加载交互式 Bash 和 `~/.bashrc`，让应用及其 Codex 子进程继承导出的 `MYNA_API_KEY`。修改启动配置后需完全退出 T3 Code，再从应用菜单重新打开。
