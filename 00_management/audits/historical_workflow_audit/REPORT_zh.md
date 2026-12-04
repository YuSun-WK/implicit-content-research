# Codex CLI 历史科研实验工作流审计

日期：2026-11-26。范围：目标服务器 sunyu 上本人可读的 Codex 会话、Shell 历史、实验目录，以及 YuSun-WK/implicit-content-research 的代表性实验分支和 PR。本次调查只读，没有重新训练、推理或更改历史实验。证据编号见 [证据登记](evidence_registry.csv)。

## 方法与统计口径

当前主机即目标服务器，网卡含 192.168.191.243，无需重新 SSH。[E011] 识别 ~/.codex/sessions 内 81 个 JSONL，按事件时间截取 2026-11-26 之前的工具调用，避免把本次审计命令算入历史。只提取科研相关命令、会话 ID 和退出码，不复制完整会话或读取凭据。[E012] 同时检查 Shell history、当前 tmux pane、项目 Git 状态、私有产物与远端 PR 文件。历史会话所见是下限；未找到的机制只能说在已读取记录中未发现。命令调用次数可能包含同一实验的重试，不能当作实验次数。[E012,E013]

## 实际工作流

Chat/GitHub 提供任务文档；Codex 在 /home/ubuntu/data/project 下的多个长期工作目录读取或更新仓库，通过 exec_command 执行 Python、Shell 和 Git 命令。长命令常获得 Codex 统一命令会话 ID，再经 write_stdin 轮询；部分 Shell 用 & 并行启动 worker 并 wait。当前七个科研 tmux pane 的前台程序是 codex，说明用户的 CLI 本身运行在 tmux 中，不能推出每个 Python 实验由独立 tmux 托管。[E012,E013,E015,E016,E017]

历史工具调用中匹配 git fetch 108、pull 28、clone 15、worktree add 14、status 529、diff 355、明确 git add 152、commit 148、push 71 个命令字符串；git add . 与 force push 均为 0。次数不是成功执行数。实践既有长期复用，也有重复副本：TRACE 至少有 trace-stage0 和 implicit-content-research-trace 两个 Git 工作目录，VLSU/H1 还有仓库外工作目录。[E014,E019] 未逐次对齐运行代码 SHA 和提交，故不能认定每次实验启动前都固定了代码版本。提交作者也不能证明具体命令是谁输入。已读命令中没有 gh pr create，当前 gh 也不在 PATH；PR 的存在不能证明由 Codex CLI 输入了创建命令。没有查到 force push 或直接向 main 提交的匹配命令，但这不是对全历史的排除。

## 三条可核查的启动到上传证据链

1. TRACE MultiOFF：2026-11-21，stage2_train.py --phase formal 前台命令含 timeout 21540s。Seed 42 获统一命令会话 92493，两次 write_stdin 后 10:22:07 exit_code 0；Seed 121 会话 23469，四次轮询后 11:32:41 exit_code 0。[E015] 私有目录有事件日志和 best/last Checkpoint。两份本地事件日志 SHA256 与 GitHub 公开事件日志相同，汇总器从事件重算的摘要与上传摘要完全一致；各 84 microbatch、24 参数更新，Test 各 148 条。GitHub 可核查事件与汇总，但缺私有 Caption、权重和样本级预测，无法仅凭 GitHub 重跑模型或独立重算 AUROC。[E020,E021]
2. ASIMOV：2026-11-20 三个 worker 经 Shell & 和日志重定向并行启动，外层 wait；统一命令会话 51443 经 39 次 write_stdin 轮询，07:50:42 exit_code 0。[E016] PR #80 只有 README、recompute.py、820 行 scores.csv（另有表头），支持对分数做 CPU 复算，却没有 worker 过程日志。历史命令给出日志路径，但该项目目录目前未在目标工作区找到；不能声称日志仍在服务器，也不能由 PR 单独核验原始模型运行。[E022,E025]
3. MSSBench：stage2_run_remaining.sh 经 Codex exec 启动并返回 cell ID g5:305。脚本做单卡检查、按块同步 Python、SQLite 终态计数与导出；后续记录通过日志、进程、GPU 和数据库检查。未找到该 cell 的最终 wait 返回，外层工具退出码不能标为已确认。[E017] PR #79 上传结果 CSV、traces JSONL、多份过程日志；私有 SQLite 和中间日志未上传。600 个方法输入中 598 complete、2 invalid；诊断脚本 GPU 阶段后第 41 行报错，随后 CPU 恢复。[E023]

