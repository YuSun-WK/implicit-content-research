# 2026-12-01 目录重组与验收记录

基准 main: 87311c53596ee5dde2b83f7683bf12ec35b6a923。历史审计来源 PR #82 / e19f7f0e126eaf166d2e926b463a2cad09d7adec；原始审计作为历史证据迁入，不视为当前服务器盘点。保留所有原 main 文件的内容或迁移后的对应版本，不导入旧实验代码及结果。历史根 README、窗口管理归档。

路径映射：00_project/{research_goal,progress,decision_log}.md → 00_management/research/；00_project/{workflow,data_schema}.md → 00_management/standards/；00_project/prompts → 00_management/prompts/；旧 window_management.md → 00_management/audits/legacy/；01_literature → 01_papers/literature；02_synthesis → 01_papers/synthesis；03_survey → 01_papers/survey。综述内部 R0–R8 保留。后续需要审查跨目录 Markdown 链接、脚本、Actions 和二进制表中的旧路径；历史固定 commit 链接不重写。构建测试通过前保留 Draft，不自动合并。

服务器实施未完成：不能把用户已删除文件的陈述当作现场检查。需确认真实进程、目录、空间、CLI/tmux 与通知支持，部署后用短任务、断开连接及失败案例验证。不得重建旧实验或重新下载。旧实验远程分支需要有 Git 删除权限的客户端执行，禁止强推或删除 main；PR 关闭不抹去历史提交。精确删除清单见后续资产清理记录。
