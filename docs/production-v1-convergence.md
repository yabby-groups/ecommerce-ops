# Production Operations V1.0 收敛审计

## 分支与组件

审计基线为 main `60c3de5ad73d0cc2f2814e69138cdd0bc81e1d8c`、成熟工具分支 `cdf2aa05cab27da6d1036c497c7116851f886aa2`，共同祖先 `49017a858e4c0094b9b9d0b57894ef84ff74b533`。生产收敛分支以成熟工具分支为父历史。main 的派工、预算预留和控制台仍可从原分支回查。

| 组件 | 商业用途与证据 | 收敛决定 |
| --- | --- | --- |
| 商品主档、CRM、报价、店铺、SQLite 和业务 CLI | 两边的共同业务基础，回归测试覆盖迁移和业务记录。目标 Ubuntu 的商品、店铺、线索、跟进和运营任务均为空。 | 继续使用，用户资料存放于忽略提交的工作区。 |
| 项目 Skills、知识和经验模板 | 成熟分支保留历史市场调研和业务流程证据。实际企业连续学习待验。 | 保留，后续工作由实际企业输入驱动。 |
| 原生岗位与 main 的 Registry | 两者都描述岗位和模型。Registry 还管理启停、派工与任务上下文。未见目标库中的计划任务或 Registry 生产记录。 | 保留九个原生岗位配置。Registry、通用依赖和租约由原历史保留。 |
| main 的本地结果、预算与审核复用 | 本地成果有业务价值。复杂预算预留及审核提升由代码和测试覆盖，未找到实际业务使用证据。 | 复用官方输出入口、运行时间上限和模型用量日志。由现有经验 Skill 管理审过的经验。 |
| agent-browser、共享 Chrome、原有 Broker/MCP | agent-browser 0.45.0 已在 Ubuntu 验证共享 Chrome、两个 Session、固定页与 Action Policy。真人及真实店铺尚待联合验收。Browser Broker 来自共同历史，main 额外接入自研派工。 | 联合验收使用 agent-browser。旧部署和人工接管入口在验收期间保留。通过后方可切换默认路径并退役 Broker 和旧队列。 |
| systemd timer | 非交互式系统服务已调用真实 Codex 并保存本地回执。 | 本地日、周和按需运营复用 systemd。发布前需在正式目标路径启用并验重启。 |

## 数据兼容与回滚

main 及本地跟踪的 `005.sql` SHA-256 均为 `f603a598920eec69246004dbe9618941d5301d8ab7d7aead46b1fa31b9e5f27f`。本地原检出已应用 001–003，Ubuntu 原数据库已应用 001–004，两者完整性检查为 ok。当前试点目录没有独立 005 文件可比较。迁移台账记录版本和时间，已应用库的迁移字节哈希无法从台账倒推。

兼容保留原文件。005 增加排程字段以及 Agent 设置、任务依赖和验证经验表。在 Ubuntu 原库的 SQLite backup 副本上验证迁移两次，完整性为 ok，外键检查为空，三个表均为零行，并验证升级前后备份均能生成。正式部署在迁移前通过现有备份逻辑核对源库并生成备份。回滚时保留当前库和前置备份，按原版本兼容范围选择；恢复旧备份会丢弃其后新增记录，须按现有授权恢复流程处理。

## 放行条件

- 工具就绪部分通过。Codex CLI 0.173.0、agent-browser 0.45.0、非交互认证、本地结果写入和 timer 单元语法有 Ubuntu 证据。初次后台调用写出了回执，随后发现原单文件安装缺少官方执行组件，模型无法读取业务文件。安装器补充了同版本组件和归档校验，后台阻塞回执保留供诊断与重试。正式路径启用、重启后补跑、交互认证及真人联合验收仍待完成。
- 运营连续性仅验收技术机制。实际企业目标、到期跟进及长期周期运行保持 UNKNOWN。
- 真实市场研究、商品运营、外贸开发、内容营销、客户跟进和经营复盘保持 UNKNOWN。历史案例保留原证据。
- 企业接入补齐当前经营目标、正在销售的商品或供应链资料、目标市场、在途任务和已授权店铺。可将 Excel、CSV、PDF、Word、图片及现有目录放入本地工作区并告知位置。由 company-onboarding 查重后明确缺项。
- 现场操作按 [持续运营手册](continuous-operations.md) 集中执行。源码统一到 main。Ubuntu 默认浏览器切换留待真人同屏、共享 Chrome 接管与真实店铺只读联合验收通过后执行。

## Ubuntu 隔离复测

2026-12-03 校验官方执行组件归档后，系统定时器以普通运营用户非交互运行按需入口。无简报时读取企业验收说明、daily-operations、SQLite 和前两轮回执，93.430 秒后生成 `.runtime/operations/on-demand.ijUt2JoL/result.md`。回执记录 SQLite 无到期、在途及可续任务。该次记录 112177 输入 token（含 67968 缓存）和 1193 输出 token。逻辑复测覆盖无输入休眠、BLOCKED 后重试、日周周期去重、一次性补充简报、暂停和互斥。

