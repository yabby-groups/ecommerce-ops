# 企业首次使用

从仓库的 `main` 初始化或升级。部署入口和现场状态见 [交付说明](product-delivery.md)。

在 GNOME 应用菜单打开 **Ecommerce Codex**。也可从项目根目录启动自己的 Codex 会话。用自然语言介绍企业、业务和现在需要完成的工作。例如「我们生产包装设备，做国内电商和日本外贸。先从现有产品目录里挑适合开发日本客户的机型。」

1. 提供已有 Excel、CSV、PDF、Word 或图片的位置。Codex 使用现有工具读取，按需把企业信息、经营目标、来源和权限记入 `workspace/company.md`，引用 SQLite 中已有的商品、店铺和 CRM 记录。运营人员核对影响本次决策的数据缺项。
2. 确认首项经营目标、期限和执行范围。需要平台资料时打开 **Ecommerce Chrome**，由操作员登录或授权，随后让 Codex 核对店铺身份。企业可从已有资料整理、市场研究或内容草稿开始。
3. 审阅第一项真实工作及待人工事项。需要长期跟进时确认节奏和授权范围，再由操作员启用定期工作。缺少业务数据或目标时可随时回到接入步骤。

日常可以说「开始正常运营」「继续昨天没完成的工作」「帮我研究商品」「帮我分析店铺」「帮我准备推广内容」「总结今天的工作」或「复盘本周运营结果」。在 **Ecommerce Status** 看排程状态，通过 **Ecommerce Pause** 和 **Ecommerce Resume** 暂停或恢复已启用的自动运营。**Ecommerce Results** 用文件管理器打开成果目录。

| 内容 | 保存位置 |
| --- | --- |
| 今日报告、店铺诊断、市场和商品研究、内容草稿 | `workspace/reports/` |
| 商品文件、规格和图片 | `workspace/products/`、`workspace/assets/` |
| 客户候选、CRM 跟进、报价草稿 | SQLite 现有业务入口，交付文件放 `workspace/reports/` |
| 待人工事项和继续处理的任务 | `workspace/tasks/` 或相关后台回执 |
| 企业知识和实证经验 | `workspace/company.md`、`workspace/knowledge/` |
| 后台历史与模型运行回执 | `.runtime/operations/<轮次>/` |

草稿和报告按用途使用 Markdown、CSV、Excel、PDF 或 Word。企业原件、回执、店铺资料及工作区都留在本地。外部商业操作遵循项目的授权规则。 [权限](https://github.com/yabby-groups/ecommerce-ops/blob/main/workflows/permissions.md)
