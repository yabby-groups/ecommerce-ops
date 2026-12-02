# 验收记录

运行 `python -m unittest discover -s tests -v` 进行自动测试。执行 `python -m scripts.smoke` 会使用官方 MCP 打开项目测试页、输入保存、取快照、截图、验证标签页、暂停、端口变化和 Chrome 重启后的 localStorage。它会重启项目默认 Chrome，请在专用验收 Profile 或没有手工任务时运行。

真人共用验收使用 `python -m scripts.fixture` 启动回环测试页。用户先在运营 Chrome 打开输出的 URL，输入自选非敏感文字并保存。已加载项目 MCP 的 Codex 先 list_pages，再读同一标签页的快照，修改样例并点击保存。用户确认可见，关闭 Codex 后继续操作。重开 Codex 后复用标签页，再重启 Chrome 验证样例保存。登录持久性由用户在授权店铺另验。

专项隔离验收比较全局配置和个人 Chrome 配置摘要，启动两个相互独立的项目副本，检查两份数据库、浏览器 Profile、PID、端口与任务，停止一份后复核另一份。对包含空格和中文的迁移路径重新 bootstrap。项目明确请求的写入与运行时、操作系统组件产生的写入分别记录。CI 结果和实机 GUI 结果独立记账。
