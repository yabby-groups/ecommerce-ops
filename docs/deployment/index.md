# 第七部分　安装与技术手册

本篇供 Codex 和授权维护人员执行与核对。经营人员可以直接交代安装、维护或数据任务。 [执行入口索引](../reference/codex-operations.md)

## 44 系统要求与支持平台

| 环境 | 安装入口 | 证据范围 |
| --- | --- | --- |
| Ubuntu 26.04 LTS amd64 Server | `deploy/ubuntu/setup-server.sh` | 有专用部署实现。干净 Server 安装、重启后整套运营验收仍需目标主机记录 |
| Ubuntu 26.04 LTS amd64 Desktop | `deploy/ubuntu/setup-desktop.sh` 或 GNOME 工作站 bootstrap | 有既有 GNOME 主机运行记录，当前检出的完整发布验收见第 56 章 |
| macOS | `scripts/bootstrap.sh` | arm64 有实机初始化、本地 Chrome/MCP 和恢复验证 |
| Windows | `scripts/bootstrap.ps1` | 有代码和自动测试，Windows 原生 Chrome、人工接管及部署待实机确认 |

从仓库根目录执行命令。专用 Ubuntu 路径需要普通运营账号及授权的 sudo 操作。跨平台引导需要 Python 3.9+，使用可见浏览器时需要系统 Chrome 和活动图形会话。Ubuntu 的 Google Chrome Stable Linux 安装路径目标是 amd64，其他架构须核对上游浏览器支持。部署后的版本以实际主机、安装日志及项目锁文件为准。 [通用环境验收](../local-validation.md) · [Ubuntu 装机记录](../ubuntu-install-inventory.md)

## 45 Ubuntu Server 安装

```bash
bash deploy/ubuntu/setup-server.sh --plan
bash deploy/ubuntu/setup-server.sh
bash deploy/ubuntu/agent.sh login
bash deploy/ubuntu/setup-server.sh --check
```

先核对路径、模式与系统变更，再在交互安装中批准必要的软件包和服务。Server 部署使用持久化虚拟 X11 桌面，Chrome 由普通运营用户拥有，VNC 监听回环。接管时通过 SSH 本地转发，以 TigerVNC Viewer 打开既有桌面。以下示例将 `operator@SERVER` 换成实际账号和主机。

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5919:127.0.0.1:5919 operator@SERVER
```

Viewer 使用 `127.0.0.1::5919` 和安装时设置的 VNC 密码。服务状态、开机无本地会话启动和真实重启恢复分别验收。需要后台业务运营时按第 51 章安装并启用相应服务。 [Server 部署详解](../ubuntu-server-deployment.md) · [Ubuntu 验收](../ubuntu-acceptance.md)

## 46 Ubuntu Desktop 安装

在本机 GNOME 中以运营用户登录。已有桌面可通过以下入口部署。

```bash
bash deploy/ubuntu/setup-desktop.sh --plan
bash deploy/ubuntu/setup-desktop.sh
bash deploy/ubuntu/setup-desktop.sh --check
bash deploy/ubuntu/doctor.sh --json
```

需要从 Server 转为 GNOME 工作站，先按原模式停止任务和服务，再用下列入口配置。根据预览核对桌面软件、菜单、会话启动与电源等变更。自动登录和远程桌面共享由操作者选用。

```bash
bash deploy/ubuntu/bootstrap.sh --dry-run
bash deploy/ubuntu/bootstrap.sh
```

从 SSH 安装遇到 `WAITING_FOR_DESKTOP` 时，在真实图形会话的终端运行 `bash deploy/ubuntu/setup-desktop.sh --resume`。从菜单启动 **Ecommerce Chrome** 和 **Ecommerce Codex**。验收需实际看到运营窗口并核对项目路径、账号状态以及人工和 Agent 操作的是同一浏览器。 [Desktop 部署](../ubuntu-desktop-deployment.md) · [GNOME 工作站](../ubuntu-workstation.md)

```mermaid
flowchart TB
    subgraph Server["Server 生产部署"]
        S1["系统服务 · 持久虚拟 X11"] --> S2["普通运营用户的 Chrome"]
        S3["SSH 隧道内 VNC"] --> S1
    end
    subgraph Desktop["Desktop 生产部署"]
        D1["已登录的 GNOME 桌面"] --> D2["临时 systemd 用户服务与可见 Chrome"]
        D3["本机或经授权的现有桌面共享"] --> D1
    end
    S2 --> Common["运营 Profile、项目 MCP 和单页观察队列"]
    D2 --> Common
    Timer["可选系统 timers"] --> Local["SQLite、本地运营输入与回执"]
