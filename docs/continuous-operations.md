# 持续业务运营

在项目里告诉 Codex 企业经营范围、商品、目标市场、店铺及当前任务。可提供 Excel、CSV、PDF、图片或现有业务文档。公司资料由 company-onboarding 渐进整理到本地工作区，已存在的商品、客户、报价和店铺引用 SQLite 记录。用户可直接说「今天开始正常运营」「继续昨天待办」「查看要我处理的事项」「复盘本周」。日常续做和周复盘分别加载 daily-operations 和 weekly-review。

## Ubuntu 定时入口

默认从交互会话执行。确认本机 Codex CLI 及项目配置可用后可选择启用本地草稿排程。以实际经营目标、到期事项或新数据准备 `workspace/tasks/operations-daily.md` 或 `workspace/tasks/operations-weekly.md`。列出本轮需要处理的目标、证据或任务 ID 和完成条件。日期、任务到期或新数据改变工作时更新相应简报。简报为空时休眠，成功处理的相同简报会跳过。定时入口使用当前运营用户的交互 Bash 读取 `~/.bashrc` 中已导出的供应商认证。模型自动运行限于已有简报的一次只读草稿，每次最多 10 分钟。交互流程可直接检查 SQLite 新待办并执行已授权的业务动作。

在 Ubuntu 的项目目录运行以下两条命令可注册当前用户的临时 systemd timer。使用企业时区配置主机的 `OnCalendar`。临时 timer 随用户管理器生命周期结束，生产需要跨重启时可用现有 Ubuntu timer 安装方式保存同等 unit 配置。

```bash
systemd-run --user --unit=ecommerce-operations-daily --on-calendar='*-*-* 09:00:00' \
  --timer-property=Persistent=true /usr/bin/bash "$PWD/deploy/ubuntu/operations-cycle.sh" daily
systemd-run --user --unit=ecommerce-operations-weekly --on-calendar='Mon *-*-* 10:00:00' \
  --timer-property=Persistent=true /usr/bin/bash "$PWD/deploy/ubuntu/operations-cycle.sh" weekly
```

按需可从项目目录执行 `bash deploy/ubuntu/operations-cycle.sh on-demand`，对应简报为 `workspace/tasks/operations-on-demand.md`。三种入口共用一把锁。遇到 BUSY 可以在在途运行结束后重试。暂停时创建 `.runtime/operations/paused`，正在运行的任务先自然结束，恢复时移除该文件。失败保留退出码和日志，可在修正认证或输入后手动重跑，也可等待下一次定时触发。运行起止、输出和 JSON 事件在 `.runtime/operations/`。核对最后草稿后，在交互运营中处理后续事项与审批。已有店铺浏览器队列沿用原入口。

## Ubuntu 一次人工验收

1. 解锁 GNOME，在本机项目启动器打开 Codex 并验证所选供应商能完成实际模型调用。
2. 在可信试点分支启动 Codex，用两个实际项目岗位分别委派一项已授权的只读任务。记录岗位、模型、Skill 和回执。两个岗位各用唯一 agent-browser Session 打开自己的标签页，操作员同时使用同一 Chrome 的另一个标签页。
3. 排空在途任务后人工接管。恢复前重新获取目标及店铺快照。核对已授权店铺的身份并执行一项只读工作，然后排空任务并通过原服务重启 Chrome，再次核对同一店铺。证据记录至本地，主分支切换以这组验收结果为准。 [Ubuntu 试点](mature-browser-pilot.md)

## 2026-12-03 验收记录

- 从现有本地 SQLite 只读检查商品、店铺、线索、跟进与运营任务，均无记录。Ubuntu 单独核对店铺数为 0，真实店铺运营为 UNKNOWN。当前无企业文件可供导入。
- 两轮同日示范分别预审美国成人棉质 T 恤和大不列颠儿童木制拼图。第二轮读取第一轮的采购清单、未完成事项与适用范围核对经验，然后为新市场给出型号资料清单和下一步。独立 Codex 会话子 Agent 查验了官方来源并纠正章节和资料缺项。实际企业数据、人工纠正、至少两天的连续业务和量化学习效果仍待验。成果保存于本地工作区。
- Ubuntu systemd 临时 timer 实际间隔 11 秒触发两次，均因无简报休眠。隔离替身测试覆盖按需成功、同简报去重、并行锁和暂停。真实 Codex CLI 运行退出码为 1，JSON 事件记录所选供应商缺少 `MYNA_API_KEY`。排程须由操作者通过既有安全方式向服务提供所选供应商的认证。真实模型后台持续运行仍为 BLOCKED。
- Ubuntu GNOME 为锁定状态，项目 CLI 报告未登录。项目 TOML 岗位与双 Session 联合联调、真人共用及接管、店铺重启后登录复核待验。实际人工耗时、模型用量及业务收益为 UNKNOWN。

- 同日复测确认 Ubuntu 运营用户已在 `~/.bashrc` 导出供应商凭据。修改定时入口后，真实 systemd timer 触发的 Codex 调用完成并返回预期文本，服务耗时 15.689 秒。