Codex CLI 0.173.0 启用 `multi_agent_v2` 后，原生 `data-analyst` 和 `operations-reviewer` 实际分别读取 weekly-review 和 operations-learning 并返回了可核对的条款。父会话配置为 `gpt-6.2-sol`，岗位继续继承父模型。各岗位独立模型调用证据和双岗位 Chrome 联合验收仍待补齐。Ubuntu 正式检出有本地修改，验收在独立目录完成。

## 自主运营效率复测

Ubuntu 原始记录 `ecommerce-v1-test.7xNmROiJ/.runtime/operations/on-demand.ijUt2JoL/events.jsonl` 含一个逻辑 turn、11 对命令起止事件和两条 Agent 消息，未记录委派。93.430 秒内累计输入 112,177，缓存 67,968，非缓存 44,209，输出 1,193。累计用量包含工具往返时的重复输入。可见工具读取包括 daily-operations、企业资料、任务模板、两轮历史回执、timer、脚本、全局目录清单和两次 SQLite 探查。各工具输出合计约 9.9 KB。事件只发布整轮用量，固定指令、AGENTS.md、工具 Schema、Skills 发现和每轮重送历史分别占多少 Token 无法量化。可直接消除的主要消耗来自在无事可做时反复推动模型和工具确认。

该主机 CLI 为 0.173.0，运营用户所配供应商为 `huabot`，模型为 `gpt-6.2-sol`。未取得供应商账单或有效单位价格。用户侧认证与 Bash 环境继续由既有配置提供，项目保存岗位和业务规则。九个岗位继承父模型，各自模型仍需真实调用证据。

| Ubuntu 技术测试 TEST-EFF-01 | 累计输入 | 缓存输入 | 非缓存输入 | 输出 | 耗时 | 人工介入 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 原版 | 105,495 | 64,896 | 40,599 | 825 | 87.222 秒 | 0 |
| 新版 | 124,161 | 79,616 | 44,545 | 476 | 85.846 秒 | 0 |

两轮使用同一 CSV 和同一简报，均以 Python 得出 3 个 SKU 的价格中位数 EUR 12。新版缩小了读取范围，实测非空输入用量仍增加 17.7%，非缓存增加 9.7%。回执分别在 Ubuntu 隔离目录 `ecommerce-efficiency-before.irmf5ZPv/.runtime/operations/on-demand.GWpy1JTJ` 和 `ecommerce-efficiency-after.mO4c6AbJ/.runtime/operations/on-demand.RnxlVrfr`。空闲检查使用真实 Ubuntu 普通用户及 systemd 临时服务，返回 IDLE，模型与浏览器调用均为零，无报告。

正式服务的安装目录为 `/home/ubuntu/ecommerce-ops-production`，检出为 `3111872`，日、周 timers 均 disabled。Ubuntu 当前 GNOME 的浏览器和旧调度器仍由 `/home/ubuntu/ecommerce-ops` 的用户服务承载。正式路径升级、启用和维护窗口重启待验。共享 CDP 场景需要真人按产品交付手册完成后再迁移浏览器默认入口。

两次真实 Codex 调用验证技术任务 `TEST-RESUME-01`。第一轮保存 EUR 12 及剩余校验，第二轮引用同一任务 ID 和上次回执，只计算上下界 EUR 9 和 EUR 21。第三次触发返回 ALREADY_COMPLETED。证据位于 Ubuntu `ecommerce-efficiency-resume.KVobOnLS/.runtime/operations/`。跨日调度及企业长期运行仍待验。

## Main 历史收敛

合并前已重新 fetch 并核对全部远端 heads。原 `production-operations-v1` 指向 `a1e4ec2180e35dae8370ea7952cec8435a8e6b66`。上表引用的另外三个 SHA 同时作为历史回查点。三个旧分支保留为历史归档，后续改动从 `main` 开始。

原 main 独有四个提交逐项审计。保留生产树及两个分支的完整祖先历史。

| 原 main 提交 | 处置 |
| --- | --- |
| `eb7e05c` | 保留内容相同的 005 迁移及迁移测试，Registry、通用依赖与经验提升实现留在历史。 |
| `760a0ec` | 保留既有单 Worker 与绑定页面的只读观察，线程池派工、租约、预算预留、本地结果 schema 和关联 Broker 扩展留在历史。 |
| `4e6d6fd` | 业务 CLI 沿用生产基线。Registry、team CLI 和控制台留在历史。 |
| `60c3de5` | 升级前审计可从原提交查阅。 |

两边的 `005.sql` Git blob 均为 `bcd6cbad8fa5a28fb2e0e5204a602e80d4a8bbde`。兼容表与原记录继续保留。历史派工记录由两个定时入口排除。
