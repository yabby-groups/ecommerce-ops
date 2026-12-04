---
name: system-init
description: 初始化、升级或迁移项目环境。
---

**适用与输入** 仓库根目录、系统、是否允许启动可见 Chrome。

**执行** 运行 prompts/INIT.md 对应 bootstrap 命令。读取 .runtime/logs/init.json，配置生成后检查 /mcp，调用 list_pages 和本地测试页。升级前保存业务备份。

**工具** 本地运行时和官方 MCP。

**权限** 遵循 AGENTS.md 和 workflows/permissions.md。只操作项目运行环境。

**验证与接管** 系统缺件、信任、权限或 GUI 受阻时保留阶段，交人工处理。用可回查证据记录结果或缺口。

**输出与经验** 逐阶段状态、版本、证据和恢复命令。保存在项目本地，记录来源、时间与复核条件。

**Ubuntu 生产模式** 生产 Ubuntu 26.04 LTS amd64 从 deploy/ubuntu/setup.sh --plan 开始，按批准的 Desktop 或 Server 模式应用。Desktop 复用当前本地图形会话，WAITING_FOR_DESKTOP 时在活动图形会话内恢复。两种模式共用锁定运行时。

由 Codex 实际执行技术步骤，命令与日志供内部核对。缺少活动桌面时，请人登录图形桌面，再由该图形会话中的 Codex 继续当前阶段。尚无 Codex 的设备由交付方准备。
