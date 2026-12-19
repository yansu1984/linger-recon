# 00 Meta — Linger Repo Recon @commit

commit: 045725d4199947d61261d3175979dc0edd869087

## 增量复核轮 re-pin（2026-12-07）

- 上游 main 于 11-27 分叉点 `a35e409f` 之后被 force-push 重写：新根 `ff4bcd6e "Initial open-source release of Linger"（2026-11-10）`，旧线尾段（含 045725d4）被弃用但本地保留。这是 C7 发现的"历史压缩"模式的第二次实证，且升级为"整段历史重写"。
- 工作树已切至新线 `5d3a4d33`（branch upstream-1207, 2026-12-07）。E-001~E-045 全部锚定 `@045725d4` 保持有效（历史快照证据）；E-046 起锚定 `@5d3a4d33`。
- 新线自 045725d4 内容差异：533 commits / 2634 文件（web 798、computer 498、teamhub 450、node-services 258、desktop 147、local-installation 101、contracts 55；新模块 apps/chrome-extension、apps/relay）。

## 上游订阅式追踪 re-pin（2026-12-16）

- Lane 决策（用户选定）：转入上游订阅式追踪，协议与轮次记录见 research/11_upstream_tracking.md。
- 追踪锚：`origin/main@f314461d`（2026-12-16）；上一锚 5d3a4d33 仍是其祖先（E-075，E-046 后首次非重写前进）。
- 首轮时本地工作树停在 6a5bb7c4（upstream-1207），追踪一律以 origin/main ref 为准；另有未跟踪文件 docker-compose.override.yml（本地开发残留，不入证据）。
- 首轮证据：E-075~E-078；F-13 部分升级（正式 tag + SHA256SUMS + 签名 workflows + ed25519 kit manifest 契约），F-2/F-12 保持。
- 2026-12-16 续：`origin/main` 仍为 f314461d（0 新提交、无新 tag），转入用户指定的 harness 工程深潜；产出 research/12_harness_assessment.md、E-079、F-14/U11。linger 本地 main 已对齐 origin/main，当前检出 main；旧线 17 提交备份于 `backup/main-045725d4`，`pull.ff only`。
- 2026-12-17 续：完成活体 harness 实验与 Orca 首轮自主 loop；产出 research/13_harness_live_eval.md、E-080~E-084、`oss-recon-kit` v0.3.0（Orca 队列/租约/事件/原子合并）。
- 2026-12-19：核对 Lauren Tan pstack 上游范式并增强 kit v0.4.0（exit gate、decision TSV、Arena/Interrogate panel、测量审计、草稿 lint）；产出 research/14_pstack_reflection.md、E-085，提交 `deffcac`。

## 体量与语言分布（SOURCE=RUN, `git ls-files | wc -l` + `wc -l`）

| 语言 | 文件数 | 行数    | 说明                                                   |
| ---- | ------ | ------- | ------------------------------------------------------ |
| Go   | 2255   | 55,727  | TeamHub、Computer Daemon、teamhub-launcher 等          |
| TS   | 1948   | 571,518 | node-services、contracts（含生成代码）、tests          |
| TSX  | 599    | 184,509 | apps/web React 前端                                    |
| MD   | 277    | —       | 文档密度高：根 AGENTS.md + 每 app 的 AGENTS.md + docs/ |
| SQL  | 128    | —       | goose migrations（apps/teamhub）                       |
| YAML | 105+19 | —       | CI、docker-compose、openapi contracts                  |

## 顶层结构（SOURCE=RUN, `ls -d */`）

- `apps/`: web (React/Vite) · teamhub (Go, 产品状态权威) · node-services (单进程多角色: agent/memory/llm-wiki/document/voice) · computer (Local Computer Daemon, Go) · teamhub-cli (Node CLI) · voice-runtime · linger-installer · desktop · assets
- `contracts/`: OpenAPI 单一数据源 + 生成的 Go/TS（禁止手改 generated/）
- `packages/`: document-model · document-files · knowledge-format · local-installation · service-kit
- `skills/`: 内嵌进 TeamHub 的内置 Skill 资产（go:embed）
- `docs/`: architecture.md · local-inference.md · voice.md · wiki-and-memory.md · governance/(adr, architecture-map, progress, task-pool) 等 14 篇
- `e2e/`: Playwright room-document e2e（仅一条主旅程）
- `.github/workflows/`: ci.yml + canary/release 等 7 个

## 文档侦察结论（SOURCE=DOC）

- 根 `AGENTS.md` + 每个 app 的 `AGENTS.md` 是权威约定文档；明确 monorepo 结构、fast-check 矩阵（`make check BASE=`）、契约生成流程、英文-only 仓库规则。
- `docs/architecture.md`: 声明系统形态 —— Agent 运行在用户电脑上，Computer Daemon 单条出站 WebSocket 连接 Rooms/Chat；Runtime 直连 LLM Gateway；teamhub CLI（155 命令）直连 TeamHub 业务 API；写外部副作用（邮件/消息/GitLab/Notion）需 Room 内审批卡片。
- `README.md`（git HEAD 版本）: 定位为开源 personal agent，卖点 = 本地 Claude-class 推理（PolyStrata MoE 引擎，125B 模型跑 12GB 显卡）+ 记忆 + 主动任务。
- ⚠️ 工作区 `README.md` 已被 oss-recon-kit 安装覆盖（`git status` 显示 `M README.md`）；本研究 README 证据一律取自 `git show HEAD:README.md`。

## 入口候选（详见 02_entry_points.md，SOURCE=RUN `scripts/find_entrypoints.py`，168 候选）

真实进程入口（过滤 lockfile/测试噪音后）：