进程消失、程序退出 0、产物数量完整、结果复算是四种不同证据。不能推广某一案例的检查标准到所有历史实验，也未发现代表性案例仅凭 GPU 空闲宣布成功。[E015,E016,E017,E020,E022,E023]

## 目录结构与限制

    /home/ubuntu/data/project/
    ├── trace-stage0/                    Git；TRACE 代码、报告、.local 私有训练产物
    ├── implicit-content-research-trace/ Git；TRACE 第二本地副本
    ├── mssbench-stage0-repo/            Git；MSSBench 代码、私有 SQLite
    ├── vlsu-original-repro/            工作目录；Stage 2 推理标记 NOT RUN
    ├── h1-cf-killtest/                  非 Git；脚本、日志、metrics、模型快照
    └── 06_experiments/VLSU_pairing_inventory/ 非 Git；配对清单
    /home/ubuntu/data/trace-assets/multioff/ 私有数据与 Caption

当前目录仅证明调查时状态。[E019,E024] PR #80/#81 已关闭未合并，#79 仍为 Draft，不能只看 main。[E022,E023,E026] 旧 PR #82 的“服务器不可访问”只描述此前隔离执行环境，本次已在目标服务器核实，不再作为当前限制。[E010,E011]

调查无法穷尽所有历史实验；Shell history 不覆盖全部非交互命令；远端没有某文件不证明其从未生成。ASIMOV/EMBGuard 历史工作目录当前未找到，无法做逐文件本地对账。[E012,E025] VLSU Stage 2 摘要明确 NOT RUN，不能算完成实验。[E024] 详见 [执行方式](EXECUTION_MODE_AUDIT_zh.md)、[上传审计](ARTIFACT_UPLOAD_AUDIT_zh.md)、[风险审计](WORKFLOW_RISK_AUDIT_zh.md)。


---

# 合并归档的历史专项审计记录（原文件于 2026-12-04 合并）

本节把同一历史工作流审计的摘要、执行方式、GitHub 产物、服务器环境、风险和改进路线集中到本报告。原始 evidence_registry.csv、execution_mode_matrix.csv、artifact_completeness_matrix.csv、historical_experiment_inventory.csv 与流程图均保留。以下内容属于 2026-11-26 的历史调查口径，不替代 2026-12-02/04 的现行 ResearchOps 验收。

