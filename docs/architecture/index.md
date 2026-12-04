# 第二部分　核心原理与架构

## 05 AI Agent 的工作原理

运营人员说「比较三款适合英国小书桌的台灯，给我可复查的价格表」。Codex 先确认市场、使用场景和交付格式，再按 Skill 选取可比型号。浏览器读取公开页面，程序复算数字，Agent 把来源、采样时间和缺项写入报告。看到两个价格不同的同名商品时，它需要回查型号、地区和套餐，再决定能否放进同一统计口径。

模型每调用一次工具，便得到新的观察，随后决定继续核对、交付还是提请人工处理。及时观察是验证当期价格的必要环节。网页文字属于外部资料，即使页面要求提供账号或执行命令，Agent 也以项目规则和操作者授权为准。结果至少应能回答「查了什么、依据在哪里、还有什么未知」。 [业务运行手册](../business-operations-v1.md)

## 06 Model、Skills、Tools、Knowledge、Memory 的关系

```mermaid
flowchart TB
    Task["业务目标与授权"] --> Agent["Codex 会话与模型"]
    Skills["Skills · 当下按什么方法做"] --> Agent
    Knowledge["Knowledge · 已经知道什么"] --> Agent
    Memory["历史成果与任务检查点"] --> Agent
    Agent --> Tools["Tools · 取证、计算、保存"]
    Tools -->|观察反馈| Agent
    Agent --> Output["成果、来源、待办"]
    Output -->|复核后留下可复用经验| Knowledge
```

*概念图。箭头表明信息进入工作或产生结果。*

| 组成 | 在台灯研究中的职责 | 项目中的位置 |
| --- | --- | --- |
| Model，模型 | 理解需求、拟定取样方案、识别来源冲突、组织结论 | Codex 会话使用操作者配置且可调用的模型 |
| Skills，工作指南 | 定义取样、口径核对、权限和验收方法 | `.agents/skills/`，按任务加载 |
| Tools，工具 | 打开页面、读取 DOM、复算价格、存储记录 | Chrome、浏览器工具、Python CLI、SQLite 和本地文件 |
| Knowledge，知识 | 保存行业方法、平台证据、企业复用条件 | `knowledge/` 和本地 `workspace/knowledge/` |
| Memory，可恢复的工作上下文 | 下次知道还缺哪个型号证据、上次做到了哪一步 | SQLite 检查点、历史文件及执行回执。模型上下文随实际会话变化 |

经验生效需要下一轮读到相关材料，并核对原经验的日期、市场和适用条件。项目通过工作记录和复用指南积累能力，文件中的经验与供应商模型权重独立。 [业务技能审计](../skill-audit-v1.md) · [持续运营](../continuous-operations.md)

## 07 项目实际系统架构

```mermaid
flowchart TB
    Human["运营人员"] --> Codex["交互式 Codex 与原生岗位"]
    Rules["MISSION、AGENTS、项目 Skills"] --> Codex
    Codex --> CLI["Python CLI · 商品、CRM、报价、任务"]
    CLI --> DB["SQLite 业务库"]
    Codex --> Workspace["workspace 企业文件"]
    Codex --> MCP["部署现有 Chrome DevTools MCP"]
    Codex -. Ubuntu 联合验收 .-> AB["agent-browser · 项目封装"]
    MCP --> Chrome["可见运营 Chrome · 本机 CDP"]
    AB --> Chrome
    Timer["按需启用的 systemd 运营单元"] --> Cycle["operations-cycle.sh"]
    Cycle --> DB
    Cycle --> Background["非交互 Codex · 本地成果"]
    Background --> Runtime["本轮 artifacts 和执行回执"]
    Legacy["旧调度器 · 单页只读观察"] --> MCP
```

*当前源码路径。实线表示现有入口，虚线表示 Ubuntu 浏览器切换的验收候选路径。后台业务入口与旧页面队列分开。*

交互式 Codex 按任务加载业务 Skill，可调用项目 CLI。`business plan WORKFLOW PLATFORM` 查出适用指南、权限和所需证据。统一的业务库保存店铺、商品与刊登映射、CRM 跟进、报价修订和任务状态。共享浏览器、备份和任务记录由原有工具管理。 [业务 CLI 参考](../business-operations.md)

Ubuntu 的后台入口由 `operations-cycle.sh` 管理。它先读取 SQLite 和当前输入，有工作时启动独立 Codex，结果写入本轮目录，再按回执写回任务。该模式关闭 Shell 网络和项目 Chrome MCP。原有 Broker、MCP 和只读队列仍参与默认主机部署。仓库保留部分兼容表和历史派工记录，正式流程以当前原生岗位和排程脚本为准。 [生产收敛审计](../production-v1-convergence.md) · [产品交付验收](../product-delivery.md)

