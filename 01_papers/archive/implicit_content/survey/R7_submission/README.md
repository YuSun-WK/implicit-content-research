# R7 历史排版源码归档

R7 是正式 R8 综述之前的历史排版版本。R7 的过程性 PDF、图表检查册和参考文献页面截图已在 2026-12-04 仓库精简中删除；本目录仅保留可追溯的排版源码与文字 QA 记录。当前正式交付是同级目录 ../R8_submission/Survey_R8_Full_Rewrite.pdf。

## 源码与依赖

- source/build.cjs、source/check_pages.cjs：历史 R7 构建与检查脚本。
- source/numeric.csl、source/package.json、source/package-lock.json：引用样式与锁定依赖。
- 科学正文来源为同级 ../R5_full_draft/Survey_Full_Draft.md，并依赖其中的图、表和 references.bib。R7 不维护第二份科学正文。

## 历史重建（可选）

在仓库根目录运行：

```bash
cd 01_papers/archive/implicit_content/survey/R7_submission/source
npm ci
npx playwright install chromium
REQUIRE_PANDOC=1 npm run build
node check_pages.cjs
```

构建输出写入 R7 目录，但已不作为版本库交付文件；仓库的全局 .gitignore 忽略 PDF。若需保留重建结果，请在仓库外的临时 QA 目录保存。字体或浏览器版本变化可能改变分页，必须重新做视觉检查。

R7 只用于追溯历史排版过程；不再由 GitHub Actions 自动构建或提交。当前 R8 使用独立的只读 QA 工作流 .github/workflows/r8-readonly-qa.yml。