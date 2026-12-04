# ecommerce-ops

[《从 AI Agent 到企业数字员工》产品与实践指南](docs/index.md) · [本地文档站和 PDF 构建](docs/reference/maintenance.md)

ecommerce-ops 从正式分支 `main` 开展企业运营，默认进入运营模式。Codex 原生岗位和项目级 Skills 用于执行真实业务任务。项目定位与工作边界见 [项目根本目标](MISSION.md) 和 [Agent 工作规则](AGENTS.md)。Ubuntu 联合验收使用 agent-browser 0.45.0 和现有可见 Chrome。既有 Chrome DevTools MCP 入口保留到联合验收通过。Python CLI 管理本地环境、浏览器和 SQLite，SQLite 快照用于跨电脑迁移。

## 企业首次使用

在 Ubuntu 应用菜单打开 **Ecommerce Codex**，用自然语言介绍企业及当前经营目标。可以直接提供已有资料的本地路径。日常可说「今天有哪些工作」「继续昨天的任务」「帮我找客户」「查看待审批事项」或「复盘本周」。 [企业首次使用](docs/enterprise-first-use.md)

[产品交付状态与现场验收](docs/product-delivery.md) · [持续运营手册](docs/continuous-operations.md)

## 通用平台初始化

先安装并登录 Codex，取得仓库，向 Codex 粘贴 [初始化提示](prompts/INIT.md)。macOS 与 Ubuntu 使用 `sh scripts/bootstrap.sh init`，Windows 使用 `./scripts/bootstrap.ps1 init`。引导器使用已安装的 Python 3.9+。运行时使用锁定的 CPython 和 Node LTS。Linux GUI 需要图形会话及 Google Chrome Stable。Google Chrome 的 Linux arm64、需要额外系统库的环境及缺少可用桌面会话的环境应现场核对上游支持。macOS arm64 已实测。其余架构和 Windows 原生路径等待实机验证。

初始化报告位于 `.runtime/logs/init.json` 和 `.runtime/logs/init.md`。信任项目后打开新的 Codex 会话，检查 `/mcp` 并调用 `list_pages` 验证项目 MCP。保持正常 Codex 安全设置。按 [验收步骤](docs/acceptance.md) 记录实际人机操作。

## CLI

从根目录运行 `.venv/bin/python -m ecommerce_ops <命令>`，Windows Python 路径为 `.venv/Scripts/python.exe`。

- `init`、`doctor`、`status`、`upgrade`、`rollback-config`
- `browser start|status|pause|resume|stop|restart`，可附加 `--profile <名称>`。默认服务器连接 default。需要另一个 Profile 时在该服务器的项目环境配置中设置 `ECOMMERCE_OPS_PROFILE` 并重新加载。
- `store list`，`task list`，`task resume <ID>`
- `backup <文件.sqlite3>`、`export <文件.sqlite3>`、`restore <文件.sqlite3> --confirm replace-business-data`、`import <文件.sqlite3> --confirm replace-business-data`
- `clean`，`reset environment --confirm environment`，`reset business --confirm business`

备份将业务库写入 `.runtime/backups/`。迁移时另外复制授权的业务素材或报告，新机重新安装本地运行时并由人工登录。清理缓存和环境重置宜在安装任务结束后执行。恢复与升级见 [恢复提示](prompts/RECOVERY.md) 和 [升级提示](prompts/UPGRADE.md)。

从 [平台模板](platforms/README.md) 接入首个真实店铺。先取得可验证的店铺身份和只读快照，再使用 [运营流程](workflows/operations.md) 与 [权限规则](workflows/permissions.md)。

项目已记录 [本机验收结果](docs/local-validation.md)。`store register`、`task add` 和 `task bind` 可登记店铺、任务和 Chrome CDP 标签页标识。使用各子命令的 `--help` 查看参数。

## Ubuntu 专用生产主机

普通 macOS、Windows 和 Ubuntu 环境继续使用项目 bootstrap。Ubuntu 26.04 LTS amd64 可用 `bash deploy/ubuntu/setup.sh --plan` 查看自动识别及变更，再运行 `bash deploy/ubuntu/setup.sh`。Desktop 采用当前可见用户桌面，Server 采用随开机启动的虚拟桌面。 [部署入口](docs/ubuntu-deployment.md)

[部署](docs/ubuntu-deployment.md) · [运维](docs/ubuntu-operations.md) · [故障恢复](docs/ubuntu-troubleshooting.md) · [验收](docs/ubuntu-acceptance.md)

## 全渠道业务运营

执行 `python -m ecommerce_ops business catalog` 查平台目录，`business plan` 选择当前任务的指南。项目支持本地商品主档、刊登草稿、CRM、版本化报价、利润测算和按操作记录的能力证据。15 条业务工作流使用原队列执行单页只读观察。接入、样例命令和业务数据格式见 [全渠道业务运营](docs/business-operations.md)，本轮验证见 [业务验收](docs/business-acceptance.md)。

## 浏览器资料迁移

使用 `python -m ecommerce_ops browser discover` 查看本机项目 Chrome，使用
`browser migrate plan` 规划 macOS、Windows 或 Ubuntu 来源。支持 Chrome 官方账号同步、
离线收藏夹和标签页清单导入，以及经授权的本机 Chrome 接入。
Ubuntu 安装可选择 `--migration-plan SOURCE MODE`。[浏览器迁移手册](docs/browser-migration.md)

### Ubuntu Server 转 GNOME 工作站

在 Ubuntu 26.04 LTS amd64 上用有 sudo 权限的普通运营用户运行，Codex 可由部署入口安装。

```bash
git clone --branch main git@github.com:yabby-groups/ecommerce-ops.git
cd ecommerce-ops
bash deploy/ubuntu/bootstrap.sh --dry-run
bash deploy/ubuntu/bootstrap.sh
bash deploy/ubuntu/doctor.sh --json
```

运行 `bash deploy/ubuntu/bootstrap.sh --help` 查看恢复、自动登录及远程桌面选项。
使用 [GNOME 工作站部署与恢复手册](docs/ubuntu-workstation.md) 完成首次图形登录和同一窗口验收。

Business Operations V1 的企业资料、九个原生岗位及日常运行方式见 [业务运行手册](docs/business-operations-v1.md)，业务 Skill 证据见 [Skill 审计](docs/skill-audit-v1.md)。

### 持续运营

用自然语言补充企业资料和经营目标，查看今日计划、继续上次任务或复盘本周。Ubuntu 可以启用持久化本地运营排程，简报可作为临时补充。 [使用与现场验收](docs/continuous-operations.md)
