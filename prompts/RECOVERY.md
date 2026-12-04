# 恢复

供 Codex 在现有项目会话中执行。收到对应的自然语言请求后，按下文直接调用适用入口、验证结果并交付回执。需要人参与时说明具体认证、授权或决策，以及随后如何续做。

运行 doctor 并查看 .runtime/logs/init.json。若旧浏览器端口断开，尝试 browser status 后 browser start 复用已有项目 Chrome。若动态端口变化，保存 task 检查点并结束旧 Codex 会话，在仓库根目录开启新会话。核对 MCP 工具列表，重新列出标签页、读取快照并确认店铺和任务状态。task resume 将任务置于 reconcile。写入中断后先到平台核对结果。迁移到新电脑时重新 bootstrap，导入业务备份后由人工重新登录。