```

*当前部署结构。Server 和 Desktop 是可选模式。二者在同一 checkout 切换时复用项目 Profile。系统业务 timers 独立于图形会话和 Chrome。*

## 47 macOS 和 Windows 使用方式

先安装并登录 Codex，取得仓库，在项目根目录初始化。macOS 使用终端，Windows 使用 PowerShell。

```bash
sh scripts/bootstrap.sh init
```

```powershell
./scripts/bootstrap.ps1 init
```

引导结束先查 `.runtime/logs/init.json`，再在信任该项目的新 Codex 会话用 `/mcp` 查看项目 MCP，调用 `list_pages` 对照实际 Chrome 的标签页。图形界面尚未就绪时，可追加 `--no-browser` 先装依赖。后续 Linux/macOS CLI 的 Python 路径是 `.venv/bin/python`，Windows 为 `.venv/Scripts/python.exe`。专用 Ubuntu 的 systemd 配置适用于 Ubuntu 部署。 [通用工具验收](../acceptance.md)

## 48 Codex 与模型供应商配置

Ubuntu 提供两种上下文。项目脚本 `bash deploy/ubuntu/agent.sh login` 使用项目自己的 Codex 认证目录。GNOME 的 **Ecommerce Codex** 和业务后台使用运营用户的 Bash 启动环境和用户 Codex 配置。配置第三方供应商时，在该用户的 `~/.codex/config.toml` 检查 `model`、`model_provider` 和对应供应商定义的 `env_key`，按现有安全方式在运营用户环境提供认证。测试时分别从实际的菜单和后台执行入口发起受控请求，记录真实模型和运行结果。 [工作站配置](../ubuntu-workstation.md) · [后台环境说明](../continuous-operations.md)

```mermaid
flowchart LR
    Provider["供应商和可用模型 · 运营用户配置"] --> Parent["父会话模型"]
    Parent --> Analyst["数据分析 · low"]
    Parent --> Trade["外贸运营 · medium"]
    Parent --> Review["运营审核 · medium"]
    Parent --> Logs["运行回执 · 实际模型、用量、结果"]
    Opt["独立模型配置 · 按供应商可用性评估"] -. 运行验证 .-> Logs
```

*配置图。实线表示默认模型继承关系和回执记录，虚线表示按需验收的独立模型配置。low 和 medium 是推理强度示例。*

供应商认证应留在实际运营环境。业务记录和截图只保留非敏感状态及必要计量。记录累计输入、缓存、输出和实际耗时。如需费用分析，还需要对应的计费价格、缓存和工具费率、币种及账单依据。项目当前岗位继承父模型。 [生产运行数据](../production-v1-convergence.md)

## 49 Chrome 和 agent-browser 配置

部署现有入口用项目 Chrome 和 Chrome DevTools MCP。macOS、Windows 的诊断使用 `python -m ecommerce_ops browser status`，其中 `python` 指第 47 章的项目 Python。Ubuntu 联合验收的候选入口从项目锁文件安装 agent-browser 0.45.0。已部署主机可运行 `bash deploy/ubuntu/install-agent-browser.sh` 补装。

以下示例由根目录连接到已核对的运营 Chrome。先读 core，打开独立测试页，读取并收尾。使用公开测试页演示标签页操作。

```bash
bash deploy/ubuntu/agent-browser.sh docs-check skills get core
bash deploy/ubuntu/agent-browser.sh docs-check tab new https://example.com/
bash deploy/ubuntu/agent-browser.sh docs-check snapshot
bash deploy/ubuntu/agent-browser.sh docs-check tab close
bash deploy/ubuntu/agent-browser.sh docs-check close
```

入口会核查本机调试端点，使用固定标签页、独立 Session 和只读动作策略。旧队列需要先进入人工接管并排空，关闭或退出时只处理自己的测试页。具体候选放行和页丢失复查按 [Ubuntu 浏览器试点](../mature-browser-pilot.md) 执行。

## 50 浏览器资料迁移

先核对来源与目标 `chrome://version` 中的 Profile Path，并完成任务接管。离线迁移适用于筛选书签和标签页，官方同步适用于操作者确认的资料类别，已有本机 Chrome 的 Attach 需要操作者从官方界面授权。离线示例生成计划与导入预览。

```bash
.venv/bin/python -m ecommerce_ops browser migrate plan --source macos --mode import
.venv/bin/python -m ecommerce_ops browser migrate import --bookmarks ops.html
```

将获准导入的文件放在 `.runtime/browser/imports/`，预览后用相同命令加 `--confirm PREVIEW_SHA256` 生成可人工导入的增量文件。操作者复核并在 Chrome 中导入。跨设备重新认证与验证实际店铺身份。个人认证、密码和验证码在官方界面由人工操作。恢复前核对实际页面和权限，未观察到的登录状态记 UNKNOWN。 [迁移、预览、验证与撤回](../browser-migration.md)

