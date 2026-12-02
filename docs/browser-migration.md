# Chrome 浏览器资料迁移

从仓库根目录运行项目 CLI。下文的 `python` 指 macOS 和 Ubuntu 的 `.venv/bin/python` 或 Windows PowerShell 的 `.venv\Scripts\python.exe`。项目运营 Chrome 的默认数据目录为 `.runtime/browser/profiles/default`。Chrome 的子目录名称见目标窗口的 `chrome://version` 中的 Profile Path，通常为 `Default`。

| 来源 | 操作 | Ubuntu 目标 |
| --- | --- | --- |
| macOS | 在来源 Chrome 切换到运营 Profile。打开 `chrome://version` 确认路径。在书签管理器菜单导出所选运营资料，或在 Chrome 设置选择账号同步类别。 | 用 `--source macos` 生成计划 |
| Windows | 在来源 Chrome 切换到运营 Profile。同样用 `chrome://version` 确认路径，在书签管理器菜单导出或在设置选择同步类别。 | 用 `--source windows` 生成计划 |
| Ubuntu Desktop | 在活动桌面操作来源 Chrome。路径以 `chrome://version` 为准，导出书签或选择同步类别。 | 用 `--source ubuntu-desktop` 生成计划 |
| Ubuntu Server | 通过现有运营桌面的 SSH 隧道和 VNC 查看来源窗口，确认路径、导出书签或选择同步类别。 | 用 `--source ubuntu-server` 生成计划 |

`browser discover` 返回本机安装位置和项目 Profile。用户授权枚举后，加 `--profiles` 可列出标准 Chrome 根目录中的子目录名。自定义 Chrome 目录及界面显示名称用官方界面确认。

## 目标部署与接管

Ubuntu 26.04 Desktop 使用现有活动桌面，Server 使用持久 X11 和现有 VNC 接入流程。部署时可以加 `--migration-plan macos import`，按需要替换来源和模式。配合 `--plan` 预览部署，实际安装或恢复到可用时生成迁移计划。已部署时直接执行以下命令。

```text
python -m ecommerce_ops browser migrate plan --source macos --mode import
python -m ecommerce_ops browser status
python -m ecommerce_ops browser pause
```

在 Ubuntu 调度环境使用 [运营手册](ubuntu-operations.md) 的队列 handoff 流程，等待在途任务结束后再操作。导入和同步在接管期间执行。Chrome、MCP、调度器和升级复用项目 Profile。启动和停机继续使用各部署模式已有的管理入口。

## Import 离线导入

将用户筛选的书签 HTML、标签页文本清单和可选 JSON 放在 `.runtime/browser/imports/`。标签页文本每行一个 URL。避免把完整个人书签集、带登录参数或路径含认证码的链接放入输入目录。URL 仅接受 HTTP(S)，包含用户名、密码、查询或片段的链接需要用户先筛除或换成干净入口。HTML 中排除的链接以数量记录。

```json
{
  "sites": [{"url": "https://example.com/", "title": "常用工具", "category": "经营分析"}],
  "store-entries": [{"url": "https://example.com/store", "title": "店铺后台"}],
  "product-entries": [{"url": "https://example.com/products", "title": "商品管理"}],
  "extensions": ["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"],
  "settings": {"show-bookmarks-bar": true, "startup": "restore-tabs"}
}
```

`bookmarks` 和 `tabs` 也可用相同的对象数组放入清单。JSON 只支持列出的字段。扩展使用 Chrome Web Store ID。用 Chrome 官方界面核对扩展仍在上架、目标系统兼容、权限符合运营需要，然后人工安装。浏览器设置按清单在 Chrome 界面应用。

```text
python -m ecommerce_ops browser migrate import --bookmarks ops.html --tabs tabs.txt --manifest ops.json
python -m ecommerce_ops browser migrate import --bookmarks ops.html --tabs tabs.txt --manifest ops.json --confirm PREVIEW_SHA256
```

三种输入可以组合，也可单独使用。核对返回的目标路径及增量列表，实际 Chrome 子目录不是 Default 时两次命令都加 `--chrome-profile "Profile 1"`。确认前若浏览器或增量发生变化，重新预览。项目侧读取目标书签文件做 URL 去重，Chrome 写盘存在延迟，关闭书签管理器等待写盘后可重新预览。

在目标 Chrome 的书签管理器中使用 **导入书签**，选择报告中的 `bookmark_file`。增量按批次文件夹和来源分类添加。标签页清单进入 `tabs` 书签分类，核对后选开需要的标签页。每份增量 HTML 只导入一次。再次迁移同一批资料应重新运行预览，核对新增项目为空。报告的 `WAITING_FOR_HUMAN` 表示已准备文件，之后以实际目标书签为验收依据。

