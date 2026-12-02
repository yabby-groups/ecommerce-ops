# 运营计划模板

每次调度绑定一个已人工核对的店铺和一个已有标签页。按店铺角色验证可读页面后，选择实际需要的条目。安装后的队列初始为空。

| 任务类型 | Skill | 输入示例 | 周期建议 |
| --- | --- | --- | --- |
| store | store-analytics | 当前统计周期的流量及成交 | 每日 |
| orders | order-manager | 待发货与售后异常计数 | 每日 |
| service | customer-service | 未处理事项计数及分类 | 每日 |
| inventory | inventory-manager | 低库存条目及观测时间 | 每日 |
| products | product-content | 根据当前商品信息草拟优化点 | 每周 |
| market | market-research | 汇总当前可见类目趋势 | 每周 |
| competitors | competitor-analysis | 核对页面上的公开价格或配置 | 每周 |
| marketing | marketing-ops | 汇总在途活动数据 | 每周 |
| daily | daily-operations | 根据已打开的数据汇总页撰写日报 | 每日 |
| weekly | weekly-review | 根据已打开的数据汇总页进行周度复盘 | 每周 |

需要多个页面的任务可创建多个已核对的观察任务。单个定时任务处理当前绑定页。授权上架、消息发送、订单处理等操作继续通过原工作流。
