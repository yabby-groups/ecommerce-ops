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

## V1.0 运营备份与回滚

从项目根目录运行 `.venv/bin/python -m ecommerce_ops backup pre-upgrade.sqlite3` 保存 SQLite。另将 workspace 和需要保留的 `.runtime/operations` 回执复制到企业控制的备份目录。浏览器资料按迁移手册保存，并在复制前关闭同一 Profile 的 Chrome。备份应存放在受控位置，恢复前核对范围、时间、文件可读性和业务库完整性。

记录升级前 Git SHA。已有兼容检出可运行 `bash deploy/ubuntu/upgrade.sh --apply <已经审阅的本地提交>`。升级排空运营轮次并保存数据库备份，结束后保持暂停。回滚前另存当前数据，在恢复旧库或旧 Profile 前核对版本兼容性和新增数据。恢复 SQLite 使用现有 `restore` 命令，在明确确认替换范围后执行。恢复后用当前检出的部署手册核对服务指向、备份及排程状态。 [持续运营](continuous-operations.md)
