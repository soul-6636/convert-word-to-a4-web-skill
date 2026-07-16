# Convert Word to A4 Web Skill

将 Word/DOCX 文档转换为可维护、可打印的 A4 HTML/CSS、Vue 或文档资源包模板。

## 能力

- 提取 DOCX 分节、页边距、表格网格、行列尺寸、字体、图片、页眉页脚和占位符。
- 生成静态 HTML 或 Vue A4 模板骨架。
- 处理固定表单、长文档分页、横竖版、签名印章和预览/打印一致性。
- 使用 Playwright 截图、溢出检查和 PDF.js 页数校验。
- 包含 `sqlite-docs` 报检资料、施工资料和一机一档网页化的历史经验。

## 在 Codex 中安装

将本仓库目录作为 Skill 安装到 `$CODEX_HOME/skills/convert-word-to-a4-web`，或直接复制仓库根目录内容到同名 Skill 目录。

安装后使用：

> 使用 `$convert-word-to-a4-web`，把这个 Word 转成 A4 网页模板，并完成打印和 PDF 验证。

详细流程、参考规则和脚本见 [SKILL.md](SKILL.md)。
