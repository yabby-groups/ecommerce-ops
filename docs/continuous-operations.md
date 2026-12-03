# 持续业务运营

在项目里告诉 Codex 企业经营范围、商品、目标市场、店铺及当前任务。可提供 Excel、CSV、PDF、图片或现有业务文档。公司资料由 company-onboarding 渐进整理到本地工作区，已存在的商品、客户、报价和店铺引用 SQLite 记录。用户可直接说「今天开始正常运营」「继续昨天待办」「查看要我处理的事项」「复盘本周」。日常续做和周复盘分别加载 daily-operations 和 weekly-review。

## Ubuntu 定时入口

企业经营目标、原有任务、SQLite 和上轮结果是日常输入。可选的 `workspace/tasks/operations-{daily,weekly,on-demand}.md` 用于一次性补充指令。没有企业或业务输入时直接休眠。已有资料缺少确认目标或有效简报时，模型返回 IDLE。定时按主机本地日期或 ISO 周判定，成功后同周期跳过。新简报可触发同周期追加运行，已处理简报按内容去重。当天数据变化或需要续做时可立即使用按需入口。到期时间、观察周期、任务 ID 和真实数据由业务 Skill 核对。

在 Ubuntu 项目根目录执行：

```bash
bash deploy/ubuntu/install-operations.sh --apply
sudo systemctl enable --now ecommerce-operations-daily.timer ecommerce-operations-weekly.timer
sudo systemctl start ecommerce-operations@on-demand.service
systemctl list-timers 'ecommerce-operations-*'
journalctl -u 'ecommerce-operations@*'
```

Ubuntu 安装时也可以用 `setup.sh --apply --install-operations` 安装单元。安装与定时启用分别执行。每日默认 09:00，周复盘默认周一 10:00，按主机时区执行。调整时间可用 systemd timer drop-in 先清空再指定 `OnCalendar`。磁盘上的系统单元和 `Persistent=true` 支持重启后恢复及补跑，复验以目标主机为准。停用用 `sudo systemctl disable --now` 加对应 timer 名称。

创建 `.runtime/operations/paused` 暂停新轮次，在途轮次自然完成。删除该文件恢复已有排程。暂停期间跳过的轮次可使用按需入口补做。必要时运行 `bash deploy/ubuntu/operations-cycle.sh on-demand`。所有入口共享一把锁。每轮最多 10 分钟。systemd 对失败或入口忙碌每隔 5 分钟重试，一小时内最多启动三次。非交互式服务使用运营用户的 Bash 启动环境和既有供应商认证。

Codex 以只读沙盒读取本地业务资料。CLI 把最终回执输出到限定的运行目录，脚本仅在 CLI 成功且回执标明 COMPLETE 或 IDLE 时发布 `.runtime/operations/<轮次>/result.md`。回执包含任务检查点、待人工事项、负责人、下一步和经核对的经验。失败日志和模型事件亦留本地，BLOCKED 保持可重试。安装器校验并安装与 CLI 同版本的官方执行组件。下一轮读取最近成功结果。正式 SQLite 更新由交互式运营人员通过现有业务 CLI 执行。后台范围为本地分析和草稿，外部商业动作及高风险操作按授权规则交互处理。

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
