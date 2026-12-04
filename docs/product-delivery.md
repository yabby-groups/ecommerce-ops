# Product Delivery & Enterprise Onboarding V1.0

## 路径与验收状态

系统安装继续支持 Ubuntu Server 和 GNOME Desktop。现有 Chrome Profile、SQLite、项目 Skills、原生岗位与业务 CLI 继续使用。正式源码基线为 `main`。当前默认 Chrome 仍由既有部署启动。Desktop 的 `lib/native.sh` 和 Server 的系统服务仍启动 Broker/MCP 和旧调度器，健康检查与跨平台初始化仍引用这些入口。旧队列仅用于已绑定页面的只读观察，业务定时入口排除已归属旧队列的任务，日、周和按需运营使用独立的 systemd 单元。agent-browser 是 Ubuntu 集中验收候选路径，已锁定 0.45.0。

| 验收项 | 当前状态 |
| --- | --- |
| TOOL_READY | 部分验证。已有 Ubuntu 上 Chrome Profile、agent-browser、官方 Codex 执行组件、非交互模型及原生岗位证据。 |
| INTERACTIVE_READY | 待真人联合验收。检查时 GNOME 已锁定。 |
| BACKGROUND_READY | 部分验证。已有独立系统 timer 和真实模型持久化证据。正式检出已验证按需、空库休眠、暂停恢复和简报去重。timer 启用、重启补跑和续做待复验。 |
| ENTERPRISE_CONNECTED | UNKNOWN。待导入真实企业资料并确认目标。 |
| STORE_CONNECTED | UNKNOWN。已有两账号的有限只读取证，正式企业店铺仍待操作员确认接入。 |
| LIVE_OPERATIONS_VERIFIED | UNKNOWN。待真实业务成果及跟进证据。 |

历史证据及兼容性记录见 [生产收敛审计](production-v1-convergence.md)。源码已收敛到 `main`。正式浏览器切换仍以真人联合验收及部署验收为放行条件。企业和店铺接入可独立推进。待验项随实际接入或启用补证。

## 一次现场验收

1. 解锁 GNOME，从菜单打开 **Ecommerce Chrome** 和 **Ecommerce Codex**。核对项目根目录、启动认证、版本。保存 GNOME 启动及后台调用的模型与结果回执。
2. 从 Codex 调用 `.codex/agents/` 下的市场与外贸原生岗位。给各岗位唯一 Session 名、独立无敏感内容的测试页和适用的市场调研或外贸 Skill。可用已有 `tests/fixture.html`，以普通本地静态服务提供，给各页不同 URL 和记录标记。保留实际岗位、模型、Skill、任务目标及两份原生委派回执。
3. 操作员用同一 Chrome 窗口的第三个标签页进行可见操作。确认两岗位仅使用自己的页。在交接检查点暂停岗位并等在途操作结束，记录操作员接管时间和三页状态。恢复时重新核对标签、URL 和范围，完成剩余任务。
4. 各岗位关闭自己的临时页并退出 Session。核对操作员页保留。操作员在同一 Profile 写入非敏感测试标记，按部署方式重启 Chrome 后复核。Session、提示词和动作策略属于操作约束，共享 CDP 按可信操作员监督模式使用。
5. 如有授权店铺，操作员登录，核对平台、店铺 ID 和授权范围。Chrome 重启后再次核对身份和登录。缺少店铺独立记 UNKNOWN。
6. 以不接触外部平台的一次性简报核对按需记录、重复提交、暂停和恢复。操作员明确启用 timer 后，在维护窗口重启主机，核对开机启用、到期补跑、同周期去重和读取前一轮结果。记录时间、签收人、运行回执和实际退出状态。

模型按供应商支持配置。只有实际调用证据才记录不同模型，当前可沿用父会话模型。根据证据补填状态并记录待复核项。 [持续运营](continuous-operations.md)

## 2026-12-03 正式路径验证

Ubuntu 正式路径 `/home/ubuntu/ecommerce-ops-production` 检出执行版本 `3111872b70c0d4f6e76676d91b1b1273dcf8a5de`。原检出有未提交的修改，保留原目录和 Profile。首次下载 uv 归档停滞后，复用现有同版本工具与缓存继续安装。SQLite 初始化、数据库与备份完整性检查、28 项回归测试及菜单文件校验通过。桌面启动留待本地 GNOME 操作。

系统单元安装成功，日、周 timer 为 disabled。手动启动日服务返回 IDLE。暂停后按需服务返回 PAUSED。恢复后按需服务实际调用 Codex 0.173.0，约 59 秒写出 `.runtime/operations/on-demand.HYJEdRRL/result.md`，确认读取 daily-operations。重复运行返回 ALREADY_COMPLETED。该简报仅用于技术验证。新主机冷下载、现场桌面、实际重启补跑和全量升级回滚仍待验证。