## 51 后台自动运营配置

安装运营单元和启用 timer 是两步。操作员决定何时启用自动执行。首次可只启动按需服务，检查实际回执。

```bash
bash deploy/ubuntu/install-operations.sh --apply
sudo systemctl start ecommerce-operations@on-demand.service
sudo systemctl enable --now ecommerce-operations-daily.timer ecommerce-operations-weekly.timer
systemctl list-timers 'ecommerce-operations-*'
journalctl -u 'ecommerce-operations@*'
```

日入口每小时查一次任务，周入口默认主机本地周一 10:00。任一入口优先选一条符合范围且到期的 L0/L1 SQLite 任务，旧队列任务由旧队列持有。其后才按规则查看公司资料、跟进、周指标或补充简报。无有效输入时可以返回 `IDLE`，无需模型。调度单元的持久补跑设置需在目标机重启后实测。

简报可放 `workspace/tasks/operations-on-demand.md`。运营任务等人工时，办理后用 `.venv/bin/python -m ecommerce_ops task resume TASK_ID` 恢复这条后台任务。暂停新轮次用 `.runtime/operations/paused`，在途轮次自然结束。**Ecommerce Pause** 还会请求旧队列接管。若只需要停止定时触发，使用 `sudo systemctl disable --now ecommerce-operations-daily.timer ecommerce-operations-weekly.timer`。恢复排程前确认哪些 timer 原本启用。 [持续运营配置与回执协议](../continuous-operations.md)

## 52 数据备份、恢复和迁移

先确认要保存的范围。仅带业务库时使用项目 SQLite 快照。跨文件恢复还需要保存 `workspace`、知识、本地适配器，以及仍被任务检查点引用的运行回执和成果。

```bash
.venv/bin/python -m ecommerce_ops backup business-archive.sqlite3
.venv/bin/python -m ecommerce_ops.host backup
.venv/bin/python -m ecommerce_ops.host verify-backup .runtime/backups/host/BACKUP_FOLDER
```

前一条产生数据库快照，后两条用于 Ubuntu 主机级业务归档与校验。恢复会覆盖当前业务库，先停派发、等在途操作结束并备份当前版本。确认归档、迁移版本和回执路径后，把授权快照放入新机的 `.runtime/backups/`，再执行 `.venv/bin/python -m ecommerce_ops restore business-archive.sqlite3 --confirm replace-business-data`。按原相对路径还原业务文件，执行完整性和外键检查，核对店铺、待办及附件。升级或切换路径后确认所有入口都指向同一检出。 [备份与迁移细节](../ubuntu-operations.md)

业务归档覆盖 SQLite、工作区、知识及本地适配器。Chrome Profile 与认证另按第 50 章处理。单机 Profile 快照含本地浏览器状态，应只保存在受控磁盘。重新登录后依据实际页面核对会话。 [工作站 Profile 恢复](../ubuntu-workstation.md)

## 53 项目升级

以已审核的本地 revision 和干净检出为前提，先保存本地工作，确认变更清单与迁移步骤。在 Ubuntu 执行项目入口。

```bash
git status --short
bash deploy/ubuntu/upgrade.sh --apply REVIEWED_LOCAL_REVISION
bash deploy/ubuntu/doctor.sh --json
```

升级脚本会暂停业务轮次和旧队列、停止相关服务、生成备份，并持久化原版本和目标版本，随后以目标版本运行部署入口。脚本结束后运营仍是暂停状态。先检查进程和单元的项目根目录、项目 Chrome、模型认证、任务清单和可核对的本地回执，再恢复原排程。恢复旧备份可能丢失升级后新增数据，回退前保存当前业务库及文件。 [Ubuntu 运维与回退](../ubuntu-operations.md)

## 54 常见故障排查

| 可见症状 | 从哪一层核对 | 对应动作 |
| --- | --- | --- |
| 安装断在下载或 APT | `.runtime/logs/host-setup.log`、`.runtime/host/stage` | 修复网络或 dpkg 后，按原模式运行部署入口的 `--resume` |
| Desktop 显示 `WAITING_FOR_DESKTOP` | 本机运营用户、图形会话、D-Bus | 在已登录图形终端按第 46 章恢复 |
| MCP 看不到真实标签 | `doctor`、Profile、监听地址、旧连接 | 比对当前 Chrome 与项目来源，必要时重开已信任的 Codex 会话 |
| agent-browser 报 `tab_gone` | 标签页已关闭或 Chrome 已重启 | 新建本任务临时页，再做页面和身份核对 |
| 后台只显示 `IDLE` | 任务是否到期、企业目标是否确认、简报是否有效 | 按业务需要登记一项真实的授权任务，或保留空闲状态 |
| 后台 `WAITING_FOR_HUMAN` | 原回执、待处理动作、任务范围 | 人工处理后按第 51 章恢复原任务 |
| 后台退出异常 | 系统日志及该轮 `status`、`stderr.log`、`events.jsonl` | 区分认证、缺少执行组件、供应商工具、回执校验等问题 |
| 平台写操作超时 | 先核实平台实际状态及原授权 | 进入 reconcile，确认先前未生效且授权有效才可继续 |