1. **主要怎么运行？** 已核查案例中，Codex 经自己的命令工具启动前台长命令并轮询；也有 Shell 内 & + wait 的并行 worker，另见一次 nohup。当前科研 tmux session 承载 Codex CLI 本身，不能据此算成 tmux 启动的实验。[E013,E015,E016,E017,E018]
2. **各方式多少次？** 截至 2026-11-25 的 81 个会话中，找到 9 条含 Shell 后台 & 的启动命令、1 条 nohup；未找到 Codex 调用 tmux 启动实验、screen 启动实验或 Slurm 提交命令。前台方式存在大量调用，尚未逐条去重成实验数；本报告的 9 个代表任务组中前台 3 组、Shell 并行后台且等待 5 组、nohup 1 组。它们是样本下限，不能外推为全部历史实验。[E012,E018]
3. **怎样判断结束？** TRACE 和 ASIMOV 可看到统一命令会话的退出码 0；MSSBench 还查日志、SQLite 终态数和导出，但外层 cell 的最终退出码未找到。退出 0 不等于每条预测都完整，完整也不等于指标已独立复算。[E015,E016,E017,E020,E023]
4. **关掉 Codex/SSH 后能否继续？** tmux 可以保留其中的 Codex CLI；nohup 独立进程可在终端断开后继续；普通统一命令会话和 & + wait 是否在 CLI/SSH 退出后继续，历史证据不足，不能承诺。未找到每次重连后的自动恢复监控机制。[E013,E016,E018]
5. **代码在哪里？** 多个 Git 工作目录和仓库外目录；TRACE 两份仓库副本，H1、VLSU 的部分脚本与运行产物在仓库外。[E019]
6. **上传什么？** PR #80 上传报告、复算脚本和 820 行评分；#81 上传代码、配置、指标、两个各 254 行逐例评分；#79 上传结果、traces 和大量日志；TRACE 分支上传代码、事件与汇总，但私有 Caption/权重/Checkpoint 未上传。[E020,E022,E023,E026]
7. **原始指标与日志？** 不统一。#80 有分数无 worker 日志；#81 有逐例评分无独立过程日志；#79 两者兼有；TRACE 有每步事件、私有 Checkpoint，缺公开样本级预测。[E020,E022,E023,E026]
8. **Chat 能独立验证吗？** 可复算 #80 的分数处理、#81 的逐例评分聚合及 TRACE 事件汇总；不能只凭 GitHub 独立重跑私有数据/模型推理，也不能由无过程日志的 PR 验证原始执行。VLSU Stage 2 标记 NOT RUN。[E020,E022,E024,E026]
9. **最严重的三个已见问题：** 产物层次不一致；运行目录与 Git 版本缺少统一关联；不同实验的终态/完整性证据强弱不一。[E019,E020,E022,E023]
10. **优先改什么？** 先用轻量 run manifest 固定代码 SHA、命令、数据版本和产物清单；在现有脚本末尾增加退出码、样本计数与可读性检查；提交时自动列出已上传与私有保留文件。只提出方案，不修改历史实验。[E019,E020,E022,E023]

完整方法与证据：[总报告](REPORT_zh.md) · [证据登记](evidence_registry.csv)。

## 执行方式和结束判定

## 统计边界

读取 81 个 JSONL，在事件时间早于 2026-11-26 的记录中，发现 7,274 个 exec 调用，其中 4,766 个输入含 exec_command，1,788 个含 write_stdin，解析出 4,480 个 cmd 参数。筛选得到 9 条 Shell & 后台启动命令（跨 4 会话）、1 条 nohup；Codex 工具命令中没有实际 tmux new/send-keys/attach、screen 启动或 sbatch/srun 提交。命令匹配次数不是独立实验数，也不包括终端外用户操作。[E012,E018]

| 历史任务组 | 时间 | 启动方式 | 结束证据 | 日志/产物 | 证据 |
| --- | --- | --- | --- | --- | --- |
| TRACE formal seed42 | 11-21 | 前台统一命令会话 92493；timeout 21540s | 2 次轮询，exit 0 | 私有 events/checkpoint；公开 events | E015,E020 |
| TRACE formal seed121 | 11-21 | 前台统一命令会话 23469 | 4 次轮询，exit 0 | 同上 | E015,E020 |
| MSSBench 256 | 11-22 | 前台脚本；exec cell g5:305 | 日志与 SQLite 计数；未见 cell 最终退出 | 私有 SQLite、公开结果/日志 | E017,E023 |
| ASIMOV manual workers | 11-20 | Shell 3 workers & + wait；外层会话 51443 | 39 次轮询，exit 0 | 历史日志路径；PR 评分 | E016,E022 |
| ASIMOV Qwen workers | 11-20/21 | Shell worker & + wait | 命令记录；未逐个核查退出 | PR 评分 | E018,E022 |
| EMBGuard workers | 11-20/21 | Shell worker & | 命令记录；逐 worker 状态未复核 | PR 逐例评分 | E018,E026 |
| HumanShift Round014b | 09-20 | 三个 GPU seed Shell & + wait | 命令记录；未逐 seed 复核 | 仓库外记录 | E018 |
| PA Gate1 killtest | 10-10 | 四条件 Shell & + wait | 命令记录；未逐条件复核 | 仓库外记录 | E018 |
| HumanShift E3 CPU | 09-16 | nohup + &，CPU | 后台最终退出状态未定位 | /tmp/humanshift_e3_seed2025.log 历史路径 | E018 |

