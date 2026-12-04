---
name: browser-manager
description: 启动、复用、接管或恢复共用 Chrome。
---

**适用与输入** Profile、店铺、任务、标签页。

**执行** 执行 browser status 或 start，调用 list_pages 并选取正确 pageId。接管时执行 pause，恢复时 resume 并重取快照。端口变化按 RECOVERY.md 重开 Codex。

**工具** CLI、官方 MCP。

**权限** 遵循 AGENTS.md 和 workflows/permissions.md。只操作项目运行环境。

**验证与接管** 实例归属、登录或页面冲突时交人工。用可回查证据记录结果或缺口。

**输出与经验** Profile、店铺、标签页和任务检查点。保存在项目本地，记录来源、时间与复核条件。

**Ubuntu 生产模式** Ubuntu Desktop 从当前本地图形会话运行 deploy/ubuntu/start.sh，使用项目 Profile。通过队列 handoff 等待在途 MCP 完成，再用本地或经授权的活动桌面共享操作同一窗口。恢复前验证登录和页面，并执行 release 和 continue。

Codex 检查当前部署和浏览器归属，直接启动或重新连接项目实例，再确认实际窗口和页面。登录及身份验证由人完成。
