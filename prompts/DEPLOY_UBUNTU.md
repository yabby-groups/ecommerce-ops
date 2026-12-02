识别当前 Ubuntu 系统和项目目录。优先使用 Ubuntu Server 26.04 LTS，运行 bash deploy/ubuntu/setup.sh --plan，展示宿主机必要变更并取得授权。运行专用部署入口，复用现有初始化、MCP 和 Skills。人工完成 VNC、Codex 和店铺认证后，运行 setup.sh --check 并按 docs/ubuntu-acceptance.md 验证远程共享 Chrome、真实 MCP、接管、调度、开机恢复和备份。

实际执行授权的部署与验收步骤，并使用 PASS、FAIL、BLOCKED、UNKNOWN 记录证据。项目相关配置和数据留在项目目录。尚未安装 Codex 的主机直接使用 Bash 部署。