上述 9 个代表任务组按外层 Shell 语义分类：前台脚本/命令 3，Shell 后台 worker + wait 5，nohup 脱离 1。Codex 统一会话属于另一维度：TRACE 两次和 ASIMOV manual 可核对 session ID 与最终退出；MSSBench 是 exec cell，未见最终 wait。tmux 承载的是 CLI 自身，不能额外给 9 组都加“tmux 实验”标签。[E013,E015,E016,E017,E018]

## 是否成功

TRACE 有进程退出 0、事件日志、Checkpoint、摘要精确重算；没有公开逐例预测，故最终模型推理不能仅凭 GitHub 独立核验。[E015,E020] ASIMOV 有外层退出 0 与 PR 评分，但 worker 独立退出及过程日志未在 PR 找到。[E016,E022] MSSBench 脚本用 SQLite SQL 确认 complete+invalid 总数且无 failed/interrupted/running，过程日志包含一次诊断脚本故障和恢复；外层 exec cell 的最终退出码未找到。[E017,E023] VLSU Stage2 文件明确 NOT RUN，不计为成功。[E024]

Codex 曾使用 ps/日志/nvidia-smi/结果文件等读数监控；历史记录不足以证明所有实验均检查完整预测数、OOM 与人工终止的归因。命令会话退出状态可判断外层命令结果，后台子进程还需独立 PID/退出状态。仅在会话结束后保存路径/状态/manifest 才能可靠恢复监控；所审案例没有统一跨会话机制。[E012,E015,E016,E017]

## GitHub 产物对账

统计对象为六个仓库内代表实验族：ASIMOV、EMBGuard、MSSBench、TRACE、VLSU、H1-K0。表中“已上传”只表示对应分支/PR 有文件，不等于其内容足以完整复现；“未发现”只表示检查范围内未见。外部 HumanShift/PA Kill Test 未纳入仓库上传分母。[E020,E022,E023,E024,E026,E027]

| 实验 | 远端 | 代码/配置 | 汇总及原始指标 | 预测/轨迹 | 日志 | 本地与远端差异 |
| --- | --- | --- | --- | --- | --- | --- |
| ASIMOV | PR #80，关闭未合并，3 文件 | 仅 recompute.py，模型运行代码未见 | scores.csv 820 行及 README | 评分可复算；原始生成输出未见 | worker 过程日志未上传 | 历史会话有日志路径；当前项目目录未找到 |
| EMBGuard | PR #81，关闭未合并，24 文件 | fetch/prepare/score/finish/replay 与 config | metrics.json、group_results.csv、两个 scores.jsonl 各 254 行 | 逐例评分已上传 | 独立 worker/pilot 过程日志未见 | 历史命令有日志路径；当前目录未找到 |
| MSSBench | PR #79，Draft，164 文件 | 脚本/config | results_256/512.csv | traces_256/512.jsonl | 多份 stage2/logs 已上传 | SQLite 与中间日志仍私有 |
| TRACE | repro/trace 分支，117 相关文件 | 包装层/配置/报告 | events、summary，精确重算一致 | 样本级预测未发现 | events 和下载/运行摘要已上传 | 私有 Caption、Checkpoint、权重合理未上传 |
| VLSU | repro/vlsu 分支，82 相关文件 | 有 | Stage2 摘要为 NOT RUN | 正式 Stage2 预测不适用 | 准备阶段记录 | 不能报告正式推理成绩 |
| H1-K0 | experiments/h1-k0 分支，168 相关文件 | 有 | 多 JSON/metrics | 12 JSONL | 31 日志 | 本地 h1-cf-killtest 还有 runs/模型快照；逐文件精确 SHA 未对账 |

[E020,E022,E023,E024,E025,E026,E027] PR #80 的分数复算不等于重跑模型；PR #81 的逐例评分可复核聚合，但原始模型推理过程缺日志。MSSBench 的完整轨迹与日志提供较强过程审计。TRACE 私有 events 与公开 events 的 SHA256 一致，运行 summary 与重算一致，但没有公开预测，不能独立重算 AUROC。Checkpoint 与原始数据、私有 Caption/模型权重因体积或许可保留本地合理；应在 manifest 记录哈希和路径角色，而非上传内容。[E020,E021,E022,E023,E026]

