# Ubuntu 运营

Server 的 `start.sh` 启动虚拟桌面、共享 Chrome 和调度器。Desktop 的 `start.sh` 从当前活动图形会话启动共享 Chrome 和调度器。默认 `stop.sh` 停止调度器，`restart.sh` 重启调度器。传入 `--all` 同时操作 Chrome 及其托管服务。Desktop 保持原生桌面运行。`status.sh` 查看服务及任务状态，`doctor.sh` 核查回环监听、实例归属和认证。

使用现有 `python -m ecommerce_ops store register` 登记店铺，按 [适配器说明](https://github.com/yabby-groups/ecommerce-ops/blob/main/platforms/README.md) 配置本地文件。远程登录后，在专用 Chrome 打开唯一一个精确匹配适配器的 HTTPS 标签页，并人工核对店铺。 [运营计划模板](https://github.com/yabby-groups/ecommerce-ops/blob/main/deploy/ubuntu/templates/operations-plan.md)

```bash
.venv/bin/python -m ecommerce_ops.host queue add daily STORE https://HOST/approved-page --period 86400 --priority 20
.venv/bin/python -m ecommerce_ops.host queue list
.venv/bin/python -m ecommerce_ops.host queue handoff
.venv/bin/python -m ecommerce_ops.host queue release
.venv/bin/python -m ecommerce_ops.host queue resume TASK_ID
.venv/bin/python -m ecommerce_ops.host queue continue
```

接管先停派发，再等待当前 MCP 调用释放锁。命令返回后操作浏览器。释放前重新核对店铺、标签、登录状态和检查点。每项任务从新快照读取页面。外部写入异常仍通过原工作流 reconcile，先读平台实际状态。

程序强制浏览器归属、回环校验、绑定页面和 MCP 白名单。定时任务仅开放 list_pages 和 take_snapshot，使用 read-only shell sandbox。模型按提示词检查店铺身份与业务事实，人工复核异常和证据不足。每日运行次数和累计 Token 派发阈值以 UTC 计。Token 在回合后入账，最后一个任务可能跨过阈值。未收到用量时停止当日新派发。结果和快照凭据位于 `.runtime/logs/scheduled/`。默认队列为空。

## 备份和升级

每日备份 SQLite、workspace、knowledge 和本地平台适配器。默认最近 7 份、合计 5 GiB，可用 `.runtime/host/host.env` 配置。SQLite 使用在线备份，工作区文件逐个复制。需要跨文件一致时先暂停运营。归档范围排除 Chrome Profile、VNC 和 Codex 认证目录。

```bash
.venv/bin/python -m ecommerce_ops.host backup
.venv/bin/python -m ecommerce_ops.host verify-backup .runtime/backups/host/BACKUP_FOLDER
bash deploy/ubuntu/upgrade.sh --apply REVIEWED_LOCAL_REVISION
```

恢复前停止调度并备份当前数据。验证归档后将 business.sqlite3 复制为 `.runtime/backups/restore.sqlite3`，运行 `.venv/bin/python -m ecommerce_ops restore restore.sqlite3 --confirm replace-business-data`。按校验清单恢复业务目录到原相对路径。迁移到新主机后重新登录。

`uninstall.sh --apply` 移除本仓库注册的服务。业务数据、Profile 和系统软件包保留。回退升级时从 `.runtime/host/upgrade-revisions` 查原提交，恢复对应业务备份，使用原版本的部署入口。
