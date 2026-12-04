# 文档构建与维护

线上阅读使用 MkDocs Material。PDF 从同一套 Markdown 的静态页面排印。Mermaid 本地运行，SVG 与截图随项目维护。文档构建依赖独立锁在 `tools/docs/`，生成站点和 PDF 保存在忽略提交的 `.runtime/docs/site/`。

## 本地构建与预览

在项目根目录运行下列命令。文档工具需要 uv、项目支持的 Node.js 24、Chrome 或 Chromium，以及可用的简体中文字体，例如 Noto Sans CJK SC。Linux 可设置 `DOCS_CHROME` 为 Chromium 或 Chrome 可执行文件绝对路径。macOS 默认使用系统 Google Chrome 应用。构建使用独立浏览器配置目录。

```bash
bash tools/docs/build.sh
python3 -m http.server 8766 --bind 127.0.0.1 --directory .runtime/docs/site
```

浏览器访问 [本地文档预览](http://127.0.0.1:8766/)。下载文件在 `.runtime/docs/site/downloads/`。单独重建网页后需要重新导出 PDF，网页构建会清理站点目录。修改图示可直接编辑 Markdown 中的 Mermaid 或 `docs/assets/` 中的 SVG。

## 维护规则

| 变化 | 核对范围 |
| --- | --- |
| 安装脚本、浏览器接入或服务单元变化 | 架构与技术手册、能力表、对应真实截图 |
| Skills、岗位和工作流变化 | 用户步骤、案例流程、权限或检查点说明 |
| 实测记录或上线状态变化 | 能力表、对应主机和提交、来源与原始回执 |
| 产品说明文字变化 | 对照 MISSION.md，检查网站与两类 PDF |
| 公开数据和截图更新 | 保留日期、样本口径及来源，清理认证和企业资料 |

提交前执行构建检查，核对移动端、图表、截图、PDF 目录及中文字体。保留已有历史报告及其日期。产品根本目标以项目所有者维护的原文为准。 [项目使命](https://github.com/yabby-groups/ecommerce-ops/blob/main/MISSION.md)

## 版本和下载

在仓库 GitHub Actions 中打开 **Product documentation**，选择所需提交的成功运行。在 Artifacts 下载整个网站包或 PDF 包。产物名包含完整 Git 提交，包中的 `downloads/version.json` 或 `version.json` 记录版本、提交和工作区是否有本地改动。解压网站包后可用前述本地服务浏览，站内下载与搜索随包离线使用。构建依赖、浏览器临时目录和产物均与业务运行分开。

| 方式 | 适用情况与取舍 |
| --- | --- |
| GitHub Actions artifacts | 当前交付入口。沿用仓库的访问控制和产物保留期，每次构建可追溯到提交 |
| GitHub Releases | 适合需要长期留存的批准版本，可上传两份 PDF 与版本清单 |
| GitHub Pages 或已有静态托管 | 适合用固定网址阅读和搜索。发布前确认可访问范围、账号权限和更新方式 |

当前工作流生成静态网站和 PDF 下载包。公开发布与托管配置由所有者决定。

公网发布、DNS 验收及恢复见[官网维护](website.md)。
