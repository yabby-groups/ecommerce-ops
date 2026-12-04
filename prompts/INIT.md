# 新电脑初始化

供 Codex 在现有项目会话中执行。收到对应的自然语言请求后，按下文直接调用适用入口、验证结果并交付回执。需要人参与时说明具体认证、授权或决策，以及随后如何续做。

从仓库的 `main` 获取项目。复制以下整段给以本仓库作为工作目录的 Codex。

> 读取 AGENTS.md、prompts/INIT.md 和 system-init Skill，识别当前系统和项目根目录，直接执行项目级初始化。复用兼容的系统基础环境，所有项目安装的依赖、MCP、配置、缓存及运营数据放在项目内。启动或复用人机共用 Chrome，实际调用 MCP 完成浏览器测试并执行 system-doctor。禁止修改全局环境。需要可信授权、登录、重启 Codex 或外部系统依赖时保存阶段状态，说明人工操作和恢复方式。输出真实 PASS、FAIL、BLOCKED、UNKNOWN 验收报告，直接执行初始化。

macOS/Ubuntu 运行 `sh scripts/bootstrap.sh init`。Windows 运行 `./scripts/bootstrap.ps1 init`。GUI 或浏览器权限尚未就绪时可追加 `--no-browser` 先安装项目依赖。按 docs/acceptance.md 继续验收。

专用 Ubuntu Server 26.04 LTS amd64 主机先执行 `bash deploy/ubuntu/bootstrap.sh --dry-run`，
按用户授权执行 `bash deploy/ubuntu/bootstrap.sh`。已有桌面可加 `--no-desktop`。
运行 `bash deploy/ubuntu/doctor.sh --json`，保留没有实际观察的验收项。
见 [工作站手册](../docs/ubuntu-workstation.md)。
