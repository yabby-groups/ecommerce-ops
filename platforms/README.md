# 平台接入

复制 template.toml 到 local/<平台>.toml。填入官方后台入口和规则链接，经用户允许后在项目 Chrome 登录。按实际快照记录店铺识别和登录判断、入口、字段映射、语义定位、跳转后验证及权限。每个 PASS 写明验证日期、浏览器页面证据、范围及失败条件。以 UNKNOWN 开始，先验收一条真实只读流程。拓展到淘宝、拼多多、抖音、闲鱼、京东、Amazon、eBay、Shopify 或 WooCommerce 时沿用相同规范。

金额以整数最小货币单位记录，并标明 ISO 4217 币种及指数。记录源时区和区间，观察时间统一为 UTC。引用平台对象的原始业务 ID，历史记录将时间窗等稳定维度加入记录键。来源只存脱敏路径、报表名或证据引用。

`registry.json` 登记平台与分类。以 `business catalog` 或 `business platform PLATFORM` 查询，目录能力默认 UNKNOWN。模板继续使用 `template.toml`，本地适配器只包含已确认地址及字段。当前店铺的操作证据使用 `business record-capability`，新业务排程要求同市场、账号、店铺、操作及 URL 的实机读取证据。新平台优先完成 [接入流程](../docs/business-operations.md)，再新增专属指南。
