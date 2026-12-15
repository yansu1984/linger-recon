---
name: repo-recon
description: Day1 侦察：读 README/docs/构建/CI/测试，生成 SYSTEM_MAP.md 与问题树。用于首次接触陌生仓库。
---

# repo-recon

任务类型明确的研究先走 skill `recon-router` 路由到对应 playbook；本 skill 是 Day1 基础包。

## 步骤

1. 记录 `git rev-parse HEAD`、语言/行数分布（`bash scripts/loc_summary.sh`）到 research/00_meta.md。
2. 阅读（不读业务源码）：README、docs/、AGENTS.md、CONTRIBUTING、构建与依赖清单、Docker/CI、顶层目录。
3. 运行 `python scripts/find_entrypoints.py` 得到入口候选。
4. 尝试安装并跑最小测试/demo，记录命令与结果到 research/00_meta.md（失败也记录）。**先阅读安装脚本再执行；在容器、虚拟机或低权限账号中运行未知第三方代码，不要把生产凭据、SSH agent 或宿主机敏感目录挂入环境。**
5. 可选：把仓库 URL 的 github.com 换成 gitdiagram.com 取得 AI 架构草图，仅作假设，条目标记 SOURCE=GITDIAGRAM/UNVERIFIED。
6. 生成 research/01_system_map.md，使用 templates/system_map.md：进程/服务、入口、数据与状态归属、外部依赖、权限边界、热路径。
7. 生成 research/00_questions.md：10–20 个问题，分 产品/技术/风险/商业 四类，并标优先级。
8. 每个模块条目附 path 证据与 High/Med/Low 置信度；文档与代码不一致单独列“DOC-CODE MISMATCH”。

## 产出

00_meta.md, 00_questions.md, 01_system_map.md, 02_entry_points.md