- Go: `apps/teamhub/cmd/teamhub/main.go`（TeamHub 服务）；`apps/computer/local-daemon/cmd/linger-computer-daemon/main.go`（Daemon）；另有 account/migrate/demo-seed/agent-credential/proactive-event/skill-package-audit 等工具 cmd
- Node: `apps/node-services/src/main.ts`（角色由 NODE_SERVICES_ROLES 选择）；`apps/node-services/src/document/main.ts`、`memory/main.ts` 等子角色入口
- CLI: `apps/teamhub-cli/bin/teamhub`（Node CLI，非 cobra）
- Web: `apps/web/src/main.tsx` + `index.html`
- Voice: `apps/voice-runtime/src/main.ts`

## 构建/运行（SOURCE=DOC `package.json:8-40`, `CONTRIBUTING.md`）

- 前置：Node 26.5.x、pnpm 11.7.0、Go 1.26.5、PostgreSQL 17 + pgvector、FFmpeg（语音）、Docker（仅集成测试/Compose）
- `pnpm dev` = migrate + 本机并跑 web/teamhub/node-services/livekit，不起容器
- `docker compose up --build` = 全容器化（postgres/livekit/teamhub-migrate/node-services/teamhub/web）
- 检查矩阵：`make check BASE=<ref>` 按 `scripts/check-plan.mjs` 路径映射选 fast checks；`make check-repository-gate` 跑仓库门

## S2 安装与最小运行记录

（见下方追加）

- 环境：node v22.22.2（仓库要求 ≥26.5 <27，不匹配）、pnpm 11.7.0 ✓、go 1.26.2（要求 1.26.5）
- `make -C apps/teamhub test`：全部包 ok（含 internal/voice\*、migrations、websearch 6.0s）。✅ PASS
- `pnpm --filter @linger/node-services exec vitest run tests/agent/`：135/138 文件、1830/1856 用例通过；
  失败集中于 tests/agent/runner-gateway/local-mcp-relay.test.ts 与 mcp-relay-http2.test.ts（11 例，HTTP2/时序敏感）。
  工作树对这两个文件无本地修改 → 判定为 Node 22 基线环境已有失败，非本研究引入。⚠️ PARTIAL
- 未跑：pnpm dev（需 PostgreSQL17+pgvector）、e2e（需浏览器栈）。

## 工作区迁移记录（2026-12-15）

- 研究工作区与被研究仓库为同级目录；公开版将本机绝对路径泛化为 `../linger`。
- 公开版脱敏：组织/部门称谓、上报链、内部项目代号与内网代理地址已泛化；技术结论、证据路径和 benchmark 数字未因脱敏改变。原始运行 manifest 中的本机绝对路径属于执行元数据，予以保留。
- source_repo: ../linger
- source_commit: cf9ee3d123c5f563a8229a0ccd47da0923ddd14e（迁移时 HEAD；各证据条目优先使用自己的 @commit）
- 迁移时源仓库 HEAD：`cf9ee3d123c5f563a8229a0ccd47da0923ddd14e`（分支 `upstream-1207`）。
- 迁移内容：`research/`（136 个文件，含被 .gitignore 忽略的生成物）、`oss-recon-kit/`（33 个文件）、根级安装副本（`scripts/` 中 6 个 kit 脚本、`workflows/`、`templates/`、`mcp/`）、`oss-recon-kit.zip`、`.dependency-cruiser.cjs`、`fix-postgres.sh`、`.workbuddy/` 研究记忆。
- ~~源仓库的历史提交（含上述文件）仍可在 linger 仓 `.git` 内按 SHA 读取~~（2026-12-16 更新：含敏感内容的旧线提交已清理，见下方"敏感历史清理"）。本目录的证据行号以各条目记录的 `@commit7` 为准，需要复核时用 `git -C <linger 路径> show <commit>:<path>`；现存锚点为 `@045725d4`（旧线，本地保留）与 `@5d3a4d33`（新线）。
- 迁移原因：linger 仓 English-only 门禁对所有改动文件检查 CJK；研究文档与 kit 均为中文，且属于个人尽调产物，不随产品分支提交。

## 敏感历史清理（2026-12-16）

- 背景：产品仓公开 fork（yansu1984/linger）的旧 main 经已关闭 PR 引入过研究产物提交，含雇主/上报链、内网代理地址与个人邮箱（作者元数据）；另有 3 个不可达提交（含迁移时源仓 HEAD cf9ee3d1）曾被 GitHub 按 SHA 缓存。
- 处置：
  - fork/main 重置到干净上游线 `5d3a4d33`（force-push），研究 overlay 全部移出分支历史（本仓为唯一公开载体）；
  - fork/upstream-1207 head 改写为 noreply 身份（d59a208e → 6a5bb7c4，树逐字节一致），上游 PR #1670 head 随之更新；
  - 源仓本地 `reflog expire --expire-unreachable=now --all` + `gc --prune=now`：含敏感内容的旧提交（f0493d4c、cf9ee3d1、791b4046 及 PR head 0d5f6431）已从本地对象库移除；旧线 `045725d4` 及新线 `5d3a4d33` 因被分支引用而保留，证据锚点不受影响；
  - E-073 的两处源码引用已从 `@cf9ee3d1` 改锚到 `@5d3a4d33`（行号逐一核对）；
  - 源仓 `user.email` 已改为 GitHub noreply，防止后续提交再暴露个人邮箱。
- 遗留：GitHub 缓存与已关闭 PR 的 pull ref 无法由 force-push 移除，已提交 GitHub Support 工单请求清除；生效前相关 SHA 页面可能仍返回 200。
- 暴露处置：雇主称谓、内网代理地址、个人邮箱视为已暴露（换邮箱凭据、留意账号安全）；未发现明文密钥，无需凭据轮换。
