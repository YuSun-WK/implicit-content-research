# ResearchOps 统一规范（V1，2026-12-01 用户确认目录及工作流）

## 目录与命名

服务器 /home/ubuntu/data/my_project/ 下统一 projects/、datasets/、models/、repositories/、researchops/、registry/、AGENTS.md。主 GitHub 科研知识库工作副本置于 repositories/implicit-content-research/；不再使用旧 project/，不新增顶层 tmp/。临时 QA 在 researchops/ 内建立明确目录，证据归档后精确清理。数据集目录为复数 datasets，按数据集与固定版本共享；项目可用 data/ 下软链接，解析 realpath 后只读使用，不允许清理脚本跟随软链接删除目标。项目、数据集、重要实验名称先提出英文小写下划线名称供用户批准。项目内部 src/、configs/、scripts/、tasks/、runs/、checkpoints/；Run ID 唯一，失败重试新 ID。注册表的共享 ID、版本、相对路径以 GitHub 为准，服务器实际可用性、绝对路径、运行状态以本地验证为准，不双向覆盖。

## 运行门槛

1. Preflight：Git SHA/dirty 状态、任务配置、数据及模型固定版本、GPU/显存、磁盘、依赖、现有任务资源占用、输出路径。严禁未经批准重复下载、占用他人资源或改写共享文件。单次预算遵循任务明确上限；默认研究约束为单卡 16–20 GiB、单次不超过 6h，预计超出先说明，不随意设置超时。
2. Smoke Test：实际加载模型、走完整 pipeline、输出可解析、验证样本数；推理默认 5–10 个代表样本，训练 2–5 个真实 optimizer step（含反传、梯度、显存、保存），规模按任务调整。独立目录，不计正式指标；记录 smoke_test.json。失败必须修复重测，不得直接启动正式实验。
3. 正式启动：固定实际执行的代码 SHA、环境、参数、seed、输入输出和预期样本数，写 run_manifest.json。每个正式 run 独立 tmux，runner 捕获进程和各 worker 的退出码；不得只通过 Codex 持久命令会话运行长任务。
4. Startup health：确认模型已加载、首批有效样本或 step 完成、日志和显存正常，无立即退出；不是仅检查 tmux 存在。有限等待、若阻塞则明确状态；确认通过后 Codex 返回 Run ID、状态文件路径、查询方式及恢复说明，不再持续轮询。
5. 终态：原子写 terminal_status.json，记录 RUNNING/SUCCEEDED/FAILED/INCOMPLETE/INTERRUPTED/TIMED_OUT/UNKNOWN，保存实际耗时和原因；进程退出 0 不等于科学成功，验证预期样本、输出完整、worker 退出、指标可复算。服务器重启/SIGKILL 后若未写终态，恢复检查标 UNKNOWN/INTERRUPTED，禁止伪造成功。

## 通知

同一终态事件分别通知 Windows 用户（弹窗与声音）及指定 Codex 会话。优先验证已安装 CLI 正式恢复或任务投递能力，不假设某命令存在；通过非 LLM 事件/低成本监视器实现，持久队列、幂等 event_id、重试与确认记录。无支持时提供可复制的人工 resume 指令，不把通知发送当成任务已处理。Windows 离线后补发。先用安全的短任务端到端验收，未验收前不宣称自动通知可用。

## 上传与清理

04_experiments/<project_name>/tasks/<task_id>/TASK.md 保存任务；src/、configs/、scripts/ 保存精确运行版本；runs/<run_id>/ 保存 run_manifest.json、smoke_test.json、terminal_status.json、metrics.json（适用时）、原始步级/样本指标、可合法共享的预测及标签、脱敏日志、失败记录、validation_report.json、artifact_inventory.csv、REPORT_zh.md、cleanup_report.json。记录依赖和模型/数据版本、命令及 hash；不上传原始图文、模型权重、checkpoint、凭据、未经授权内容；无法上传的产物标记原因/本地相对路径/哈希。失败、阻塞亦需报告，不伪造指标。活动项目分支及 PR，核验远端 SHA/文件后才清理；同一项目阶段尽量复用既有分支和 PR。合并需满足仓库规则和用户授权。

