---
name: competitor-analysis
description: 对比竞品售价、配置和服务。
---

创客君哥等闲鱼业务做竞品、价格带或公开获客分析时，读取[闲鱼销售方法](../../../knowledge/xianyu-sales-methods.md)中竞品一行，按任务选用 competitors 或 reverse-engineer-marketing 的公开证据方法。

**适用与输入** 可比商品、变体、地区。

**执行** 采集可购买变体、运费、促销资格、售后和采集时间。拆开展示价、到手价与条件价。

**工具** 授权公开页面和 SQLite。

**权限** 遵循 AGENTS.md 和 workflows/permissions.md。平台能力按实证登记，首次接入状态为 UNKNOWN。

**验证与接管** 页面变体不明或采集受阻时暂停。用可回查证据记录结果或缺口。

**输出与经验** 竞品证据表和可执行差异。保存在项目本地，记录来源、时间与复核条件。
