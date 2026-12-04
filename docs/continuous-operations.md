# 持续业务运营

在项目里告诉 Codex 企业经营范围、商品、目标市场、店铺及当前任务。可提供 Excel、CSV、PDF、图片或现有业务文档。公司资料由 company-onboarding 渐进整理到本地工作区，已存在的商品、客户、报价和店铺引用 SQLite 记录。用户可直接说「今天开始正常运营」「继续昨天待办」「查看要我处理的事项」「复盘本周」。日常续做和周复盘分别加载 daily-operations 和 weekly-review。

## Ubuntu 定时入口

后台从确认的经营目标、SQLite 可执行低风险任务与到期跟进、近期周报指标、当前检查点和一次性简报挑选输入。空白企业资料模板、历史报告和旧示范不会单独触发。兼容既有自由格式企业资料，由 Agent 判断是否含可执行事项。定时按主机本地日期或 ISO 周触发。同周期已处理且清单无变化时跳过。需要独立执行时使用 `workspace/tasks/operations-{daily,weekly,on-demand}.md` 指定任务 ID、范围及数据路径。简报按内容去重。

在 Ubuntu 项目根目录执行：

```bash
bash deploy/ubuntu/install-operations.sh --apply
sudo systemctl enable --now ecommerce-operations-daily.timer ecommerce-operations-weekly.timer
sudo systemctl start ecommerce-operations@on-demand.service
systemctl list-timers 'ecommerce-operations-*'
journalctl -u 'ecommerce-operations@*'
```

Ubuntu 安装时也可以用 `setup.sh --apply --install-operations` 安装单元。安装与定时启用分别执行。daily 入口每小时检查一次，每次领取一条到期任务，原有简报和输入清单仍按日去重。周复盘默认周一 10:00，按主机时区执行。调整时间可用 systemd timer drop-in 先清空再指定 `OnCalendar`。磁盘上的系统单元和 `Persistent=true` 支持重启后恢复及补跑，复验以目标主机为准。停用用 `sudo systemctl disable --now` 加对应 timer 名称。

创建 `.runtime/operations/paused` 暂停新轮次，在途轮次自然完成。删除该文件恢复已有排程。暂停期间跳过的轮次可使用按需入口补做。必要时运行 `bash deploy/ubuntu/operations-cycle.sh on-demand`。所有入口共享一把锁。每轮最多 10 分钟。systemd 对失败或入口忙碌每隔 5 分钟重试，一小时内最多启动三次。非交互式服务使用运营用户的 Bash 启动环境和既有供应商认证。

入口优先从 SQLite 选择一条到期的 L0/L1 任务。旧队列管理的任务继续归旧队列。日、周和按需入口共享任务状态及运行锁。续做时返回 CONTINUE，第二行单独写 YYYY-MM-DD，SQLite 保存到期日和回执路径。等待人工时返回 WAITING_FOR_HUMAN，任务退出自动选择，其他任务继续可选。人工完成所需步骤后，使用 `python -m ecommerce_ops task resume TASK_ID` 释放该任务，下一轮从原回执续做。模型或回执失败时保留原检查点并更新排序时间，下一轮优先处理更早的到期任务。

Codex 使用 workspace-write 沙盒，从本轮的 `.runtime/operations/<轮次>/artifacts/` 启动并在其中保存业务文件。启动参数要求禁止 Shell 联网并停用项目 Chrome MCP。该沙盒仍可读取成果目录外的文件。无人值守启用前，Codex 在目标主机用合成数据核对网络、文件读取、写入及继承工具边界。任务动作以 `public-research ` 开头时才请求启用 Codex 原生实时网页搜索。

SQLite 回执在状态行及可选日期后附一份 JSON 对象。任务 ID 通过 `task_id` 核对。完成回执还需填写 `result`、`evidence` 和 `artifacts`。成果路径以本轮 artifacts 目录为起点。入口支持非空 UTF-8 Markdown、文本、可解析 JSON 和含数据行的 CSV。任务动作以 `verify-only ` 开头时，可凭具体观察和依据提交空成果数组。Codex 对照任务检查内容和来源，入口检查字段、目录和格式。SQLite 只在任务仍匹配原快照时写回。

当没有到期 SQLite 任务，入口按原有简报和公司、跟进或周指标清单执行。简报检查点仍按入口和简报摘要保存。到期后引用上次回执，WAITING_FOR_HUMAN 等待输入变化。保留简报直至完成。按需入口需要再次触发。

## 公开研究与经验复核

告诉 Codex 可以查哪些公开资料，或者指定仅查本地资料。原生搜索由结构化工具事件及返回内容确认。没有原生搜索时，可由 Codex 在独立公开读取环境获取指定的公开网页，把 URL、日期和摘录整理成任务可读的证据。公开读取环境使用无登录状态，查询只含授权的公开信息。商业账户的读取范围单独授权，对外写入沿用原操作审批流程。

有可复用经验时，Codex 将候选条目随本轮成果保存。候选包含任务 ID、实际成果、证据、适用条件和复核点。告诉 Codex 哪条经验已确认，或要求依据实际复现结果复核。Codex 核实来源后将通过的经验保存到本地工作区知识目录，后续任务按主题查阅并在回执中记录如何使用。候选留在原成果目录供复核。

## Ubuntu 一次人工验收

1. 解锁 GNOME，在项目启动器恢复 Codex 认证，完成一次模型调用。
2. 在 Codex 0.173.0 启用 `multi_agent_v2` 后使用两个项目原生岗位，各分配一个 agent-browser Session 和标签页。记录岗位、实际模型、所用 Skill、委派回执，并在同一 Chrome 窗口人工使用第三个标签页。
3. 排空在途调用后人工接管。恢复时重新核对标签页和店铺。由操作员登录已授权店铺并确认身份，完成一项真实只读任务。
4. 排空调用后通过原服务重启 Chrome，再次核对同一店铺身份及登录。启用已安装的 timers 后择窗口重启主机，确认定时触发及上一轮结果仍可读。 [Ubuntu 试点](mature-browser-pilot.md)

## 2026-12-03 历史试点记录

- 从现有本地 SQLite 只读检查商品、店铺、线索、跟进与运营任务，均无记录。Ubuntu 单独核对店铺数为 0，真实店铺运营为 UNKNOWN。当前无企业文件可供导入。
- 两轮同日示范分别预审美国成人棉质 T 恤和大不列颠儿童木制拼图。第二轮读取第一轮的采购清单、未完成事项与适用范围核对经验，然后为新市场给出型号资料清单和下一步。独立 Codex 会话子 Agent 查验了官方来源并纠正章节和资料缺项。实际企业数据、人工纠正、至少两天的连续业务和量化学习效果仍待验。成果保存于本地工作区。
- Ubuntu systemd 临时 timer 实际间隔 11 秒触发两次，均因无简报休眠。隔离替身测试覆盖按需成功、同简报去重、并行锁和暂停。真实 Codex CLI 运行退出码为 1，JSON 事件记录所选供应商缺少 `MYNA_API_KEY`。排程须由操作者通过既有安全方式向服务提供所选供应商的认证。该次运行因认证缺失而阻塞，后续复测见下。
- Ubuntu GNOME 为锁定状态，项目 CLI 报告未登录。项目 TOML 岗位与双 Session 联合联调、真人共用及接管、店铺重启后登录复核待验。实际人工耗时、模型用量及业务收益为 UNKNOWN。

- 同日复测确认 Ubuntu 运营用户已在 `~/.bashrc` 导出供应商凭据。修改定时入口后，真实 systemd timer 触发的 Codex 调用完成并返回预期文本，服务耗时 15.689 秒。