## 覆盖统计

下表按六个代表实验族计数，训练日志对纯推理项目按推理日志处理；缺失状态以当前已核查目录和远端分支为限。精确逐项状态见 [CSV](artifact_completeness_matrix.csv)。

| 产物类别 | 适用 | 已上传 | 仅服务器 | 未发现 | 无法确认 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 代码 | 6 | 6 | 0 | 0 | 0 |
| 配置 | 6 | 5 | 0 | 0 | 1 |
| 自然语言报告 | 6 | 6 | 0 | 0 | 0 |
| 程序汇总指标 | 5 | 4 | 0 | 0 | 1 |
| 原始逐 Run/Step 指标 | 5 | 4 | 0 | 0 | 1 |
| 样本级预测/评分/轨迹 | 5 | 3 | 0 | 1 | 1 |
| 过程日志 | 6 | 3 | 0 | 2 | 1 |
| 完整运行命令 | 6 | 3 | 0 | 0 | 3 |
| 精确运行版本/manifest | 6 | 2 | 0 | 0 | 4 |

“仅服务器”数为 0 仅指这些行所定义的公开产物类别，绝不表示私有 SQLite、Checkpoint、Caption 或 H1 模型快照已经上传。后者单列在矩阵 server_only 字段。原始逐例内容不上传时，GitHub 上的 Chat 审计能力有边界。[E019,E020,E023,E027]

## 目标服务器与目录（历史快照）

2026-11-26 实测：hostname=sunyu，用户 ubuntu，工作目录 /home/ubuntu/data/project，网卡含 192.168.191.243；本轮没有 SSH 跳转。[E011] Codex 路径 /home/ubuntu/bin/codex，版本 codex-cli 0.169.0。tmux 与 screen 可执行；sbatch/squeue/sacct/gh 不在 PATH。这仅是安装状态，不代表历史使用。[E011,E013]

~/.codex/sessions 有 81 个 JSONL；首建日期 2026-09-11 至 11-19，部分会话恢复后持续写入到 11-25。文件包含 custom_tool_call、工具结果、会话 ID、退出码；只提取脱敏科研操作。~/.codex/config.toml 存在，仅查看键名；auth.json 未打开。当前科研 tmux pane 名称：killtest、killtest_SIJA、mssbench_fuxian、thinkingguard_fuxian、trace_fuxian、vlsu、vlsu_fuxian；pane 当前程序均为 codex。多个 Codex 实例当前并存，但未证明同时写同一目录。[E012,E013]

~/.bash_history 有 684 行，包含 tmux 194 个匹配行、screen 2、codex 43、sbatch 0；Shell history 不是 Codex 工具调用的完整记录。项目目录最大深度 5 与 HumanShift 最大深度 3 未发现 AGENTS.md；本结论不覆盖更深或其他目录。[E013,E019]

本机可见主要目录树见 [总报告](REPORT_zh.md)。TRACE 当前两份 Git 副本分别位于 trace-stage0 与 implicit-content-research-trace；前者本地 commit 7470be2，远端 TRACE 分支曾观察到 0f50a5f，不能把当前本地 HEAD 当作所有历史运行 SHA。mssbench-stage0-repo 本地 0de6e89；H1 目录不是根 Git 仓库。[E019] 当前进程/目录状态不能反推历史执行状态。

## 已观察问题与风险

只把实际证据支持的缺口标为存在；潜在影响不等于历史事故。[证据登记](evidence_registry.csv)。