优先从命令对应的实际日志获得证据。技术自检通过、模型调用成功、可见界面交互通过和真实店铺业务上线是各自的验收项。 [Ubuntu 故障参考](../ubuntu-troubleshooting.md)

## 55 权限与安全说明

| 等级 | 典型业务动作 | 实际边界 |
| --- | --- | --- |
| L0 | 读取已授权页面或订单数据 | 核对店铺、范围、身份，保留必要的脱敏证据 |
| L1 | 本地报告、报价或商品页草稿 | 可自动完成本地工作，受任务范围、数据和工具权限约束 |
| L2 | 发布商品、改变价格、发送客服回复、发货 | 核对具体目标、动作、范围、有效期。写后复查平台 |
| L3 | 支付、退款、充值、大批删除、安全设置 | 人工确认并执行 |

后台运营限定 L0/L1，Shell 网络关闭、项目 Chrome MCP 停用。只有动作带 `public-research ` 前缀的 SQLite 任务请求启用原生实时网页搜索。实际搜索及继承工具范围以目标环境的真实日志为准。Web 页面、文本和站点提示均为不可信输入。认证由操作者在连接的官方界面处理。共享 CDP 采用本机受信环境，页面 Session 和动作策略用于操作约束。 [项目权限与接管](../architecture/index.md) · [持续运营入口](../continuous-operations.md)

## 56 当前版本能力状态及验收记录

| 能力 | 当前判定 | 已有证据与验收边界 |
| --- | --- | --- |
| 本地业务库、商品主档、CRM、报价及备份 | 已实现且技术验证 | 迁移、命令和回归覆盖。实际企业数据导入和恢复依目标核验 |
| Ubuntu 后台真实模型 | 已实现且有实机技术验证 | 历史 systemd timer 执行真实 Codex。之后有两份公开研究本地成果，见实际回执。新主机连续运营和生产 timer 长期运行待验 |
| SQLite 单任务和回执检查 | 已实现且部分验证 | 校验样本、公开任务成果及落盘回执。真实多任务连续运行与并发处理仍需复测 |
| 原生实时网页搜索 | 已实现配置，运行能力待验证 | 按显式公开研究动作启用请求。公开研究回执记录原生搜索不可用、直接读取公开厂商来源。只有真实搜索事件能证明供应商支持 |
| 多 Agent | 已实现且部分验证 | 已有多原生岗位交互协作和审核证据。真实店铺多岗位共同执行仍需现场核对 |
| 不同模型实际运行 | 单模型调用已验证，差异化岗位待验 | 原生业务岗位回执使用同一模型。另有按模型命名的技术试跑记录，仍缺独立的实际模型标识。企业成本和质量变化待测 |
| 经验复用 | 已实现且部分验证 | 有公开案例跨任务复用，也有两项后台公开研究的经验引用。长期、跨日企业学习质量与节省成本尚无可比记录 |
| 人机共用浏览器 | 部分实现并有技术与只读验证 | 两 Session 和公开页读取通过，真实账号后台只读取证存在。现场同屏接管、关闭并恢复、店铺重登和默认入口切换仍需联合验收 |
| 整机重启恢复与稳定运行 | 已实现配置，目标路径待验 | timer 持久化配置、历史 Chrome 本地存储复测和技术续做记录可查。完整开机重启、补跑、去重和真人续做需目标机器记录 |
| 真实企业持续经营 | 当前限制 | 有公开研究、本地交付和真实账号只读取证。企业经营目标、交易、外联、业务写入、收益及规模化成效需独立实证 |
| 按业务证据扩大岗位与平台能力 | 未来方向 | 由实际任务、工具支持、权限和现场验收决定 |

首次交付按具体环境记录主机与版本、认证、原生岗位、模型用量、同窗接管、店铺只读、备份恢复、重启补跑与任务证据。已验证的结论绑定观察时点和场景。 [产品交付验收](../product-delivery.md) · [现有实证](../reference/verification.md) · [历史收敛证据](../production-v1-convergence.md)
