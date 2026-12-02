# Ubuntu 专用主机验收

| 项目 | 本次结果 | 证据或待测条件 |
| --- | --- | --- |
| 原项目基线 | PASS | macOS arm64 项目 .venv 下 8 项通过 |
| 升级回归和组件测试 | PASS | macOS arm64 12 项单元测试、Bash 语法检查和提交差异检查 |
| Windows、Ubuntu 回归 | UNKNOWN | 需相应平台运行同一测试 |
| 干净机一键、重复及中断重跑 | BLOCKED | 当前开发环境无 Ubuntu 26.04 主机 |
| Chrome、MCP 实际点击输入、远程断连重连 | UNKNOWN | 需目标机和第二台客户端 |
| 重启、实际任务、店铺报告 | UNKNOWN | 需目标机及已授权真实店铺 |
| arm64 部署 | BLOCKED | 本部署要求已核查的 Google Chrome Stable amd64 |

## 目标机记录

1. 在最小化 Ubuntu Server 26.04.1 amd64 运行 setup.sh --plan、默认交互部署、setup.sh --check。再次部署并记录 APT 是否跳过已安装包。在独立测试机中断中间阶段，用 --resume 重跑。在无 sudo 账户检查授权失败。
2. 双端观察测试用 Chrome。运行 `bash deploy/ubuntu/acceptance.sh --test-profile`。查看 .runtime/logs/mcp-smoke.json，补记人工看到的点击输入、人工输入后 MCP 同页读回以及远程重连现象。
3. 登录项目 Codex，登记测试店铺并打开经过核对的地址。插入两个定时读任务后继续队列。检查任务互斥、证据目录中的实际 tool calls、退出后 Chrome 持续运行及报告原始数据。
4. 接管时核对停止派发。释放后重新核对页面并恢复。用故障场景检查超时、有限重试、未知检查点和 Token 阈值。启动实际备份并验证校验清单，在隔离目标目录恢复 SQLite。
5. 重启目标机，检查 systemd、Chrome、VNC 和未完成任务。用第二台电脑测试可通过 SSH 隧道连接，以及 LAN 接口无 VNC/DevTools 监听。记录每项证据和 PASS、FAIL、BLOCKED 或 UNKNOWN。