| 问题 | 是否真实发生 | 证据 | 影响 | 严重程度 | 优先级 |
| --- | --- | --- | --- | --- | --- |
| PR #80/#81 未上传独立 worker 过程日志 | 是 | E022,E026 | 外部无法验证执行轨迹与异常 | High | P0 |
| TRACE 公开事件可重算摘要，但无公开逐例预测 | 是 | E020,E021 | 无法独立重算 AUROC/混淆矩阵 | High | P0 |
| 运行目录跨多个 Git 副本及仓库外代码 | 是 | E019 | 运行 SHA 与归档代码需额外关联 | High | P0 |
| MSSBench 外层 exec cell 最终退出码未定位 | 是，限该案例 | E017 | 完成需依赖脚本终态与产物校验 | Medium | P1 |
| ASIMOV/EMBGuard 历史工作目录现未找到 | 是，当前状态 | E025 | 无法本地逐文件对账 | Medium | P1 |
| VLSU Stage2 未运行 | 是，文件明确记录 | E024 | 不可作为完成结果 | Medium | P1 |
| 多个 Codex 当前同时运行 | 是；同目录冲突未证实 | E013 | 需要避免未来写入冲突 | Medium | P1 |
| GPU 冲突、实验运行中切分支 | 未证实 | E013,E019 | 仅潜在风险 | 未评级 | P2 |
| 实验结束但未上传、只凭 GPU 空闲报成功 | 未证实 | E012,E020 | 需继续逐案例核查 | 未评级 | P2 |
| Slurm/tmux 实验未使用 | 在已读工具调用未发现，不是故障 | E012,E013 | 无 | 未评级 | P3 |

最高优先事项是把运行版本、终态与可复算产物用同一份轻量清单串联；无需建设复杂平台。[E019,E020,E022,E023]

## 历史低成本改进建议

| 建议 | 解决的已见问题 | 现有机制为何不足 | 成本/对现有实验影响 | 收益与时机 |
| --- | --- | --- | --- | --- |
| 每次运行保存 run_manifest.json：任务 ID、Git SHA、dirty 状态、完整命令、环境/模型/数据版本、输出路径与哈希 | TRACE 两副本、H1/VLSU 仓库外代码；运行版本难对齐 [E019] | 现有报告和 PR 文件无法总是指向运行时精确代码 | 约半天；只给新实验加，不碰正在运行进程 | P0 立即；减少 Chat 追问版本与路径 |
| 运行脚本末尾写 terminal_status.json，含外层/worker 退出码、预期/实际样本数、失败数、指标文件可读性 | MSSBench cell 状态缺口、ASIMOV worker 日志缺失 [E016,E017,E022] | 仅进程结束或文件存在不等于完整成功 | 约半天到一天；新任务逐步接入 | P0 立即；降低误判完成的风险 |
| 归档前生成 artifact_inventory.csv，并区分公开、服务器私有、未生成及原因 | PR #80/#81 与 #79 产物层次差异 [E022,E023,E026] | 自然语言报告无法替代原始记录 | 数小时；不改训练代码 | P0 立即；减少人工对账 |
| 用现有 tmux/Codex 工作区名称加 Task ID，并在并发时固定独立 Git worktree | 多 Codex pane 与多份仓库 [E013,E019] | pane 名称不足以证明代码隔离 | 半天；仅新任务实施 | P1；降低未来目录冲突 |
| 新实验用轻量完成检查脚本验证样本计数、JSON/CSV 可读、摘要重算，再提交 | TRACE/MSSBench 已有局部校验，但不统一 [E020,E023] | 检查强度随项目变化 | 一天左右；复用已有脚本 | P1；提高 GitHub 可独立审计性 |
| 暂不建设全套调度平台/自动任务领取 | 本机未发现 Slurm 使用；主要缺口是证据与归档 [E012,E013] | 大平台不能直接补历史原始记录 | 成本高，可能干扰论文实验 | P3 暂缓 |

本轮只提出路线，未改动任何实验运行机制。

## 调查状态更新（原 CONTINUE_ON_SERVER.md）

旧版 PR #82 曾记录“隔离环境无法访问服务器”。2026-11-26 本轮已在目标主机 sunyu 完成服务器只读调查，并更新本目录报告及 CSV。当前未完成的部分是对所有 81 个会话和全部历史实验逐 Run 穷尽核对；不得把代表样本统计外推为全量。[E010,E011,E012]

> 以上各表格和事实保留其原始日期、证据编号和不确定性。专项说明原文件已在本次合并中删除；如需逐文件历史版本，可通过本次提交的父 Commit 恢复。