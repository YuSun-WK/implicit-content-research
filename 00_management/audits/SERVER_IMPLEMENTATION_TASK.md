# ResearchOps V1｜服务器实施及迁移验收任务

用户已确认五目录结构、统一服务器路径与运行/通知/清理规范；不再重复询问已确定事项。仓库重组 Draft PR #83；本文件为待实施任务，不是部署成功记录。

## 1. 只读现场检查
在目标服务器使用本人权限，先核验 `/home/ubuntu/data/my_project`、旧目录、本人进程及 tmux、GPU、磁盘、环境、Codex 版本和实际支持的 resume/通知机制。不得打印凭据、访问其他用户私有目录、停止现有任务或假定所有旧数据已消失。用户已明确不恢复旧实验，不重新下载旧数据和模型。记录实际可用资产，未知标 UNKNOWN。

## 2. 部署
采用 `/home/ubuntu/data/my_project/{projects,datasets,models,researchops,registry}`，公共 datasets 为复数。创建安全空目录前核验已有对象类型、权限和 realpath；不覆盖已有文件。同步 AGENTS.md 和已批准规范，验证不同工作目录中 Codex 实际读取全局规范（必要时明确入口或使用其版本支持的全局配置）。注册表仅登记实测资产；新项目、数据集、重要实验名称必须获得用户确认，内部技术文件固定命名。

实现最小通用工具：preflight、smoke test、launch、status、validate、notify、publish、cleanup。正式运行使用独立 tmux、启动健康检查后返回，不能持续 LLM 轮询。记录准确命令、Git SHA、worker 退出、原始日志及终态；区分失败、超时、中断与成功。禁止伪造通过。Python 任务和 Codex 分离，实际验证退出 Codex/断开 SSH 后短任务仍继续；测试成功、失败、超时、重复通知、重连与清理边界，不碰现有 GPU 实验。

用户 Windows 桌面通知和 Codex 自动通知均需要实现并测试。Windows 客户端未连接或 CLI 缺支持时明确 BLOCKED，保留持久事件与人工 resume 备用，不盲目向 tmux 输入命令。未经批准不安装系统软件、不启用长期服务。清理仅按已批准 allowlist 删除本轮可再生临时文件，无依赖且验收/远端核验完成才执行；保留正式实验记录、共享资源、清理记录。不得删除其他用户文件、跟随软链接删除目标或宽泛递归删除。

## 3. GitHub 路径与综述构建验收
在隔离 checkout 获取 PR #83 的当前 head。迁移初始提交 13090e9b4ed6aba51a360ff0b0cae22e039e905b；原 main 基准 87311c53596ee5dde2b83f7683bf12ec35b6a923。已核验 215 个原始文件均有映射，207 blob 不变、8 更新路径；后续修改以实际 diff 为准。
- 全量扫描活动 Markdown、CSV、配置、脚本和 Actions 的旧路径，包括相对链接；按目标位置修复，保留固定历史 commit 链接和历史证据原文，不改科研结论。检查二进制表中的路径引用并记录处理限制。
- 综述 R0–R8 内部结构暂保留。核验 .github/workflows 中的构建入口、触发条件、当前分支策略和自动提交行为；不得覆盖历史 PDF。使用隔离目录或 read-only QA workflow 验证 R8 当前源码构建（参考现有 r8-full-rewrite.yml 的 Node 24、pandoc、Noto CJK、poppler、npm ci、Playwright Chromium；先确认依赖已安装/安装授权）。核验页数、图表、参考文献、文本和构建路径，报告实际结果。未经测试不宣称可构建。不得自动合并 main。
- 完善 .gitignore 的新路径与敏感/大型产物规则，但保留原有已跟踪综述文件及合法的实验产物。验证统一规范与本地/远端注册表无冲突。

## 4. 旧实验清理（用户明确授权删除旧实验项目）
新目录不导入旧实验。PR #79 MSSBench 与 #75 SIJA pilot 已关闭，#80 ASIMOV 和 #81 EMBGuard 原已关闭。使用有授权的 Git 客户端重新读取 `git ls-remote --heads origin`，核对仓库、当前远端 SHA、PR 与分支用途。以下为此前确认存在的实验分支候选：
- experiments/h1-k0-triggerbench-20261106
- experiments/h1-k3-review-prep-20261117
- repro/trace-aaai2026-20261119
- repro/vlsu-original-20261119
- repro/thinkingguard-full-20261119
- repro/mssbench-multiagent-20261119
- experiment/sija-post-reconstruction-gap-20261117

ASIMOV、EMBGuard 的 PR head 名分别是 research/asimov-shortlist-safety-20261121、research/embguard-shortlist-external-20261124；此前未在可见分支列表发现，重新核验后如确实存在且仅为旧实验，可按同样规则删除。不得重建已不存在的分支。先检查每个分支的独有文件，若夹杂独立文献精读或 NO-GO 研究结论，先提取必要结论（不保留旧实验代码或产物），核对 provenance；不确定范围则标待审查，不擅自删研究资料。只对明确属于旧实验且无需保留的分支使用精确 `git push origin --delete <branch>`，不使用通配符、force push 或 history rewrite。记录删除前 SHA、命令退出状态及删除后 ls-remote 复核。不要删除 main、新整理分支、文献/综述分支、PR #82 审计分支和研究规划/审计分支。历史 PR/commit 不保证永久消失。其他已合并历史分支的清理不在本轮自动执行范围。

## 5. 交付
在 PR #83 的整理分支补充路径审计、构建 QA、服务器实施与测试报告、分支清理登记、未通过项及恢复步骤，存于 00_management/audits/。只提交合规轻量记录，不上传凭据、原始数据、模型、原始私有会话、私有绝对路径或未授权内容。保留 Draft；明确哪些步骤完成/失败/阻塞，不启动正式研究实验，不合并 main。