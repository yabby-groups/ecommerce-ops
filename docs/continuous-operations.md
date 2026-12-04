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

Ubuntu 安装时也可以用 `setup.sh --apply --install-operations` 安装单元。安装与定时启用分别执行。每日默认 09:00，周复盘默认周一 10:00，按主机时区执行。调整时间可用 systemd timer drop-in 先清空再指定 `OnCalendar`。磁盘上的系统单元和 `Persistent=true` 支持重启后恢复及补跑，复验以目标主机为准。停用用 `sudo systemctl disable --now` 加对应 timer 名称。

创建 `.runtime/operations/paused` 暂停新轮次，在途轮次自然完成。删除该文件恢复已有排程。暂停期间跳过的轮次可使用按需入口补做。必要时运行 `bash deploy/ubuntu/operations-cycle.sh on-demand`。所有入口共享一把锁。每轮最多 10 分钟。systemd 对失败或入口忙碌每隔 5 分钟重试，一小时内最多启动三次。非交互式服务使用运营用户的 Bash 启动环境和既有供应商认证。

Codex 以只读沙盒处理输入清单和相关证据。CLI 将最终回执写入运行目录。成功回执保存为 `.runtime/operations/<轮次>/result.md`。需要续做时用 CONTINUE，第二行单独写 YYYY-MM-DD，接着记录同一任务 ID、已完成事项、证据和下一步。相同入口及简报到期时自动读取该回执。保留简报直至完成。同一入口与简报的未来检查点到期前暂缓该轮次。按需入口由再次触发进行续做。WAITING_FOR_HUMAN 保存具体待办，等待输入清单更新后读取前次回执继续。编辑简报会产生新的简报标识。BLOCKED 回执留作故障诊断并允许重试。正式 SQLite 更新通过既有业务 CLI 在交互路径执行。后台允许本地分析和通过回执积累草稿。商业外部动作继续走既有授权流程。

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
