# 升级

供 Codex 在现有项目会话中执行。收到对应的自然语言请求后，按下文直接调用适用入口、验证结果并交付回执。需要人参与时说明具体认证、授权或决策，以及随后如何续做。

读取 AGENTS.md 与 system-init。以审查后的 `main` 提交为升级目标。Ubuntu 专用主机使用 `bash deploy/ubuntu/upgrade.sh --apply <reviewed-main-revision>`。先用 CLI 备份业务库，检查提交和依赖锁文件，保留当前 Profile 和已执行任务检查点。运行 bootstrap 的 upgrade 命令，检查迁移及合并结果，按需重启 Codex 并验证实际 MCP 工具。失败时记录阶段，使用 rollback-config 或显式 restore 回滚相应数据。
