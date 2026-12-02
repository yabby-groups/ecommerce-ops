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
