# macOS 闲鱼 × 1688 监督运营

从验证分支仓库根目录打开 Codex 终端。开始或执行一次时，让当前 Codex 会话读取 `MISSION.md`、适用 Skills 和 `workspace/pilot-xianyu-1688/` 中最新的报告，从待办继续一个前台轮次。用户发出暂停指令后，等待当次浏览器调用结束再接管。办理完成后交还标签页，Agent 重新核对 URL、账号和目标状态。停止时结束前台轮次，保留报告和数据库，Chrome 可继续由用户操作。当前使用单一前台操作者，无自动周期触发。无有效任务时记录 IDLE。

浏览器原生入口如下。

```sh
.venv/bin/python -m ecommerce_ops browser start
.venv/bin/python -m ecommerce_ops browser status
.venv/bin/python -m ecommerce_ops browser hide
.venv/bin/python -m ecommerce_ops browser show
.venv/bin/python -m ecommerce_ops browser pause
.venv/bin/python -m ecommerce_ops browser takeover
.venv/bin/python -m ecommerce_ops browser resume
.venv/bin/python -m ecommerce_ops browser stop
```

macOS 从当前登录的图形会话运行。默认启动独立 Profile 的图形 Chrome 并隐藏该进程的窗口。show 显示并激活同一个 Chrome。pause 等待浏览器锁释放，保留窗口状态。takeover 暂停后显示窗口。resume 后重新核对在线 target、账户及页面快照。stop 正常关闭运营 Chrome，保留 Profile。

试点业务命令经同一个浏览器锁串行执行。人工接管期间此入口拒绝页面调用。切换 target 或恢复后先取新快照。旧的直连 CDP 会话不受入口约束，试点操作者统一使用以下入口。Visible 模式下用户需要编辑页面时先接管。

```sh
.venv/bin/python -m ecommerce_ops browser agent --session pilot-background-supply -- tab --json
.venv/bin/python -m ecommerce_ops browser agent --session pilot-background-supply -- snapshot -i
```

优先在已绑定的任务页内导航。实测 1688 首页回车提交会另开结果页。创建或切换页签及站点另开页面可能唤起 Chrome，需要时在 Visible 模式准备角色页，随后隐藏进行同页操作。公开搜索结果 URL 可在既有任务页内打开。若重新绑定期间出现 `tab_gone`，用实时清单核对归属并重新绑定，避免复用旧 ID。完成后仅释放已核对归属、无未保存数据的临时页。

## 共享 Chrome 页面生命周期

每轮先读取 [试点运营参数](../config/pilot-xianyu-1688.toml) 和最新检查点。默认由一个前台操作者在同一个运营窗口执行。六个常驻角色按需分配，分别用于闲鱼搜索、商品管理与发布、客服及订单，以及 1688 搜索、货源详情、采购及订单。一个角色复用一个具名 Session 及目标标签页。单轮候选切换沿用角色，商品 ID 不进入 Session 名。使用项目缓存的 agent-browser 0.45.0 并先加载 core。

```sh
mkdir -p .runtime/temp/pilot-ab
export AGENT_BROWSER_SOCKET_DIR="$PWD/.runtime/temp/pilot-ab"
npm exec --cache "$PWD/.runtime/cache/pilot-npm" --yes --package agent-browser@0.45.0 -- agent-browser skills get core
```