导入失败时，检查本次报告中的 `rollback_folder`。只移除 Chrome 里本次新增的批次文件夹，保留已有收藏夹。刷新目标后重新预览并生成缺项。源文件和原电脑的浏览器资料可继续使用。

## Sync Chrome 官方同步

先在来源 Profile 的 Chrome 设置核对账号和已选类型，建议用独立运营 Google 账号。同步会合并已选资料并可能把目标变更传播到其他已同步设备。已有目标收藏夹时可先用 Chrome 导出一份运营书签作为恢复参考。

```text
python -m ecommerce_ops browser migrate sync --category bookmarks --category tabs
```

可选类别为收藏夹、阅读列表、历史、标签页、设置、扩展和密码。目标窗口进入报告所列的 Chrome 设置页。人工完成 Google 登录、二次验证和同步授权，关闭同步所有项目，只选已批准的类别。密码由 Chrome 密码管理器处理。支付信息和无关个人数据保持未选。根据来源与目标 Chrome 实际显示核对各类别，扩展兼容性单独确认。同步失败可在目标窗口停止相应类别并核对 Google 管理页。禁用同步无法自动撤销已经合并的内容，按 Chrome 官方界面和原先导出的书签人工恢复。

## Attach 本机已有 Chrome

适用于已经运行的本机 Google Chrome Stable 144+ 标准用户资料目录。先在目标窗口通过 `chrome://version` 核对 Profile Path，通过系统进程管理器确认主 Chrome PID，并打开经授权的确切 HTTPS 标签页。个人 Chrome 属于显式项目隔离例外。Chrome 的授权覆盖整个浏览器实例。项目的独立接入服务只返回授权标签页的 URL 和 MCP 页面 ID，工具权限为只读标签页识别。

操作员在 `chrome://inspect/#remote-debugging` 打开官方调试入口。运行命令时，在 Chrome 官方授权窗确认本次连接。

```text
python -m ecommerce_ops browser migrate attach --pid 12345 --url https://example.com/ --authorize
```

CLI 检查版本、主进程标识和监听归属，使用已锁定的 Chrome DevTools MCP `autoConnect` 发出真实 `list_pages`。报告为 `PASS` 时，可按项目 Codex 配置格式增加一个显式 MCP 项，使用项目 Python 和参数 `["-m", "ecommerce_ops.mcp", "--attach", "default"]`，工作目录为仓库根目录。保持默认运营 MCP 项供项目任务使用。重新打开 Codex 后在附加 MCP 调用 `list_pages`，并与操作员核对同一张标签页。Chrome 可能再次显示授权窗。

拒绝或超时后核对浏览器窗口、PID、版本、系统进程检查权限和官方弹窗。重新连接时保留官方安全边界。通过 `browser migrate attach --detach` 撤销项目连接记录，并由操作员按需关闭官方调试，浏览器窗口可继续使用。

## 验证店铺登录并恢复任务

在项目运营窗口逐店进入已登记的平台入口，使用可见页面或已有 MCP 无障碍快照确认实际店铺身份、登录或验证提示和权限。发生跨域登录跳转时由人工在浏览器核实。使用项目已核对的 CDP 标签页 ID，区别于 MCP 工具显示的短数字 ID。

```text
python -m ecommerce_ops browser login-check
python -m ecommerce_ops browser login-check --store STORE --entry https://example.com/
python -m ecommerce_ops browser login-check --store STORE --entry https://example.com/ --state LOGGED_IN --tab CDP_TARGET_ID --observed --permission product-read
```

平台入口须在本地平台接入配置登记。仅传入店铺和入口会列出当前 URL 与登记入口完全一致的 CDP 标签页 ID。处理跨域跳转时，先在跳转前记录 ID，或通过 Chrome 的调试界面核对同一个标签页。状态可选 `LOGGED_IN`、`LOGIN_REQUIRED`、`VERIFICATION_REQUIRED`、`ACCESS_DENIED`、`UNKNOWN`。记录只使用实际观察结果，权限仅填写实际验证项。允许人工或已获授权的 Codex 在看过实际页面后记录。未观察的店铺显示 `UNKNOWN`。登录、设备验证和访问拒绝汇总到 `WAITING_FOR_HUMAN`，影响相关店铺的定时派发。人工核对正常后重新记录，再按现有队列规则恢复任务。

用 `browser migrate status` 查看项目内报告。完成后重新核对页面与 Profile，执行 `browser resume` 或对应队列 release 和 continue，使用当前 Codex 项目的 `list_pages` 核对 MCP。在实际运营窗口与人工确认同一浏览器。导入文件和迁移报告均留在 `.runtime/browser/`，由 Git 忽略。完整 Profile 和认证数据不属于业务备份。

Ubuntu Server 安装 GNOME、登录恢复及共享 Profile 快照见 [GNOME 工作站手册](ubuntu-workstation.md)。
