# 本机验收 · 2026-12-02

| 检查 | 状态 | 证据 |
| --- | --- | --- |
| macOS arm64 环境 | PASS | CPython 3.14.2、Node 24.23.0、uv 0.9.16、MCP 1.14.0 |
| 本地初始化和锁文件 | PASS | 两次 uv sync 共用本机环境，项目 npm 使用锁文件 |
| 可见 Chrome Stable | PASS | Chrome 158.0.8127.91，已核对 PID、Profile、动态回环端口 |
| 官方 MCP 浏览器操作 | PASS | 本地页面打开、输入、点击、快照、导航、截图、多标签页 |
| 暂停和恢复 | PASS | 暂停期间工具调用被拒绝，恢复后可取快照 |
| 重连和会话持久化 | PASS | MCP 退出后复用浏览器，换端口拒绝旧连接，重启 Chrome 后读回本地样例 |
| 项目级 MCP 加载 | PASS | Codex 0.172.0 新临时会话通过项目配置成功调用 list_pages |
| 隔离和含空格中文路径 | PASS | 第二份项目独立安装，Chrome 端口、Profile 和数据库独立，停止后原实例仍运行 |
| 自动测试 | PASS | macOS arm64 运行 8 项测试 |
| 全局配置变更前后摘要 | UNKNOWN | 项目实现只主动写入项目路径，未采集完整的运行前摘要 |
| 项目整体移动后重建 | UNKNOWN | 完成不同路径下的重新安装，未执行带原数据的移动测试 |
| 人工与 Codex 同标签页 | UNKNOWN | 尚待真人键入、观察回写和退出后继续操作 |
| 店铺登录、授权写入及业务指标 | UNKNOWN | 无已接入店铺 |
| Ubuntu、Windows、其他架构 | UNKNOWN | 已配置 GitHub Actions 矩阵，当前尚无运行记录和实机环境 |

本地证据位于 .runtime/logs/init.json、mcp-smoke.json、codex-live.jsonl 和 .runtime/temp/mcp-test.png。macOS 当前托管沙盒禁止读取进程列表，浏览器验证使用了经审批的项目命令。初始化需要可用 Python 引导器。Chrome 缺失时报告阻塞。浏览器暂停由进程锁强制，业务授权和页面冲突识别依赖操作流程。
