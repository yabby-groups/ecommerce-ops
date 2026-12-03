# Browser Broker

项目 MCP 配置继续使用 `python -m ecommerce_ops.mcp`。Adapter 通过本机 Broker 注册会话，Broker 持有原 Profile 锁并启动一个锁定版本的官方 Chrome DevTools MCP 后端。Broker 串行执行浏览器调用，以 Chrome Target ID 查找官方 MCP Page ID。客户端页面 ID 是租约句柄，快照元素句柄只在所属页面和会话内有效。

Broker 监听 IPv4 loopback 随机端口。Adapter 和运维命令使用不同的本地令牌文件。项目进程和同一系统用户是信任边界，能够直接访问同一用户令牌文件或 Chrome CDP 的进程具有同一用户的权限。

## 启动和交接

在 Ubuntu 上使用现有部署的 `start.sh` 和 `status.sh`。Broker 随浏览器服务启动。其他开发环境先用 `python -m ecommerce_ops browser start` 启动项目 Chrome，再在独立终端运行 `python -m ecommerce_ops.broker serve`。

```sh
python -m ecommerce_ops.broker status
python -m ecommerce_ops.broker inventory
python -m ecommerce_ops.broker grant --target TARGET --store STORE --client CLIENT --marker '页面显示的完整店铺身份'
python -m ecommerce_ops.broker takeover --page LEASE
python -m ecommerce_ops.broker release --page LEASE
python -m ecommerce_ops.broker pause
python -m ecommerce_ops.broker resume
```

运维人员在 Chrome 确认标签页、店铺与对象后授予短期快照租约。调度任务用 `--task TASK` 代替 `--client CLIENT`。Broker 校验当前 Target、配置中的精确平台 URL 和快照中的可见身份文本。可见文本只是辅助核对，同一 Profile 的账号状态和网站存储仍然共享。接管、暂停和页面变化会撤销权限，人工完成核对后重新授予。未获授权的调度任务应进入 `WAITING_FOR_HUMAN`。

生产接入目前提供已交付页面的快照读取。后台新建、重载、填入、点击、截图和关闭的完整组合供专用测试 Profile 使用。上线前仍需实现和验证实际平台的受限导航、搜索、分页及跨业务对象校验。Ubuntu 升级使用现有 `upgrade.sh --apply REVISION`，脚本先暂停队列、停服务并备份业务状态。回滚使用此前记录的已审核提交及同一升级入口。

## 本机验收

```sh
python -m ecommerce_ops browser start --profile broker-test
python -m ecommerce_ops.broker serve --profile broker-test --fixtures
python -m scripts.smoke --profile broker-test
```

第三条命令使用另一终端。测试报告保存在 `.runtime/logs/broker-smoke.json`。

| 范围 | 结果 | 证据 |
| --- | --- | --- |
| 官方工具 | PASS | MCP 1.14.0 对 Chrome 158 实测。显式 pageId 和后台标签受支持。页面列表缺少 Target ID，使用锁定版本的内部映射。 |
| 多客户端 | PASS | 3 个独立 stdio Adapter，1 个测试 Chrome 和 1 个官方 MCP。并行提交 114 次混合调用，用不同页面及回读断言验证交叉页面、跨客户端 UID、输入、点击和关闭行为。 |
| 资源样本 | PASS | 3 个 Adapter 初始化合计 0.188 秒，114 次混合调用 14.174 秒，Broker RSS 32,980,992 字节。 |
| 接管和暂停 | PASS | CLI 触发接管和全局暂停后拒绝后续访问。 |
| 官方 MCP 故障 | PASS | SIGKILL 后，旧租约失效，在同一 Chrome 上新建有效租约。 |
| 真人同屏和真实平台 | UNKNOWN | 需要人工操作及明确授权的实际店铺。 |
| 两个 Codex 会话 | BLOCKED | 两次独立 Codex 启动均收到认证刷新 HTTP 403，初始化未完成。 |
| Ubuntu、Windows 和持续负载 | UNKNOWN | 本机仅完成 macOS 可见 Chrome 测试和 Ubuntu shell 语法检查。 |
| 生产多页面导航和完整故障矩阵 | UNKNOWN | 当前生产工具范围与已运行的故障测试仅覆盖上列各项。 |
