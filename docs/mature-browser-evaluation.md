# 成熟浏览器工具试点

生产工具待定。试点从远端 main 的 49017a858e4c0094b9b9d0b57894ef84ff74b533 创建。当时 browser-infrastructure-v2 指向相同提交。

## 复现

在隔离检出中运行 `npm ci --prefix tools/browser-evaluation`，以 `tools/browser-evaluation/node_modules/.bin/agent-browser --version` 核对 0.45.0。项目 Skill 原样取自该发行包。打开带独立测试 Profile 的可见 Chrome，并使用仅本机可访问的调试端口。分别运行 `agent-browser --session A --cdp 19337 --pin-tab open URL` 和对应的 B 命令。后续每次显式指定 Session，退出试点后由操作员关闭测试窗口。不要对共享浏览器使用 `close --all`。

## 候选和实测

- agent-browser 0.45.0。macOS arm64 上运行 npm 稳定版本。帮助列出 `--session`、`--cdp`、`--pin-tab`、batch、Action Policy 和确认。A、B 在同一可见 Chrome 中维持不同 URL。A 执行 `close` 后 B 和 Chrome 继续工作。A 重连后，`tab close` 关闭绑定页，下一次读取得到 `tab_gone`，B 继续工作。B 的 click 确认返回 confirmation_id，未提交点击。共享 CDP 模式直接拒绝 `--allowed-domains`，错误明确指出无法在现有页面脚本之前安装 WebRTC 限制。[发行说明](https://github.com/vercel-labs/agent-browser/releases/tag/v0.45.0)
- agenticbrowser。GitHub 最新发行接口未返回发行版，标签接口未列出版本。Linux 文档指向检出后执行安装脚本，要求 Node 22+，软件为 ego-lite 的社区移植。现阶段缺少可核对的稳定 Linux 发行基线。[项目](https://github.com/invergent-ai/agenticbrowser)
- Playwright MCP 0.0.86。npm 安装及 MCP initialize、tools/list 通过。当前沙箱内首次 browser_tabs 请求尝试创建用户缓存目录并返回 EPERM。发行包文档列出 CDP 和 allowed-origins，同时明确后者不限制重定向。工具列表提供 tab list/select/new/close，待验证人工切页与断线时的严格绑定。[发行说明](https://github.com/microsoft/playwright-mcp/releases/tag/v0.0.86)
- ego-lite 2.2.1。查阅本机官方指南，TaskSpace 提供持久页面标签与 handOff，官方发行作为交互参考。[发行说明](https://github.com/citrolabs/ego-lite/releases/tag/v2.2.1)

真实店铺只读、真人同屏接管、长时间空闲、非正常 Daemon 重启、Chrome Profile 重启持久性、Action Policy 拒绝规则和 Ubuntu Server/GNOME 均待验收。

## 生产迁移审计

| 类别 | 现有范围 | 处理 |
| --- | --- | --- |
| A 业务 | 运营 Skills、权限工作流、数据库、业务任务与知识 | 保留现有数据和接口 |
| B 集成 | Ubuntu 图形会话、Chrome 启动、备份、必要的业务任务记录 | 以稳定工具的官方入口替换浏览器接线 |
| C 可替代 | broker.py、broker_backend.py、mcp_targets.mjs、Broker systemd 单元和 smoke 脚本 | 核对 CLI、调度器和部署调用方，切换后移出生产路径 |
| D 遗留候选 | 被替代的 MCP 配置、旧恢复说明和仅服务旧路径的测试 | 在新路径覆盖前保留，切换后按引用清理 |

远端基线只跟踪 001–004。原检出未跟踪的 005.sql 用于调度预算、岗位设置、任务依赖和已验证经验。现场数据库的 scheduled_attempts 尚无 reserved_tokens。005 保留在原检出，试点无需占用迁移编号。正式迁移前用现有数据库副本验证 schema 和任务恢复。

配置岗位优先采用 Codex 项目级 Agent 和 Skills。岗位模型及原生委派运行待验证。当前试点仅锁定 npm 验证依赖，Ubuntu 一键部署、服务切换和生产回滚需等候选通过共享浏览器验收。
