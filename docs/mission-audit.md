# 项目目标符合性审计

审计基线为远端 `main` 的 `a468ecc440826094173aac2626e10f186a8be6d8`，该提交的 Project tests 已通过。

| 范围 | 结论 |
| --- | --- |
| README、AGENTS、产品交付 | 已更新收敛分支的入口表述和过时的 main 合并条件。以独立目标文件和 Agent 规则明确默认运营、按需开发及授权边界。 |
| 项目岗位、业务 Skills | 九个岗位均援引 AGENTS.md。岗位指向实际运营及成果复核，学习流程根据真实工作沉淀经验。未发现要求持续开发的指导。 |
| 日常流程、持续运营入口 | 以确认的目标、业务任务、待办和授权周期为输入。既有入口支持空任务休眠和检查点续做。 |
| 浏览器与 Ubuntu | 现有指南服务于账号接入、运营操作、人工接管和现场验收。真人同屏、店铺接入、后台定时启用及多模型实测仍按原记录取证。 |

本次文档审计未发现实际业务必须通过开发解决的阻塞。现场待验状态沿用现有记录。 [产品交付状态](product-delivery.md) · [持续运营](continuous-operations.md)

## 目标保护

仓库规则要求项目所有者事先确认目标文件的具体变更。`.github/CODEOWNERS` 为目标、Agent 规则及所有者文件指定审核人。GitHub 的强制保护由 `main` 分支保护提供，要求普通写入者通过 Pull Request，并对受管文件取得代码所有者审核。仓库管理员保留绕过权限，使用管理员身份的 Agent 仍须遵循所有者确认规则。

当前生效状态可在 GitHub 的分支设置或 REST API 中核对。 [GitHub 分支设置](https://github.com/yabby-groups/ecommerce-ops/settings/branches) · [分支保护 API](https://docs.github.com/en/rest/branches/branch-protection#get-branch-protection)
