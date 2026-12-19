# OSS Recon Kit — 大型开源项目 1 天/4 天理解与 Sensing Report 工具包

适配 Trae（Skills / Rules / 自定义智能体 / MCP）与 Cline（.clinerules / subagents）。

## 目录

- `.trae/rules/project_rules.md` 全局规则（证据纪律）
- `.trae/skills/*/SKILL.md` 10 个 Skill（`recon-router` 路由入口，`orca-loop` 自主并行研究循环）
- `.trae/agents/*.md` Subagent 角色提示词（Trae 自定义智能体可粘贴；Cline 可作 subagent 任务）
- `.clinerules/recon.md` Cline 版规则
- `workflows/` Day1 / Day2-3 / Day4+ / Orca / Panel 五个工作流（可直接粘贴为 prompt）
- `workflows/playbooks/` 5 个任务型 playbook（安全、可靠性、性能、契约、采用）
- `scripts/` 自动化脚本（hotspot、依赖图、入口扫描、证据校验）
- `templates/` evidence log、trace card、假设、report、retro、measurement audit 模板
- `mcp/mcp.json.example` Codebase Memory MCP 配置示例
- `research/` 研究产物目录骨架

## 安装

1. 把整个包内容复制到「被研究仓库」的根目录（或其同级研究工作区）。
2. `bash scripts/setup.sh` 初始化 research/ 并检查工具。
3. Trae：在设置中确认 Skills/Rules 目录被识别（不同版本路径可能不同；若未识别，
   把 SKILL.md 内容粘贴到 自定义智能体 / 规则 中即可）。
4. 对话中输入：`执行 workflow day1`（见 workflows/day1.md）。

### 研究工作区与被研究仓库分离

可以把 `research/` 与 kit 放在独立工作区，被研究仓库保持只读：

```text
my-recon-workspace/
  research/00_meta.md       # source_repo: /path/to/target
  scripts/                  # kit 脚本副本
  oss-recon-kit/            # 原始分发包（可选）
```

在 `research/00_meta.md` 记录 `source_repo: /path/to/target`。证据校验器会按
条目标题或引用上的 `@commit7` 执行 `git show` 回查；`research/` 下的产物始终
从研究工作区读取。也可显式传 `--repo /path/to/target`。新条目建议使用
`python3 scripts/verify_evidence.py --require-commit`。

`dep_graph.sh` 不会向被研究仓库写入 dependency-cruiser 配置；未提供 `--config`
时使用临时配置，输出到研究工作区的 `research/05_graphs/`。失败命令返回非零并
保留 `.error.log`，不会静默生成“成功”的空图。

## 使用顺序

入口：`skills/recon-router`（任务类型不明或需按问题分派时）
Day1 → `skills/repo-recon` → `hotspot-scan` → `trace-card`
Day2-3 → `dep-graph` → `code-graph-query`（需 MCP）
Day4+ → `hypothesis-bench` → `sensing-report`
任务型深挖 → `workflows/playbooks/` 对应主题
全程：`evidence-log`（规则强制）
收尾：按 `templates/retro.md` 写复盘（见 workflows/day4plus.md）

## 自主循环（Orca 模式）

适合一组相互独立的待查问题，或用户要求“loop / 自主推进 / 少问”。它把问题拆成
有界任务，2–3 个 worker 并行写各自草稿，协调者按完成事件验收并独占合并证据日志。

```bash
python3 scripts/orca.py init --goal "回答本轮问题树" --max-tasks 40 --max-minutes 120
python3 scripts/orca.py add-batch /tmp/tasks.json
python3 scripts/orca.py claim --worker worker-1
python3 scripts/orca.py status
python3 scripts/orca.py merge --require-commit
```

实际执行协议见 `.trae/skills/orca-loop/SKILL.md` 和 `workflows/orca.md`。状态默认在
`research/orca/`，其中任务提示、决策日志和原始草稿可能含本机路径，已由本地 `.gitignore`
排除；只有脱敏后的证据条目进入 `EVIDENCE_LOG.md`。脚本使用 Python 标准库和 Unix 文件锁，
不调用模型、不启动 Agent；宿主的 subagent/后台通知能力负责实际执行。没有并行能力时
可单 worker 顺序跑同一队列。

Orca 还提供：

- `init --exit-criteria ... --min-evidence N` 与 `orca gate --verify`：显式完成谓词和收尾门禁；
- `decide`：把关键综合/驳回/降级决策写入 `decisions.tsv`，便于事后审计；
- `panel --mode arena|review`：为同一问题创建互不可见的竞赛 arm 或对抗审查 arm；
- 草稿 lint：强制标准证据字段、合法 Status、高置信 secret 检查；
- `templates/measurement_checklist.md`：审计 token、缓存、比例、重复实验和归因口径。

Panel 的研究版 Arena/Swarm/Interrogate 流程见 `workflows/panel.md`。该设计参考
Lauren Tan/pstack 的并行与验证范式，但不复制其代码交付/PR 自动化本体。

## 版本与许可

见 `VERSION` 与 `LICENSE`（MIT）。研究产物（research/）不属于 kit，不受其许可约束。

## 注意

- MCP 包名/安装方式请以 Codebase Memory MCP 项目官方 README 为准，mcp.json 仅为占位示例。
- 所有结论必须写入 research/evidence/，无证据一律标记 UNVERIFIED。
