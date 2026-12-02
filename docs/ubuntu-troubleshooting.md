# Ubuntu 故障恢复

| 情况 | 检查与修复 |
| --- | --- |
| APT、DNS、磁盘及权限错误 | 检查 .runtime/logs/host-setup.log 与 .runtime/host/stage，修复后用 setup.sh --resume |
| X11 或 VNC 启动失败 | 核对 :19、5919、密码文件权限和桌面日志 |
| SSH 隧道断开 | 重建隧道并连接原 Viewer 地址 |
| Chrome 崩溃或端口改变 | 查看服务、实例归属和日志。新 MCP 会话读取当前调试端口 |
| Codex 或店铺认证失效 | 查看检查点，人工接管并完成认证，再核对任务 |
| SQLite 锁、超时、断电、进程退出 | 查看任务历史及证据。中断项为 UNKNOWN，核对后恢复 |
| systemd 触发重启限制 | 查看 journalctl -u ecommerce-desktop -u ecommerce-browser -u ecommerce-scheduler，修复后执行 systemctl reset-failed，再运行 start.sh |

对外报告仅引用服务状态、错误类型和最少复现场景。任务日志可能含私有运营信息。

Ubuntu Server 安装 GNOME、登录恢复及共享 Profile 快照见 [GNOME 工作站手册](ubuntu-workstation.md)。