1. **获取**。先执行 browser status 并核对暂停标志。通过 CDP 页面清单和 agent-browser `tab --json` 确认实时 target ID。查阅试点本地页面台账中的角色、窗口、归属、占用任务和保护状态。按平台商品 ID 去重，追踪参数不同仍是同一商品。优先用仍有效的已保存证据，再用已打开的安全页面。同角色搜索和详情用现有 Agent 页签导航。用户所有或归属未知的页面仅在明确交接后操作，保留其所有权。
2. **执行**。在已确认的窗口内按需创建缺失角色。创建前记下现有目标集合，创建后立即记录返回的 target ID、窗口、任务及 URL。打开将另起页的链接时优先取公开 href 在已有角色页导航。额外页签或窗口记录任务依据、目标 ID 和释放时机。重连后比对 target ID 和打开的页面。旧 Session 记录只用于追溯，不能代替当前回读。
3. **持久化**。保存业务字段、来源、时间、决策及下一步，再释放占用。台账记录 create、reuse、release、close 或 hold 的时间、目标和证据。常驻页释放后归还角色。临时页完成后先复核实时 ID、当前 URL 和保护状态，用精确 tab ID 关闭并回读清单。用户、归属不明、登录、支付、编辑和未保存页面保留。关闭最后一页会影响窗口时保留该角色。通过正常标签页操作管理资源。
4. **中断与恢复**。失败、取消、暂停和退出前写检查点并按相同规则释放可释放页面。暂停时执行 browser pause，等待持锁命令完成。人工接管期间冻结该窗口的操作和清理。异常退出后从台账与实时清单对账，核对是否已有平台写入，再清理确认安全的遗留页。用户交还后执行 browser resume，重取目标 URL、账号、页面快照和占用状态后继续。所有试点 Agent 共用该入口及台账。

## 单商品闭环

按 P0 真实订单、履约及紧急售后 → P1 客户咨询 → P2 就绪商品审批与发布 → P3 当前商品必要货源核实 → P4 已发商品优化 → P5 新机会 排序。每次推进一款商品。先读数据库和上一轮证据，按平台、规范化关键词及筛选条件检查已有搜索，按商品 ID 和 SKU 检查已有调查。只有证据过期或有具体字段需核实时重访。取消商品、竞品、供应商采样数量指标。

每款从配置读取时间、页面访问和供应商上限。已用预算随候选记入检查点并跨轮次累计。预算用尽或有明确结论时即时写回 SQLite，记录证据和触发条件。候选状态为 READY_FOR_APPROVAL、NEEDS_VERIFICATION、REJECTED、BLOCKED 或 PUBLISHED。NEEDS_VERIFICATION 写明待证字段、负责人和续做条件。REJECTED 写明经济或规格依据。BLOCKED 写明平台或授权障碍。缺少可执行的下一步时进入 IDLE。

围绕需求信号核准 1688 货源、准确 SKU、单件到手价、代发交期、发货和售后条件，按闲鱼售价扣除平台费用、采购、运费和售后准备金复算贡献利润。核对图片使用权、完整文案及目标账号和类目权限。就绪即更新 PILOT-PUBLISH-01 或对应任务，展示具体 SKU、真实授权图片、货源链接、采购和运费明细、售价、费用、准备金、利润、完整标题详情及发货售后条件。用户批准具体商品及版本后执行，提交后回读真实商品 ID 与链接再写入试点库。若验证确认网页提交受限，交付可直接在 App 使用的完整素材和字段，待用户发布后回读真实链接。现有商品只在与该次任务对账后计入成果。

监督运营允许读取和本地草稿。只观察时使用 OBSERVE，保持全轮只读平台。SUPERVISED 下按项目权限办理，任何外部写入须有具体授权，支付和退款由用户执行。

试点数据库复用现有 migrations，路径为 `.runtime/pilot-xianyu-1688/operations.sqlite3`。业务报告和检查点存于 `workspace/pilot-xianyu-1688/`。使用 SQLite 只读查询检查审批和任务。前台续做使用事务更新试点库的任务、事件和候选证据，发布授权与实际回执按现有项目权限记录。

```sh
sqlite3 -readonly .runtime/pilot-xianyu-1688/operations.sqlite3 \
  "SELECT id,state,level,checkpoint FROM operation_tasks ORDER BY updated DESC;"
sqlite3 -readonly .runtime/pilot-xianyu-1688/operations.sqlite3 \
  "SELECT task_id,scope,expires,consumed FROM approvals;"
ls -t workspace/pilot-xianyu-1688/
```

目前项目默认业务 CLI 使用默认库，Ubuntu 自动轮次入口依赖宿主工具。macOS 试点由前台 Codex 会话执行，端到端人工接管、审批后续做、冷启动恢复和实单去重仍需实际验收。