清理采用显式 allowlist：仅本次可重建缓存、临时文件、已验证替代的中间产物、无下载者的残缺文件、已保留证据的 smoke 临时输出；先列清单，检查 realpath、PID/锁、依赖和可恢复性，禁止跟随软链接，禁止宽泛 rm -rf/git clean。正式指标、代码、日志、预测、任务、共享数据/模型、整项目、历史 GitHub 分支不得自动删；checkpoint 只有任务已批准的保留策略才可删。清理记录文件、理由、字节数、跳过项，更新注册表并将 cleanup_report 纳入同一 PR。用户要求删除历史项目不是未来自动删除所有科研记录的授权。

## 落地状态

本规范是批准的目标，不是服务器部署证明。运行工具、Windows/Codex 双通知、全局规范加载和 GPU/SSH 断开验收必须实测；见迁移审计。未通过不得在正式实验启用自动执行/删除。

## V1.1 通知生命周期与文件节制

- `notifications.windows_ack` 必须由正式任务显式设置为 `DISPLAY_REQUESTED` 或 `USER_CONFIRMED`；前者仅表示 Windows 已请求显示，不证明用户实际看见。人工 QA 使用 `USER_CONFIRMED`，日常任务不要求逐条人工确认。Codex 仅以匹配 event_id 的 `CONSUMED` 回执为完成。
- 通知事件、Windows ACK 保留在 Samba 队列；run 内保留终态、通知事件、消费回执及审计。`researchops.py notification-maintain` 默认 dry run，只有合法终态、双端规定回执、结果审计、GitHub 归档核验（合成 QA 为证据归档）、无其他任务引用及默认 7 天保留期全部满足才清理队列事件与 ACK。失败与异常保留。SQLite 单文件保留轻量去重摘要；已清理 event_id 拒绝重新入队。正式研究文件的 `cleanup --apply` 禁令不变。
- 可在批准任务的通知配置中指定服务器本地 `maintenance_config`，使后续通知及归档核验时顺带执行轻量清理；没有新事件时可手工运行同一子命令。未安装常驻清理进程或定时服务。保留期与依赖索引在本地 registry 配置；删除前检查软链接、打开文件与时钟异常。
- 创建新目录、重复 clone、下载或生成同类报告前先查 registry、现有路径与 worktree。临时文件使用明确路径；任务完成后核对可再生性和依赖，正式结果归档且远端核验后执行清理检查。日志限量或轮转。不得为了整理目录迁移共享 Samba 路径或正在使用的科研文件；正式数据与证据验收前不自动删除。

## GitHub 协作与文件生命周期

`main` 是已确认科研知识的正式入口。低风险且已定稿的阅读卡、文献元数据、进度、数据集说明和导航，可在任务授权及分支保护允许时直接更新 main；新实验、重要科研结论、重大工具或目录变更、未完成综述和大量删除使用项目分支及 PR。代码合并与科研运行启用分别验收，合并不解除 GPU smoke、正式自动运行、正式科研文件自动删除或多 worker 限制。

Chat、Work 与 Codex 写入前均核对目标分支、远端 SHA、工作区、已有活动 PR、目标文件及并发修改；发现冲突先核对差异并保留双方有价值内容，禁止 force push。一个活动项目优先使用一个分支、一个开放 PR 和连续 Commit；并行实验需说明隔离原因。交接记录仓库、项目、分支、SHA、任务文件、结果目录、阶段、审查及合并权限，复用已有任务记录。

先更新现有权威文件，再考虑新建同用途报告。持续报告使用稳定文件名；独立实验轮次的原始指标、失败证据和精确配置必须独立留存。任务完成后核对 main 首页、必要证据、PR 状态及分支独有提交；合并后验证 main 和远端文件，再删除无独有内容及无依赖的分支。历史 PR 留作 Git 审计记录。GitHub 不收原始数据、模型权重、checkpoint、凭据、缓存、依赖目录及无独有价值的临时草稿。
