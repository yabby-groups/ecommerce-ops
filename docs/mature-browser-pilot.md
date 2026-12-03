# Ubuntu 运营试点

## 使用

Ubuntu 安装流程从项目 npm 锁文件安装 agent-browser 0.45.0。已部署环境可在仓库根目录运行 `bash deploy/ubuntu/install-agent-browser.sh`。启动运营 Chrome 后，从项目目录启动 Codex，加载业务 Skill 和 agent-browser core。每个任务分配唯一 Session 名称。

在仍使用旧队列的主机上，先执行现有 handoff 并等待在途任务排空。任务完成后 release 和 continue。首次访问及收尾示例见下方。

```bash
bash deploy/ubuntu/agent-browser.sh uk-research skills get core
bash deploy/ubuntu/agent-browser.sh uk-research open https://www.ikea.com/gb/en/search/?q=desk%20lamp
bash deploy/ubuntu/agent-browser.sh uk-research snapshot
bash deploy/ubuntu/agent-browser.sh uk-research tab close
bash deploy/ubuntu/agent-browser.sh uk-research close
```

出现 `tab_gone` 时，使用 `tab new URL` 创建自己的新页面，再取快照。Chrome 生命周期继续由现有 Ubuntu 服务和 Profile 管理。项目入口通过现有 Chrome 进程归属和监听校验获取本地连接。

共享 CDP 使用同一 Chrome 权限和登录状态。提示词和 Skills 是操作指导，固定标签页是会话协作能力。共享 CDP 不支持 `--allowed-domains`，不提供强制域名或权限隔离。官方 Action Policy 约束当前 CLI 调用的动作。维护者可从外部调用其他工具或改用其他配置，因此监督和现有业务授权仍然适用。日常试点只使用读取动作和自建临时页的关闭操作。验证、登录和高风险操作由人工完成。 [官方安全说明](https://agent-browser.dev/security)

## 实机记录

| 验收项 | 2026-12-03 结果 |
| --- | --- |
| 安装与连接 | Ubuntu 26.04.1 LTS amd64 的活动 GNOME Wayland 会话中，连接现有项目 Chrome 158.0.8127.107。Chrome 监听通过项目 loopback 校验。 |
| 两个 Session | 分别新建 A、B 标签页，交替读取各自标题。A 退出后 B 仍可读取，临时页已关闭。 |
| 页面关闭与恢复 | 关闭绑定页后收到 `tab_gone`。守护进程重启后仍可读取原标签页。重启 Chrome 后，旧绑定报 `tab_gone`，用 `tab new` 成功恢复，再读取并清理临时页。 |
| Action Policy | 共享 CDP 下读取正常，执行脚本被拒绝。对本地测试页导航设置确认后，机器模式返回待确认 ID，非 TTY 交互模式拒绝。试点默认使用读取允许列表。 |
| 真实网页 | 从 Ubuntu 项目 Chrome 打开 IKEA 英国站 FORSÅ 详情并获取无障碍快照。 |
| 人工同屏与登录 | GNOME 会话锁定。真实操作者与 Agent 同时浏览、重启后核验已授权店铺登录，均待验。 |
| 原生 Agent | 此次会话已并行委派市场和外贸子任务，均返回结构化成果。项目岗位按官方独立 TOML 配置。Ubuntu 报告 Codex 未认证，本机 CLI smoke test 遇到认证刷新 403 和初始化权限失败。项目岗位加载、不同模型、岗位 Skill 加载及双 Agent 各用一个 Session 的 Ubuntu 联合验收待完成。 |

运行时模型由父会话继承。恢复目标 Codex 的认证后，从可信项目启动，先确认供应商模型目录，再选择两个可用模型进行实际委派。操作者在同一个 GNOME Chrome 窗口打开自己的标签页，同时让两个岗位各打开一个临时页并交替读取。Chrome 重启后由操作者确认原店铺仍处于登录状态。 [Codex 原生岗位](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)

## 生产切换

试点保留旧队列和现有默认生产入口。核心验收通过后再审计移除旧 MCP 包装、浏览器 Broker、独占浏览器会话和相应依赖与配置。业务队列、备份、Profile 迁移和人工登录需要保留。

原工作区未跟踪的 `005.sql` 为另一套任务编排草稿增加了派工依赖、Agent 状态、任务租期、预算预留和已验证经验表。它依赖尚未验收的调度变更。本试点不应用该迁移，原文件已用 SHA-256 复核。
