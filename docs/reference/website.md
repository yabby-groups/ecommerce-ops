# 官网维护

在 Ecommerce Ops 项目中打开 Codex，说明要更新的内容或要核查的页面。

| 可以对 Codex 说 | Codex 交付 |
| --- | --- |
| 帮我更新产品官网 | 核对现有内容与实际证据，更新页面并检查移动端阅读 |
| 把最新项目能力更新到文档 | 核对证据，更新能力状态和适用条件 |
| 重新生成白皮书 | 重建 PDF 并核验目录、书签与链接 |
| 检查官网是否正常 | 核验公网版本、主要入口、下载和证书 |
| 发布最新文档 | 检查公开范围，构建并通过现有发布工作流上线 |
| 检查为什么网站无法访问 | 对照发布记录、域名状态、DNS 和 HTTPS 定位故障 |

## Codex 和授权维护人员

构建入口为 `bash tools/docs/build.sh`。MkDocs 只接收 `tools/docs/public-files.txt` 中列出的页面和静态资源。更新清单前逐页读取内容，对截图检查像素与元数据。原始业务资料与主机验收日志留在受控位置。

GitHub Actions 的 Product documentation 工作流在 PR 构建和审核，主分支构建通过后使用 Cloudflare Pages Direct Upload。发布身份使用仓库 Secrets 中的 `CLOUDFLARE_API_TOKEN` 与 `CLOUDFLARE_ACCOUNT_ID`。Pages API 凭据仅需目标账户的 Pages 编辑权限。域名绑定在 Cloudflare 项目中单独管理。

构建或上传失败时，检查工作流对应步骤及上传的站点产物。修正后重跑工作流。公网内容异常时，可在 Pages 的生产部署记录中回滚到上一版，再核对下载中心的版本记录。
