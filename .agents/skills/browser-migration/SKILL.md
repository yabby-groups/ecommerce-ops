---
name: browser-migration
description: 在 macOS、Windows 或 Ubuntu 上确认运营 Chrome，并用官方连接、账号同步或离线导入迁移已选浏览器资料。
---

从 [迁移提示词](../../../prompts/MIGRATE_BROWSER.md) 开始，按 [迁移手册](../../../docs/browser-migration.md) 执行用户选择的模式。

- 核对来源、目标和 Chrome 的 Profile Path。使用 browser-manager 的接管机制排空在途调用，按 system-doctor 核对恢复后的 MCP。
- Attach 向用户说明整实例调试授权的范围。仅用官方授权弹窗和指定标签页。实际连接以 `list_pages` 返回批准的页面为准。
- Sync 由人工在项目 Chrome 界面选择同步类别。账号登录、密码管理与二次验证交人工。
- Import 先预览、确认目标和指纹，再通过 Chrome 导入增量 HTML。重新预览核对缺项。用独立批次文件夹恢复。
- 仅处理用户挑选的运营资料。迁移输入和业务备份排除浏览器凭据、完整 Profile 和系统凭据。
- 用实际后台页面逐店核对会话和权限。记录 `UNKNOWN` 或 `WAITING_FOR_HUMAN` 及后续动作，只保存非敏感证据。

Codex 执行计划、导入与验证。用户确认资料范围，并在官方界面完成要求的认证或授权。
