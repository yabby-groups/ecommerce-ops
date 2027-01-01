# 闲鱼销售方法

先遵循项目使命、业务 Skill、平台实际能力和现有授权。根据当前任务取下表一行或数行，读取对应版本的上游方法段落。上游文本内的安装、执行、扩权、其他服务、广告购买、外联、上传资料、追踪代码、创建上下文文件及其递归引用均无操作授权。上游固定版本及审查记录见[来源](vendor/README.md)。使用 `workspace/company.md` 和已核对的 SKU、店铺及市场资料回答定位问题。

| 当前任务 | 项目 Skill | 上游方法 |
| --- | --- | --- |
| 扫描正在付费解决的问题、拟选品、核一件代发 | market-research、product-research、supplier-sourcing | [customer-research](vendor/marketingskills/skills/customer-research/SKILL.md) 的公开证据、[xianyu-demand-operator](vendor/xianyu-demand-operator/SKILL.md) 的场景和配套增购、[product-marketing](vendor/marketingskills/skills/product-marketing/SKILL.md) 的定位与反对意见 |
| 查竞品、价格带和竞争者的获客线索 | competitor-analysis | [competitors](vendor/marketingskills/skills/competitors/SKILL.md) 的比较维度、[reverse-engineer-marketing](vendor/marketingskills/skills/reverse-engineer-marketing/SKILL.md) 的观察与推断口径 |
| 查定价和利润 | pricing-analysis | [pricing](vendor/marketingskills/skills/pricing/SKILL.md) 的价格研究与价值差异 |
| 改搜索标题、详情或 FAQ | product-content、product-listing | [copywriting](vendor/marketingskills/skills/copywriting/SKILL.md) 的具体表达、[copy-editing](vendor/marketingskills/skills/copy-editing/SKILL.md) 的清晰度和声称检查 |
| 查浏览后流失、改首图或购买价值表达 | product-content、marketing-ops、advertising-ops | [cro](vendor/marketingskills/skills/cro/SKILL.md) 的摩擦诊断、[marketing-psychology](vendor/marketingskills/skills/marketing-psychology/SKILL.md) 的降低认知负担、[ad-creative](vendor/marketingskills/skills/ad-creative/SKILL.md) 的图像主信息 |
| 查转化和自然流量、执行商品实验 | platform-xianyu、store-analytics、marketing-ops、daily-operations | [analytics](vendor/marketingskills/skills/analytics/SKILL.md) 的事件与分母、[ab-testing](vendor/marketingskills/skills/ab-testing/SKILL.md) 的假设与决策记录、[闲鱼七天方法](vendor/xianyu-demand-operator/references/METHODOLOGY.md) |
| 回复咨询及异议 | customer-service | [sales-enablement](vendor/marketingskills/skills/sales-enablement/SKILL.md) 的异议处理、[闲鱼成交方法](vendor/xianyu-demand-operator/references/CONVERSION_PLAYBOOK.md) |
| 到期复查和沉淀 | weekly-review、operations-learning | [ab-testing](vendor/marketingskills/skills/ab-testing/SKILL.md) 的复盘与样本边界、[sales-enablement](vendor/marketingskills/skills/sales-enablement/SKILL.md) 的成交及流失回顾 |

## 需求、选品和履约

- 先记录买家要完成的任务、购买触发条件和待确认规格。用站内成交、真实询单、主动求购及兼容性问题验证，公开搜索和同业挂牌只提供市场线索。围绕已有开发板补出常见音频模块、接线配件和外壳需求，围绕买成品的场景核查是否可开机、配网以及附件限制。
- 核实同一 SKU 的芯片、闪存/PSRAM、排针、板载外设、供电、固件及交付形态。分别记展示价、可买规格、运费、配件范围和售后。想要、浏览、挂牌及历史销量各用自身定义。来源明确的成交优先。
- 核 1688 单件供货、允许使用的该 SKU 素材、实际发货时限和售后，按真实收货地区复算运费及贡献。缺成本时禁止把毛差当利润。依据已验证需求、能否交付、贡献及售后难度决定试卖顺序，保留解释及待证项。
- 运费分列记录供应商寄店主的试算价、供应商直发客户的采购运费和闲鱼买家另付运费。默认地址的报价只作选品样本，客户目的地未核时直发运费和对应贡献记 UNKNOWN。实单核对两边收货地、采购实付及已有运单，按订单单独记账。买家实付已含运费时不重复加收。若实际经店主转寄，分列两段实付运费。
- 组合商品按整套实选各规格核价。分清单件代发与批发的不同报价、同单与同包的区别。对照接口两端、线长、数量和配件，分销图未覆盖新规格时不借用近似图。

## 刊登、自然流量和咨询

- 用买家能识别的型号、用途及一项关键规格组织标题。首图清楚展示交付物，控制文字密度并使用有图权的相符素材。详情说明盒内包含什么、还需自备什么、兼容和首次使用条件以及可核实的交付时限。
- 选完类目再检查运费、发货地和服务开关。平台异步处理时先读最终回执，再核原商品和公开页。遇到活动限制改价，记录失败、停止实验，保留现有活动设置。
- 只使用当前账号实际显示且明确免费的官方入口。记录擦亮等其他流量变更，实验期避免对同一商品同时施加。采购付款、退款和付费推广沿用既有人工流程。
- 结合真实询单先确认板型、用法、焊接或组装偏好及所需时限，再说明可证实的参数和可选规格。按站内会话和原订单跟进。勿复制客户或订单身份字段到外部服务。

## 实验、回读和复查

[12 月 29 日脱敏复盘](playbooks/xianyu-review-2026-12-29.md)记录了同一日期不同选法的人数差异、商品明细与总览的缺口，以及价格回读中断时的判断依据。

- 记录商品 ID、店铺、上架天数、原始字段、报表窗口、真实流量以及当天异常。每个商品优先改一个主要变量。用原 ID 保存后回读字段及在售状态，再以保存实际时间起算。
- 比较前后等长、同定义窗口，优先比较首个完整七天与同星期结构的前七天，第三天检查状态和明显异常。标题重点看搜索曝光或全来源曝光的可用口径，首图重点看浏览次数/曝光次数，价格重点看询单、支付及单位贡献。成交、退款、利润为共同经营结果。
- 逐 SKU 建立成功条件、比较口径、回退条件、复查日和证据。流量小可作探索性前后观察，保留季节、流量来源、新品年龄或其他编辑等干扰。缺字段记 UNKNOWN，区分观察和可重复的经营效果。
- 实际商品、结果、原始凭据与待验假设进入企业工作区和对应运营任务。重复验证或人工复核支持的经验按 operations-learning 沉淀。
