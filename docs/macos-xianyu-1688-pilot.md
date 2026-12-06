# macOS 闲鱼 × 1688 监督运营

从验证分支仓库根目录打开 Codex 终端。开始或执行一次时，让当前 Codex 会话读取 `MISSION.md`、适用 Skills 和 `workspace/pilot-xianyu-1688/` 中最新的报告，从待办继续一个前台轮次。用户发出暂停指令后，等待当次浏览器调用结束再接管。办理完成后交还标签页，Agent 重新核对 URL、账号和目标状态。停止时结束前台轮次，保留报告和数据库，Chrome 可继续由用户操作。当前使用单一前台操作者，无后台周期触发。无有效任务时记录 IDLE。

浏览器原生入口如下。

```sh
.venv/bin/python -m ecommerce_ops browser start
.venv/bin/python -m ecommerce_ops browser status
.venv/bin/python -m ecommerce_ops browser pause
.venv/bin/python -m ecommerce_ops browser resume
.venv/bin/python -m ecommerce_ops browser stop
```

通过 status 返回的本机端口连接可见 Chrome。使用不同业务标签页，按 agent-browser core 约定使用独立命名 Session 和 `--pin-tab`。本机复用已安装的 Chrome，项目缓存提供 0.45.0 的 agent-browser。

```sh
mkdir -p .runtime/temp/pilot-ab
export AGENT_BROWSER_SOCKET_DIR="$PWD/.runtime/temp/pilot-ab"
npm exec --cache "$PWD/.runtime/cache/pilot-npm" --yes --package agent-browser@0.45.0 -- agent-browser skills get core
```

项目 pause/resume 能切换项目浏览器状态。直连 CDP 的 agent-browser 依赖前台交接约定，暂停时也要明确停止直连命令。macOS 上若进程核验因工具沙箱失败，应从原生终端执行这些项目 CLI 命令。遇到 Chrome 关闭、休眠或断网时先核对浏览器状态、暂停标志、最新任务和平台状态，再续做。

监督运营允许读取和本地草稿。只观察时使用 OBSERVE，保持全轮只读平台。SUPERVISED 下按项目权限办理，任何外部写入须有具体授权，支付和退款由用户执行。

试点数据库复用现有 migrations，路径为 `.runtime/pilot-xianyu-1688/operations.sqlite3`。业务报告和检查点存于 `workspace/pilot-xianyu-1688/`。在支持指定试点库的 CLI 入口出现前，直接使用 SQLite 只读查询查看审批、状态和异常待对账任务。

```sh
sqlite3 -readonly .runtime/pilot-xianyu-1688/operations.sqlite3 \
  "SELECT id,state,level,checkpoint FROM operation_tasks ORDER BY updated DESC;"
sqlite3 -readonly .runtime/pilot-xianyu-1688/operations.sqlite3 \
  "SELECT task_id,scope,expires,consumed FROM approvals;"
ls -t workspace/pilot-xianyu-1688/
```

目前项目默认业务 CLI 使用默认库，Ubuntu 自动轮次入口依赖宿主工具。macOS 试点由前台 Codex 会话执行，端到端人工接管、审批后续做、冷启动恢复和实单去重仍需实际验收。
