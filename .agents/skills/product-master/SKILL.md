---
name: product-master
description: 维护 SKU 主档、店铺刊登关系并生成字段差异草稿。
---

1. 按内部 ID 与 SKU 定位主档，规格、尺寸重量、币种成本、素材授权与认证使用原始资料。采购、仓库和平台库存按观察时间分别记录。
2. 用 `business record product_master` 保存主档。资料字段见 `docs/business-operations.md`。用已核实的店铺映射运行 `business listing-draft`，对比目标店铺上次记录，标注必填缺项和未核实价格。
3. 每个店铺单独交付字段差异和素材清单。正式刊登前重新核对身份、目标、字段及授权，结果以实际商品 ID 和发布状态为凭据。