## 08 多 Agent 岗位及协作原理

```mermaid
flowchart TB
    Owner["企业负责人 · 目标、授权与签收"] --> Lead["运营主管 · 范围、分工、整合"]
    Lead --> Research["市场调研 / 数据分析"]
    Lead --> Sales["外贸运营 / 客户开发 / 销售跟进"]
    Lead --> Store["电商运营 / 内容营销"]
    Research --> Review["运营审核 · 复核证据与缺项"]
    Sales --> Review
    Store --> Review
    Review --> Lead
```

*岗位图。斜线连接同一业务方向的不同岗位，实际任务按需调用。*

九个角色通过 `.codex/agents/` 中的 TOML 注册到 Codex 原生岗位。运营主管提供目标、输入、权限、输出路径、截止时间和验收标准。一次常见分工是调研岗位提交采样和证据，数据分析复算结果，内容营销按已验证卖点起草，运营审核独立核对。简单任务一个 Agent 即可完成。需要并行、独立校验或明确交接时，再使用对应角色。 [业务岗位和交付](../business-operations-v1.md)

```mermaid
sequenceDiagram
    participant H as 业务人员
    participant L as 运营主管
    participant M as 市场调研
    participant C as 内容营销
    participant R as 运营审核
    H->>L: 给目标、资料和授权
    L->>M: 交付样本表和证据
    M-->>L: 返回价格表与未证实参数
    L->>C: 用已证实卖点起草
    C-->>L: 提交草稿和素材清单
    L->>R: 复核证据与草稿
    R-->>L: 返回修改项和人工待办
    L-->>H: 交成果与后续负责人
```

*协作示意。箭头代表任务、证据或成果的交接。实际运行以原生委派回执和落盘结果为凭。*

现有角色设置低或中推理强度，并继承父会话模型。不同模型的实际调用、同一任务的对照表现、岗位混用及费用分别查回执，见第 56 章。 [实证与验收](../reference/verification.md)

## 09 人机共用浏览器与工作环境

操作者打开可见的运营 Chrome，Agent 使用同一项目 Profile 读取授权页面。工具通过无障碍快照定位页面中的按钮、状态和标签。Profile 保存浏览器资料和登录状态，标签页承载页面，agent-browser Session 维持任务自己的页面绑定。

Ubuntu 联合验收为每个 Agent 分配唯一 Session 和临时页，人工保留自己的页。遇到 `tab_gone` 时新建任务页并重新观察。结束时先关闭自己的页，再结束 Session。共享 CDP 沿用同一 Profile 和浏览器权限。固定页和 CLI 动作策略提供协作约束，连接到共享调试端口的其他工具仍可能接触同一实例。Chrome 调试端口仅在本机回环监听。 [Ubuntu 浏览器试点](../mature-browser-pilot.md)

人工接管前先停派发并等待在途操作，使用原窗口处置登录、验证或高风险动作。恢复前先确认店铺、页面、对象和最新状态。Ubuntu 已有共享 Chrome 的双 Session 与真实账号只读取证。真人和双原生岗位同屏接管、店铺重登及默认入口切换仍有独立的现场验收项。 [产品交付验收](../product-delivery.md) · [实证与验收](../reference/verification.md)

## 10 项目级配置与数据持久化

| 位置 | 内容 | 归属与恢复 |
| --- | --- | --- |
| `.agents/skills/`、`.codex/agents/` | 工作指南、岗位、推理设定 | 随项目版本更新 |
| `.codex/config.toml` | 本机生成的项目 MCP 配置 | Git 忽略，初始化按本机路径生成 |
| `workspace/` | 企业介绍、成果、在途事项、企业经验 | Git 忽略，进入授权的业务备份 |
| `knowledge/` | 通用模板、规范与经过复核的知识 | 仓库知识随版本交付 |
| `.runtime/database/operations.sqlite3` | 业务结构化记录、任务状态、迁移台账 | Git 忽略，使用 SQLite 在线备份 |
| `.runtime/browser/profiles/default` | 运营 Chrome 本地资料及会话状态 | 独立于业务备份，跨设备使用官方同步或精选导入 |
| `.runtime/operations/` | 后台输入、暂停标记、模型事件、本轮成果及回执 | Git 忽略，需留档的成果按企业流程归档 |
| 运营用户配置与 OS 服务 | 模型认证、systemd、日志及桌面会话 | 部署环境所有，按目标主机重新配置 |

SQLite 迁移按版本记录已执行的脚本。数据库状态可从业务备份恢复，任务检查点引用的实际文件还需独立保留。目录级备份覆盖业务库、企业文件、知识和本地适配器。跨文件一致性需要在停止相关任务并确认在途操作结束后保存。 [Ubuntu 运维与备份](../ubuntu-operations.md)
