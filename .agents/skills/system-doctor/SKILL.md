---
name: system-doctor
description: 诊断依赖、迁移、浏览器和 MCP。
---

**适用与输入** 初始化报告、当前会话工具、故障动作。

**执行** 运行 doctor，核对 CLI 配置解析，再在当前 Codex 调用 list_pages。用独立烟测复现工具故障。回填 docs/acceptance.md 验收项。

**工具** 项目 CLI 和官方 MCP。

**权限** 遵循 AGENTS.md 和 workflows/permissions.md。只操作项目运行环境。

**验证与接管** 无法读取浏览器归属或当前会话无 MCP 时停止页面操作。用可回查证据记录结果或缺口。

**输出与经验** 状态、证据、阻塞层及恢复入口。保存在项目本地，记录来源、时间与复核条件。

**Ubuntu 生产模式** Ubuntu 生产主机运行 bash deploy/ubuntu/doctor.sh。检查实际 MCP list_pages、项目路径、任务与接管。Desktop 另核对当前图形会话、D-Bus、远程共享和电源策略。用 acceptance-desktop.sh 分别记录 Wayland 和 X11，人工与开机测试按部署手册记录。

接到故障描述后直接读取状态和日志，验证可复现的症状并完成允许的恢复。面向用户报告影响、实测结果和需要确认的事项。
