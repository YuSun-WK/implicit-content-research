# 目录迁移路径与 R8 构建 QA（2026-12-01）

## 路径验收

PR #83 当前起点 `192044686b87f97006d00c13a566e7ddad358448`；历史 main 基准 `87311c53596ee5dde2b83f7683bf12ec35b6a923`。本轮检查活动 Markdown、CSV、JSON、YAML、Python、JS/CJS、HTML、TeX/Bib 与三个 Actions。修复 65 个文本文件中的 449 处旧路径引用，并单独修复一个原有损坏的相对 Markdown 链接；固定 SHA 的历史 commit 链接保持原路径。再次解析 371 个相对 Markdown 链接，缺失 0。未改科研结论或原始实验数据。

四个 XLSX 的 ZIP XML 与关系文件中发现旧路径共 1001 处（48、840、3、110）；只替换四个目录前缀并重写 ZIP 容器，工作簿分别可由 openpyxl 打开，内部旧路径残留 0。此项未对每个外部 HTTP 链接做网络请求；历史 PDF 不重写。`.gitignore` 增加新实验数据、缓存和权重规则，已跟踪综述 PDF 仍跟踪。

## Actions 与构建

`r7-typeset.yml`、`r8-typeset.yml`、`r8-full-rewrite.yml` 均只在特定历史综述分支的限定路径 push 时自动触发；R8 两个 workflow 还允许手动 dispatch。三个工作流均有 `contents: write` 并把构建 PDF/QA 自动提交回触发分支。当前整理分支的路径修改不会自动运行它们；本轮没有手动触发自动提交，也没有覆盖历史 PDF。

在隔离 detached worktree 按 R8 full rewrite 的源入口执行：`npm ci --no-audit --no-fund` 成功（8 个包）；`REQUIRE_PANDOC=1 npm run build` 到 Pandoc citeproc 完成，输出 50 条编号参考文献。Playwright Chromium 下载安装多次出现 30 秒超时与 `ECONNRESET`，构建在浏览器启动时报 `msedge` 未安装，退出码 1。现场未发现 Noto CJK 与 Poppler；没有安装系统软件。PDF 未生成，因此页数、图表、参考文献视觉排版、PDF 文本和最终构建路径均为 BLOCKED，不能宣称构建通过。复测需要可用 Chromium、Noto CJK、Poppler，再在隔离 checkout 执行 workflow 中的 `npm ci`、`playwright install chromium`、`REQUIRE_PANDOC=1 npm run build`、`node check_pages.cjs` 与 `pdfinfo/pdftotext` 核验。

## 限制

历史固定 SHA 链接指向原 commit 的旧目录，保留其出处正确性。GitHub `blob/main` 链接已更新为目标目录，但 main 在 PR 合并前仍是旧布局；在 PR #83 中应按本分支预览。XLSX 修改局限于 XML 字符串和外链，不保证第三方表格程序的全部功能；四本工作簿已通过 ZIP 完整性及 openpyxl 读取测试。
