# 自然语言操作验收

2026 年 12 月 4 日。当前 Codex 会话收到本轮验收需求后实际调用工具。业务操作使用从 `27ffb0c` 导出的独立 macOS arm64 副本，独立数据库和 Chrome Profile。文档使用当前检出与构建工具自己的浏览器配置。本轮未另起十二个 Codex 会话，也未更改生产排程、业务库或账号。

| 用户请求 | 实际调用和结果 | 人工及授权 |
| --- | --- | --- |
| 检查当前环境 | `ecommerce_ops status` 与 `doctor` 读取环境、SQLite、Chrome 及项目 MCP 状态。环境、数据库、Chrome 安装检查通过 | 无业务人工 |
| 初始化项目 | `sh scripts/bootstrap.sh init --no-browser` 安装锁定的 Python 3.14.2 和依赖，生成数据库与初始化回执。项目 MCP 信任、实时调用与共享窗口验收仍缺证据 | 独立副本未授权项目 MCP |
| 打开运营浏览器 | `browser start` 启动独立默认 Profile，`browser status` 返回 Chrome 158 和回环端口，CDP 枚举到测试页 | 启动 Chrome 需要沙盒授权。未接入店铺 |
| 检查后台任务状态 | 调用现有 `operations-cycle.sh daily`。当前 macOS 缺少 Ubuntu 的 `flock` 与 systemd，脚本返回 75，输出中的 BUSY 在本机由依赖缺失造成 | Ubuntu timer 状态待实机读取 |
| 暂停后台运营 | 在独立副本写入项目已有的暂停标记并读回存在 | 标记验证通过，Ubuntu 实际派发待验 |
| 恢复后台运营 | 移除同一标记并读回已消失 | 标记验证通过，Ubuntu 实际补跑待验 |
| 完成一项公开市场研究 | 下载英国 ONS DRSI 的 J4MC CSV，复算 2026 年 7 至 10 月线上零售占比并保存报告。10 月 29.3%，环比增加 0.7 个百分点 | 无账号与外部写入 |
| 查看实际成果 | 重新打开已生成的 `workspace/reports/uk-online-retail.md`，核对来源、数据、观察周期与限度 | 无 |
| 备份测试业务资料 | 执行 `ecommerce_ops backup`、`ecommerce_ops.host backup` 和 `verify-backup`。SQLite 完整性、外键及归档校验通过。归档包含调研与经验 | 无 |
| 构建并打开文档 | 运行 MkDocs、现有 PDF 导出与校验工具，校验 56 章及 PDF 目录和页码。通过系统打开入口打开手册和白皮书 | 无头 Chrome 和系统打开动作使用沙盒授权 |
| 诊断运行问题 | 首次构建 HTML 成功，Chrome 在沙盒内启动失败。授权后直接重跑现有导出工具并校验 PDF。Doctor 同时记录独立副本的 MCP 信任缺口 | 无需用户运行命令 |
| 检查项目更新 | `git ls-remote github refs/heads/main` 对照本轮开始时 HEAD，两者均为 `27ffb0c` | 无 |

市场结果只反映英国零售总体线上比例。 [ONS 数据源](https://www.ons.gov.uk/generator?format=csv&uri=/businessindustryandtrade/retailindustry/timeseries/j4mc/drsi)

Ubuntu systemd 启停、到期补跑、Desktop 和 Server 入口联合验收，以及当前会话 MCP 共享页面仍需目标环境。账号登录、强认证、管理员授权与覆盖恢复确认需要对应人员参与。实际供应商切换和企业业务写入受本轮测试范围限制。 [现有交付验收](../product-delivery.md)
