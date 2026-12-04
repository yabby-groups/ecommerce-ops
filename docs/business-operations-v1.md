# Business Operations V1

## 运营工作台

先明确本次业务决策，再填企业资料与任务模板。用 `python -m ecommerce_ops business plan WORKFLOW PLATFORM` 获取已有流程。店铺、商品、客户、报价和跟进去已有 SQLite 业务入口查询和记录。素材与原始作业结果存入本地工作区。 [业务入口](business-operations.md) · [企业资料模板](https://github.com/yabby-groups/ecommerce-ops/blob/main/knowledge/templates/company.md) · [任务记录模板](https://github.com/yabby-groups/ecommerce-ops/blob/main/knowledge/templates/task.md)

每日按店铺授权和到期事项检查商品、库存、客户、询盘、重点竞品、内容计划及审批。记录来源、观测时间、负责人和处理期限。按异常和截止时间排序，无任务或无新增资料时允许跳过。每周同口径复核经营表现、商品、市场变化、客户开发、商机、内容及遗留问题，给出下周负责人、复核时间和指标。Ubuntu 后台定时入口用于本地读取和草稿。持续运营与现场验收见 [运营手册](continuous-operations.md)。

## 协作和验收

从可信项目根目录启动 Codex，使用 .codex/agents 中的九个原生岗位。以委派回执、角色名、实际模型、Skill、Session 及成果验收。岗位默认继承父模型，按任务配置 low 或 medium 推理强度。需要不同模型时，先核对目标供应商可用模型，再给岗位 TOML 配置官方 `model` 字段。 [Codex 原生岗位](https://developers.openai.com/codex/subagents)

| 流程 | 岗位交接 | 审核成果 |
| --- | --- | --- |
| A 商品市场机会 | 市场调研 → 数据分析 → 电商运营 → 内容营销 → 运营主管 | 公开样本与复算、差异验证、SKU 或选购内容稿 |
| B 外贸客户开发 | 外贸运营 → 客户开发 → 客服与销售跟进 → 运营审核 | 厂商角色、官网证据、联系政策、CRM 候选及跟进 |
| C 店铺经营优化 | 电商运营 → 数据分析 → 运营审核 | 店铺身份、商品和经营证据、竞品差异、优化稿及基于真实成本的利润 |

A 可先从公开资料形成市场决策，B 可先交企业审核的本地名单。C 缺授权店铺时可以交公开商品页优化草稿，经营分析和单位利润按缺项记录。按目标平台单独核对实际读写权限。每次任务保存耗时、实际模型用量、人工参与和同任务人工基线，缺测写 UNKNOWN。 [权限规则](https://github.com/yabby-groups/ecommerce-ops/blob/main/workflows/permissions.md)

## Ubuntu 人工联合验收

1. 解锁目标 GNOME，在现有项目环境恢复 Codex 认证，从可信试点目录启动。用企业当前的已授权任务调用两个岗位，记录岗位、返回结果及实际模型。
2. 岗位各用唯一 agent-browser Session 创建并读取自己的标签页。人工同时在同一个 Chrome 使用另一个标签页。同屏确认后按项目 handoff/恢复流程验证接管。
3. 选一个已授权店铺，人工确认后台身份和登录。排空在途任务，以现有服务重启 Chrome，再访问同一后台验证登录和身份。只保存脱敏结论。

2026-12-03 实查 GNOME Wayland 活动且锁定，Ubuntu Codex 报告 `Not logged in`。本机 CLI 认证刷新返回 403，并在初始化时遇到权限错误。原生岗位联调及人工共享、店铺重启后登录维持待验，成熟工具分支继续保留。共享 CDP 与 Action Policy 限制见 [Ubuntu 运营试点](mature-browser-pilot.md)。
