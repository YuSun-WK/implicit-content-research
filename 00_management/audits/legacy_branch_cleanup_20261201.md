# 旧实验远端分支清理记录（2026-12-01）

仓库：`YuSun-WK/implicit-content-research`。删除前使用 `git ls-remote --heads origin` 读取 SHA，按任务单只处理 7 个旧实验分支。独有文件核查：H1-K0 为 168 个旧实验文件；H1-K3 增加 27 个 review prep 与 24 个 H1-K2 研究审计文件；ThinkingGuard 继承 H1 树并增加 284 个复现文件；TRACE 117 个、VLSU 82 个、MSSBench 164 个、SIJA 44 个文件，均在旧实验目录。独立研究结论已先提炼到 `legacy_branch_conclusions_20261201.md` 并保留 commit provenance。没有导入实验代码或结果。

| 分支 | 删除前 SHA | 精确删除命令退出 | 删除后 `ls-remote` |
|---|---|---:|---|
| `experiments/h1-k0-triggerbench-20261106` | `0a043abbf575d6b21f8d4095dbdfba7bad880465` | 128（SSH 断线，但远端 ref 随后缺失） | 无 ref |
| `experiments/h1-k3-review-prep-20261117` | `4eb98bee31a6182bcf8e1ee724679460da008686` | 0 | 无 ref |
| `repro/trace-aaai2026-20261119` | `0f50a5fccd88a0e95186734e708bac11038f1687` | 0 | 无 ref |
| `repro/vlsu-original-20261119` | `9b9ac304ff9b854c092c168268658caf4a336271` | 0（前一次网络超时，重试成功） | 无 ref |
| `repro/thinkingguard-full-20261119` | `b4f4a58243091f1d782681f46f69ce052bd696ad` | 0（前一次 DNS 失败，重试成功） | 无 ref |
| `repro/mssbench-multiagent-20261119` | `0de6e8950075439e14486f8c99fc485ea0f0bb54` | 0（首次脚本记录，后续复核 ref 缺失） | 无 ref |
| `experiment/sija-post-reconstruction-gap-20261117` | `aa3174262ee2ab5692912f0e10eebeba8682dc29` | 0 | 无 ref |

首次批处理原始结果见 `legacy_branch_cleanup_20261201.json`；SSH 网络不稳定，个别命令的客户端退出码与远端最终状态不一致，因此以最后一次成功的 `ls-remote` 复核 ref 是否存在。

删除命令格式均为 `git push git@github.com:YuSun-WK/implicit-content-research.git --delete <精确分支名>`，未用通配符、force push 或 history rewrite。PR #79、#75、#80、#81 已复核为 closed。ASIMOV 与 EMBGuard 的两个 PR head `research/asimov-shortlist-safety-20261121` 和 `research/embguard-shortlist-external-20261124` 在清理前后远端 heads 均未发现，未重建。main、PR #82 审计、文献、综述及研究规划分支未删除。
