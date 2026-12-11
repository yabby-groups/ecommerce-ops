# 外部销售与营销方法来源

2026-12-11 从 GitHub 获取三个仓库默认分支的源码，按以下提交审查。此目录保留获准复制的原文和原许可证。项目调用入口为现有业务 Skills 及[闲鱼适配](../xianyu-sales-methods.md)。

| 上游与固定版本 | 许可证 | 处理结果 |
| --- | --- | --- |
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills/tree/0e8a5183e8c9837db26a5645cdb536912c548ceb) 2.14.59，`0e8a5183e8c9837db26a5645cdb536912c548ceb` | MIT，© 2025 Corey Haines | 保留 13 个 `skills/<name>/SKILL.md` 及选用的 Markdown 参考 |
| [122267881/xianyu-demand-operator](https://github.com/122267881/xianyu-demand-operator/tree/d8641d27053f360c7b9b70b0f1e9adedd0e03d82)，`d8641d27053f360c7b9b70b0f1e9adedd0e03d82` | 根目录 LICENSE 明确为 MIT，© 2026 122267881 | 保留根目录 Skill、三个参考文件、原许可证 |
| [donggeai/xianyu-skills](https://github.com/donggeai/xianyu-skills/tree/02819a3235c64a78e5193e38299e918ee908923a) 0.1.0，`02819a3235c64a78e5193e38299e918ee908923a` | README 和 pyproject 声明 MIT。该提交缺独立 LICENSE 文件及完整版权许可文本 | 来源与研究结论。其 Bridge 与已授权工具及数据访问范围冲突 |

## Marketing Skills 审查

| 实际目录（均在 `skills/`） | 依赖、数据与网络 | 店铺适用范围 |
| --- | --- | --- |
| `customer-research` | 可读公开评论、社区、调研和内部访谈。外部访谈或调查涉及客户数据 | 仅取公开需求信号和本地脱敏站内反馈 |
| `competitors` | 依赖可比规格及公开竞品信息。包含 SaaS 对比页模板 | 仅取比较维度和样本组织 |
| `cro` | `scripts/screen-counts.mjs` 通过 Node 读本地指定 HTML。原文也指向网页、表单和跨 Skill 路由 | 仅取页面摩擦诊断 |
| `copywriting`、`copy-editing` | 原文可读品牌资料，提及可选设计 Skill，包含网页转化文案 | 仅取客户语言、具体卖点、事实校对 |
| `pricing` | 可用价格访谈、付费意愿调查与定价对照 | 仅取同规格到手价、现有服务和价格假设 |
| `marketing-psychology` | 可输入受众及行为资料，无必需运行依赖 | 仅取降低理解和决策成本的方法 |
| `ad-creative` | 提及广告 CLI、生成服务、分析服务和 API 凭证。原目录含 HTML 模板 | 仅取静态首图构思及检视，使用已有授权实物图 |
| `analytics` | 提及 GA4、GTM、Mixpanel、PostHog、MCP 及报表集成，采集事件可涉及用户数据 | 仅取指标定义、口径、埋点概念用于解读平台现有报表 |
| `ab-testing` | 提及第三方样本计算器、实验平台及随机分流 | 本地计算。闲鱼以同商品前后观察为主 |
| `sales-enablement` | 提及伙伴工具、CRM、销售邮件、设计 Skill，可接触客户信息 | 仅取需求澄清、异议与输单复盘，站内处理 |
| `reverse-engineer-marketing` | Node 脚本访问目标站点、Wayback、SEC、crt.sh 等，可用 ScrapeCreators API Key 和 GitHub token，可写指定结果文件 | 仅取公开获客信号、证据强弱及硬件/平台案例 |
| `product-marketing` | 当前目录名称。上游会尝试读取或创建 `.agents/product-marketing.md` 并扫描项目及品牌资料 | 使用已有 `workspace/company.md` 和适用 SKU 证据，按需记本地定位 |

上游正文和选定参考按提交逐字保存，正文中的其他引用属于上游上下文。项目只执行[闲鱼适配](../xianyu-sales-methods.md)规定的方法。上游 `scripts/`、`tools/`、插件配置、HTML、测试材料及额外工具均未引入。所选方法无运行依赖、账号凭证要求或主动网络访问。更新时先审查目标 SHA、文件增删、外链、脚本、凭证和权限，再替换保留的文本。

## 闲鱼项目审查

- **xianyu-demand-operator** 的实际 Skill 位于仓库根目录。文档描述按付费任务找需求、组合候选、查供货及利润、写刊登、回答异议和七天观察。没有脚本、扩展、包依赖、外服地址或凭证读取逻辑。README 的安装命令可写入用户级路径，本项目只保留项目内资料。保留评分参考供审查，实际判断以兼容性、履约和贡献为准。
- **xianyu-skills** 的 `skills/xianyu-product-ops/SKILL.md` 组合 `xianyu-explore`、`xianyu-publish`、`xianyu-interact`。另有根 Skill 及 `xianyu-auth`。原方案依赖 Python 3.11、requests、websockets、CLI、`ws://localhost:9444` 和 Chrome 扩展，通过已登录会话访问搜索、刊登、消息和互动。扩展申请 `<all_urls>`、cookies、debugger、scripting 等权限，代码有读取 Chrome cookies 的 Bridge 命令。研究结论是用现有入口核验同规格价格、搜索词、公开买家信号以及浏览到咨询的差距。软件、账号自动化和原文留在上游。

三个源码仅执行 Git 获取和静态读取。平台观察及业务写入走既有 ego-browser、闲鱼卖家工作台、闲管家和 1688。业务数据和凭证留在授权的一方环境。
