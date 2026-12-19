# EVIDENCE LOG

（按 templates/evidence_entry.md 追加）

### E-001 仓库为 Go+TS 双栈 monorepo，Go≈5.6万行、TS(含TSX)≈75.6万行

- Claim: linger 主体代码量 Go 55,727 行/2255 文件，TS 571,518 行/1948 文件，TSX 184,509 行/599 文件
- Source-type: RUN
- Evidence: scripts/loc_summary.sh@045725d4 输出；`git ls-files | xargs wc -l` 统计
- Test: NONE
- Run: `for ext in go ts tsx; do git ls-files "*.$ext" | xargs wc -l; done` → 见上；环境 linux/zsh
- Counter-evidence: 已搜索 `node_modules`（被 git ls-files 排除）；TS 行数含 contracts/generated 生成代码，未逐目录拆分 → 体量结论对"手写代码"仅 PARTIAL 成立
- Confidence: High
- Status: VERIFIED
- Implication: 前端+契约生成占比大；研究重心应放 Go 服务与 node-services 手写逻辑

### E-002 TeamHub 是唯一常驻产品状态服务，入口 cmd/teamhub

- Claim: TeamHub 进程入口为 apps/teamhub/cmd/teamhub/main.go，Go/Gin/PostgreSQL/River/goose
- Source-type: CODE+DOC
- Evidence: apps/teamhub/cmd/teamhub/main.go:L13@045725d4; docs/architecture.md:L46@045725d4; AGENTS.md(根)@045725d4
- Test: NONE
- Run: NOT_RUN
- Counter-evidence: 已搜索 `apps/*/cmd`、`git ls-files "*/main.go"`；发现另有 7 个 Go 工具 cmd（migrate/account/demo-seed 等），非常驻服务，不构成反例
- Confidence: High
- Status: VERIFIED
- Implication: 产品数据一致性边界在 TeamHub；研究其余服务时以 TeamHub API 为锚

### E-003 node-services 是单进程多角色（agent/memory/llm-wiki/document/voice）

- Claim: 一个 Node 进程按 NODE_SERVICES_ROLES 承载 5 个角色，入口 apps/node-services/src/main.ts
- Source-type: CODE+DOC
- Evidence: AGENTS.md(根)@045725d4; apps/node-services/src/main.ts@045725d4; apps/node-services/src/agent/main.ts; apps/node-services/src/document/main.ts; apps/node-services/src/memory/main.ts
- Test: NONE
- Run: NOT_RUN
- Counter-evidence: 已搜索 `git ls-files apps/node-services/src | grep main.ts`；document 有独立 main.ts 且文档称其监听独立端口，"单进程"是否含 document 待 S3 验证
- Confidence: Medium
- Status: PARTIAL
- Implication: 角色拆分边界是 Day2 深潜点（端口、故障隔离）

### E-004 跨进程契约以 contracts/ OpenAPI 为单一数据源

- Claim: 跨进程数据经生成的 Go/TS 契约模块，禁止 apps/\* 间源码互 import
- Source-type: DOC
- Evidence: AGENTS.md(根) 结构与约定节@045725d4; contracts/openapi/@045725d4; package.json:L31-L32 (contracts:generate/verify)@045725d4
- Test: scripts/check-plan.mjs 映射的 check-contracts
- Run: NOT_RUN
- Counter-evidence: 已搜索 `import.*@linger/` 跨 app 用例（待 S3 用 grep 验证 lint 强制）
- Confidence: High
- Status: PARTIAL
- Implication: 读契约即可还原 API 面；trace 时以契约路由为切面

### E-005 工作区 README.md 被 oss-recon-kit 覆盖

- Claim: 当前工作树 README.md 是研究工具包说明，非 linger 产品 README
- Source-type: RUN
- Evidence: git status --short → `M README.md`; README.md:L1@045725d4(工作树)
- Test: NONE
- Run: `git status --short` → M README.md, ?? oss-recon-kit/
- Counter-evidence: 已搜索 git HEAD 版本 `git show HEAD:README.md` 确认为产品 README
- Confidence: High
- Status: VERIFIED
- Implication: 所有 README 证据必须显式取 HEAD；交付前需恢复文件

### E-006 运行前置为 Node 26.5/pnpm 11.7/Go 1.26.5/PG17+pgvector

- Claim: 本地开发栈需要上述版本与 PostgreSQL 17 + pgvector；pnpm dev 不起容器
- Source-type: DOC
- Evidence: CONTRIBUTING.md:L9-L16@045725d4; package.json:L7-L9 (engines)@045725d4; AGENTS.md(根) Common Commands@045725d4
- Test: NONE
- Run: NOT_RUN（S2 验证）
- Counter-evidence: 已搜索 docker-compose.yml（postgres 服务含 pgvector 镜像待查）
- Confidence: High
- Status: PARTIAL
- Implication: S2 最小运行以不依赖 PG 的单元/fast check 为准

### E-007 TeamHub Go 单测在 HEAD 基线全绿

- Claim: `make -C apps/teamhub test` 于 commit 045725d4 全部通过，无需数据库
- Source-type: RUN
- Evidence: apps/teamhub/Makefile test 目标@045725d4
- Test: apps/teamhub internal/\* 全量
- Run: `make -C apps/teamhub test` → 所有包 ok，exit 0；环境 go1.26.2/linux
- Counter-evidence: 已搜索 `[no test files]`：internal/workitem 无测试文件（该域行为仅由集成层覆盖）
- Confidence: High
- Status: VERIFIED
- Implication: Go 侧可把单测当回归锚点；workitem 状态机缺单测是 Day2 深潜信号

### E-008 node-services agent 测试 1830/1856 通过，失败集中于 MCP relay 两文件

- Claim: tests/agent 下仅 local-mcp-relay.test.ts 与 mcp-relay-http2.test.ts 失败（11 例），为 Node 22 环境时序/HTTP2 敏感基线失败
- Source-type: RUN
- Evidence: apps/node-services/tests/agent/runner-gateway/local-mcp-relay.test.ts@045725d4; mcp-relay-http2.test.ts@045725d4
- Test: vitest run tests/agent/
- Run: 135/138 files, 1830/1856 tests passed; 失败全部在上述 2 文件；node v22.22.2 vs 要求 ≥26.5
- Counter-evidence: 已搜索 git status —— 两文件无本地修改；与既往会话记录的"Node 版本差异基线失败"一致
- Confidence: Medium（未在 Node 26 上复跑确认）
- Status: PARTIAL
- Implication: MCP relay 是本仓库时序最敏感的组件之一，列入 trace 候选

### E-009 Computer Daemon 仅出站连接、本地状态用 SQLite

- Claim: Daemon 不开网络监听；事件先写 SQLite 账本再发送，重连后重放；本地凭证文件 0600
- Source-type: CODE+DOC
- Evidence: apps/computer/local-daemon/internal/platform/sqlitedb/sqlitedb.go:L11,42@045725d4; apps/computer/local-daemon/internal/linger/transport/gateway.go:L26,51-78@045725d4; docs/architecture.md:L82-L83,91-94@045725d4
- Test: apps/computer 382 个测试文件（test-mapper 计数）
- Run: NOT_RUN
- Counter-evidence: 已搜索 `net.Listen` in apps/computer —— 仅 127.0.0.1/owner-only socket（architecture.md 自述）；具体 bind 地址未逐行核实 → 边界声明 PARTIAL
- Confidence: High
- Status: REFUTED（见 E-029：事件账本为内存 MemoryLedger 而非 SQLite；"仅出站连接"与"凭证 0600"两部分仍成立）
- Implication: "本地执行信任层"的核心机制是出站单通道+账本重放；审计/恢复语义以此为锚

### E-010 服务间凭证全部由 LINGER_SECRET_SEED 经 HKDF 派生

- Claim: 7 类服务令牌（teamhub-internal/node-services-internal/runner-signing/agent-run-token/document-connection-token/voice-runtime/teamhub-signing）同源于一个 seed，Go/TS 双侧同派生
- Source-type: CODE
- Evidence: apps/teamhub/internal/config/service_credentials.go:L24-L40@045725d4(实读); apps/node-services/src/agent/config.ts:L66-L79@5d3a4d33(增量轮重锚，原 L91-L107@045725d4，文件缩短)
- Test: NONE（未找到 seed 轮换测试）
- Run: NOT_RUN
- Counter-evidence: 已搜索 `rotate|rotation` in service_credentials.go 与 config.ts —— 未发现轮换机制；单 seed 泄露=全链路伪造
- Confidence: High
- Status: VERIFIED
- Implication: 爆炸半径极大；企业场景需要 seed 轮换方案，当前缺失是风险项（Q9）

### E-011 TeamHub 多个核心包无 Go 单测，重套件不进 CI

- Claim: internal/workitem、store、platform、retention、agentroomhandoff、mailcanvas、taskdelegation 无单测文件；CI 明确不跑 teamhub integration / node-services / e2e（"stay local"）
- Source-type: RUN+DOC
- Evidence: `go test ./...` 输出 `internal/workitem [no test files]`@045725d4(实跑); .github/workflows/ci.yml:L13-L16@045725d4; apps/teamhub/Makefile:L88@045725d4
- Test: apps/teamhub/tests/integration/work_item_test.go:81,269（真 PG）
- Run: `make -C apps/teamhub test` → workitem no-test-files；环境 go1.26.2
- Counter-evidence: 已搜索 tests/integration/\*\_test.go —— workitem/retention/mailcanvas/taskdelegation 有集成兜底；internal/platform 无直接对应 → 该包覆盖 UNVERIFIED
- Confidence: High
- Status: VERIFIED
- Implication: 回归安全网依赖开发者本地自觉跑重套件；CI 绿≠行为绿

### E-012 集成测试用真实 Postgres/真 CLI 二进制/真守护进程，外部 SaaS 全假

- Claim: integration 每轮起隔离 Compose Postgres，并拉起真 Node Agent Service、真 teamhub CLI、go build 出的真 daemon、真 ffmpeg；Composio/voice provider 为 fake/httptest
- Source-type: TEST
- Evidence: apps/teamhub/scripts/with-test-database.sh:L201,217@045725d4; tests/integration/document_comment_live_test.go:91; message_run_link_process_test.go:123; local_daemon_process_fixture_test.go:135; composio_fake_test.go:20
- Test: 见上
- Run: NOT_RUN（需 Docker）
- Counter-evidence: 已搜索 `httptest` 在 integration 目录 —— 仅 provider 层；跨进程组件为真进程
- Confidence: High
- Status: VERIFIED
- Implication: 跨进程契约行为有真进程级证据；外部世界（Composio 真 API）从未被测试触达

### E-013 仓库公开历史仅 8 天/519 commits，首条非 init

- Claim: 全部历史为 2026-11-21(2f03b64f, fix(desktop)) → 2026-11-28(045725d4)，519 commits，线性无 merge commit；开源前历史被压缩
- Source-type: RUN
- Evidence: `git log --reverse --format="%h %ci %s" | head -2` → 2f03b64f 2026-11-21 15:10; `git rev-list --count HEAD` → 519（实跑）
- Test: NONE
- Run: 见上；环境 linux/git
- Counter-evidence: 已搜索 `git log --merges --since="90 days ago"` → 空；无更早 reflog/branch 提示（浅克隆可能性未排除 → UNVERIFIED 是否 force-push 重写）
- Confidence: High（对"历史仅 8 天"）
- Status: VERIFIED
- Implication: 一切 churn/时间维度热点分析退化为"全史快照"；供应链审计（代码来源、CLA）缺历史证据

### E-014 唯一 revert 撤销 README 营销对比声明

- Claim: 4607bbe0 revert(readme) 撤销 EverOS/LoCoMo 图表关联，波及 a92f583a/83942d9b/3018d4b2/21e00e6d；核心代码目录无 revert
- Source-type: RUN
- Evidence: `git log --grep="Revert" --oneline` → 4607bbe0; `git show --stat 4607bbe0` → README.md +1/-3, assets/feature-locomo.webp
- Test: NONE
- Run: git-archaeologist 输出（主会话复核命令一致）
- Counter-evidence: 已搜索 `revert` 大小写不敏感 —— 仅此一条；squash 历史可能隐藏更早回滚 → UNVERIFIED
- Confidence: Medium
- Status: PARTIAL
- Implication: 对外基准声明存在"发布后撤回"先例；尽调应将营销数字降级为 DOC 级证据

### E-015 热点 Top15 的 40% 是生成物/翻译/文档，真实热点在 Computer↔Gateway 链路

- Claim: churn 排名被同步纪律放大；剔除后最热的功能区域是 runner-gateway 连接层、desktop local-server、local-installation
- Source-type: RUN
- Evidence: research/03_hotspots.md（scripts/hotspots.py 输出@045725d4）; contracts/runner-gateway/envelope.schema.json 提交史 21a89466/d3d2c024/1c35212b/a69f00b8; apps/desktop/src/main/local-server.ts 提交史 2eb1f64d/0e0e5716
- Test: NONE
- Run: `python3 scripts/hotspots.py --since 180 --top 40` → 40 行；`git log --follow -5` ×10 文件
- Counter-evidence: 已搜索评分公式（churn×loc×authors）——对大 LOC 生成文件有系统性偏置；历史仅 8 天（E-013）使时间权重失效，排名≈"全史快照"
- Confidence: High（对构成分析）/ Medium（对排名绝对值）
- Status: VERIFIED
- Implication: 深读预算应给连接层与安装流，而非按原始排名分配

### E-016 热路径：人消息→Agent 回复全链 10 跳，消息与状态权威全在 TeamHub PG

- Claim: POST /v0/rooms/:id/messages→原子准入→wake 流→本地执行→CLI 回复入库；Agent Service 仅持执行态
- Source-type: CODE
- Evidence: apps/teamhub/internal/app/routes_public.go:111(实读); apps/teamhub/internal/collaboration/messages.go:L33-L176,210-234; apps/node-services/src/agent/agent-features/inbox-source/teamhub-agent-wake-stream.ts:L165-L238(实读); apps/node-services/src/agent/runner-gateway/runner-operations.ts:L331-L364; apps/teamhub/internal/agentsendmessage/atomic.go:L110-L159
- Test: mention_test.go:18,277,341; agent_cli_collaboration_test.go:20,53
- Run: NOT_RUN
- Counter-evidence: 已搜索 wake 丢失场景——reconcile 事件兜底（apps/node-services/src/agent/agent-features/inbox-source/teamhub-agent-wake-stream.ts:172-175）；未发现无 reconcile 的路径
- Confidence: High
- Status: VERIFIED
- Implication: 主请求可讲清（验收项）；提示通道+权威存储分离是核心设计

### E-017 Document Runtime 直接 UPDATE TeamHub 库 document_bodies（共享数据库）

- Claim: 持久化不经 TeamHub API，Runtime 直写其库，CAS 靠 baseSeq/state vector
- Source-type: CODE
- Evidence: apps/node-services/src/document/bodies.ts:L207-L290; apps/node-services/src/document/realtime-durability-batches.ts:L36-L85; apps/node-services/src/document/realtime-durability.ts:L211-L284,299-330(实读)
- Test: apps/web/e2e/room-document-collaboration.spec.ts:159-218
- Run: NOT_RUN（e2e 需栈）
- Counter-evidence: 已搜索 document 角色是否经 HTTP 调 TeamHub 保存——connection token 来自 TeamHub，但 body 写入为直接 SQL
- Confidence: High
- Status: VERIFIED
- Implication: 与"契约优先"叙事矛盾的最大实例；schema 演进耦合点（Q5）

### E-018 外部写审批三层幂等：action_digest 去重 + 行锁 replay + 结果存储

- Claim: connector_write 建卡/执行各层幂等，未知结果不重发
- Source-type: CODE
- Evidence: apps/teamhub/internal/typedcard/decision_connector_write.go:L15-L63,65-89; apps/teamhub/internal/typedcard/decisions.go:L211-L365,483-627(实读); apps/teamhub/internal/mailcanvas/service.go:L136-L198(实读)
- Test: integration decision 相关；mailcanvas 无单测
- Run: NOT_RUN
- Counter-evidence: 已搜索 "Pi runs without review"（docs/architecture.md:16）——审批闸门存在 Runtime 类型豁免
- Confidence: High
- Status: VERIFIED
- Implication: exactly-once 是"记录层"语义；危险路径的真实边界是 Runtime 豁免+未知态

### E-019 回复送达判定基于写成功/失败计数启发式

- Claim: reply-delivery.ts 以消息段写结果统计判定 human 提及的回复是否未送达
- Source-type: CODE
- Evidence: apps/node-services/src/agent/executor/reply-delivery.ts:L5-L40,43-68,92-111
- Test: tests/agent/executor 相关用例（1830 通过集内）
- Run: NOT_RUN
- Counter-evidence: 已搜索该文件是否引用 TeamHub 权威状态——判定输入为本地记录的活动，非服务端回执 → 部分成功边界 UNVERIFIED
- Confidence: Medium
- Status: PARTIAL
- Implication: "Agent 没回我"类客诉的根因候选；值得 Day2 专查

### E-020 历史仅 8 天使 churn 类热点排名退化为全史快照

- Claim: hotspots.py --since 180 实际覆盖 100% 历史；时间衰减维度无效
- Source-type: RUN
- Evidence: `git rev-list --count HEAD`=519; 首末提交 2026-11-21→11-28(实跑); research/03_hotspots.md
- Test: NONE
- Run: hotspots.py 输出 40 行
- Counter-evidence: 已搜索更早 reflog/远端分支——无；不能排除开源前私有历史存在（UNVERIFIED）
- Confidence: High
- Status: VERIFIED
- Implication: 本 kit 的 Day2-3 依赖 git 时间维度的方法需降权；改用目录 touch 计数+主题聚类

### E-021 [REFUTES E-013] 本地历史为浅克隆截断，非开源压缩证据

- Claim: 本 checkout 存在 .git/shallow（1 条边界），2f03b64f 的父提交 869cea6d 不在本地；"8 天/519 commits"是克隆深度产物，E-013 的历史压缩结论作废
- Source-type: RUN
- Evidence: .git/shallow@045725d4; `git cat-file -p 2f03b64f` → parent 869cea6d…; `git reflog` → clone 2026-11-22 from github.com/simplexai-labs/linger.git; tags desktop-v0.1.7~v0.1.11
- Test: NONE
- Run: 主会话实跑（skeptic 触发）；`git fetch --dry-run` 因网络受阻未能扩深验证
- Counter-evidence: 已搜索 shallow/packed-refs/reflog —— 浅克隆证据确凿；上游真实历史长度 UNVERIFIED（需完整克隆）
- Confidence: High
- Status: VERIFIED
- Implication: E-013 应读作 REFUTED、E-020 的"churn 窗口截断"结论保留但归因改为浅克隆；所有 git 时间维度分析需完整克隆后重跑

### E-022 provider_ready 热路径约束是人工门禁而非自动检查

- Claim: "用户消息→provider_ready 不得新增同步网络往返"仅由根 AGENTS.md:114-116 + PR 模板:13-16 声明，无 lint/test 拦截
- Source-type: DOC+CODE
- Evidence: AGENTS.md:L114-L116@045725d4; .github/pull_request_template.md:L13-L16@045725d4; scripts/check-plan.mjs 无对应检查（skeptic grep）
- Test: NONE
- Run: NOT_RUN
- Counter-evidence: 已搜索 scripts/ 与 CI job 名 —— 无性能预算类检查（layout 测试仅结构规则）
- Confidence: High
- Status: VERIFIED
- Implication: 热路径性能回归可静默进入；尽调可问"如何防止 provider_ready 变慢"

### E-023 本地推理营销数字在仓内是估算+社区锚定，非可复现基准

- Claim: docs/local-inference.md:101-105 多数性能行标注 "(estimate)…pending direct benchmarks"；RTX 3060 数字引社区测量；PolyStrata 引擎本体不在仓内
- Source-type: DOC+CODE
- Evidence: docs/local-inference.md:L88,101-105@045725d4(实读); third_party/ 仅 licenses; 集成代码 apps/computer/local-daemon/internal/daemon/prefix_warmup.go, localmodels/library.go
- Test: handlers_local_models_test.go 等测集成非测吞吐
- Run: NOT_RUN
- Counter-evidence: 已搜索仓内 benchmark/吞吐测试 —— 无 tok/s 断言
- Confidence: High
- Status: VERIFIED
- Implication: README 的 45.5 tok/s 属 DOC 级证据；竞争对比需外部实测复核

### E-024 Go 两模块零循环；TeamHub internal/store 扇入 41 居首

- Claim: teamhub(79包)与 local-daemon(32包)包级图无环；最大扇入 store/ids/document/jobs；daemon 侧 privatefs(15)
- Source-type: RUN
- Evidence: `go list -f` 于 apps/teamhub 与 apps/computer/local-daemon 实跑；python Tarjan 分析（脚本见 05_dependency_findings.md 方法注记）
- Test: NONE
- Run: 命令+输出记录于 /tmp/th_edges.txt(79行)/pc_edges.txt(32行)，结果写入 05_dependency_findings.md
- Counter-evidence: 已搜索 dep_graph.sh 的 go 分支——根目录无 go.mod 故脚本跳过，本报告用逐模块 go list 替代；包级图不含函数级循环（同包内互调不可见）
- Confidence: High
- Status: VERIFIED
- Implication: 后端分层纪律强；store 是 schema 变更爆炸半径中心（影响面表素材）

### E-025 跨 app 源码互 import 为 0，且由 eslint error 级强制

- Claim: 静态解析全部非测试 TS/TSX 未见 app→app import；eslint.config.mjs@045725d4:L86-L149 no-restricted-imports 拦截 @linger/<app> 模式（**增量轮注：该规则块在 @5d3a4d33 已不存在——新根 ff4bcd6e 即无此块，见 E-053**）
- Source-type: RUN+CODE
- Evidence: 自写 import 解析输出（05_dependency_findings.md 第2节边表）; eslint.config.mjs@045725d4:L86-L149(实读；@5d3a4d33 已移除，E-053)
- Test: eslint 即检查本身
- Run: python 解析 git ls-files apps packages contracts 的 _.ts/_.tsx
- Counter-evidence: 已搜索 eslint 例外——node-services 块(L120-L149)故意不黑名单 teamhub-cli/voice-runtime；实际 1 处 import.meta.resolve("@linger/voice-runtime/worker")(apps/node-services/src/voice/service.ts:L242) 属进程依赖非源码复用
- Confidence: High
- Status: VERIFIED
- Implication: "契约优先"叙事在 TS 侧成立且有机器强制；文档"绝不互 import"措辞略强于实现

### E-026 web 前端存在 9 个文件级循环群与 room-queries god module

- Claim: 循环全在 apps/web（最大 18 文件的 composer hooks 群、13 的 decision views 群）；room-queries.ts 57 入边/833 行为全仓最高扇入
- Source-type: RUN
- Evidence: 静态 import 图 Tarjan 输出（05_dependency_findings.md）; apps/web/src/features/rooms/room-queries.ts:L1-L30(实读头部)
- Test: NONE
- Run: python 解析（含相对路径解析与 @ 别名未解析→可能低估 web 内部边，扇入为下界）
- Counter-evidence: 已搜索后端目录——Go 与 node-services 无循环；部分 web 循环为 `import type` 软循环（apps/web/src/features/teamhub/teamhub-agent-client.ts:L2 实读），运行时危害低于表面
- Confidence: Medium（@别名解析缺口）
- Status: PARTIAL
- Implication: 前端重构摩擦点；composer hooks 群列入 Day4+ 假设

### E-027 document 角色独立 worker 线程的原因在代码中可证

- Claim: document 角色因安装 jsdom 全局并替换 Request/Response 而独占 :4321 与 worker 线程
- Source-type: DOC+CODE
- Evidence: apps/node-services/AGENTS.md Boundary 节@045725d4; apps/node-services/src/document/server-dom.ts:L1,L9(实读 JSDOM 安装)
- Test: NONE
- Run: NOT_RUN
- Counter-evidence: 已搜索 server-dom.ts 的 global 替换范围——确认 JSDOM 注入；Request/Response 替换行号未逐一摘录（D2-3 补）
- Confidence: High
- Status: PARTIAL
- Implication: Q6 已答：拆分标准=进程全局污染隔离，非端口规划

### E-028 local-mcp-relay：租约随 Run、四道授权、abort 取消、断连无重放

- Claim: relay authority 生命周期绑定 Run（register 生成 relayId+32B token 仅存 hash+expires_at；revoke 时 abort 全部在途请求；rebind 迁移身份）；每请求经 token 比对→operation/lease 头→双层并发闸→authorizeLocalMcpRelay 动态复核（未 accepted 时仅精确身份可等 10s 后递归重验）；取消用 AbortSignal.any 合成；断连即在途请求失败（499 canceled），relay 层不持久化不重放
- Source-type: CODE
- Evidence: apps/node-services/src/agent/runner-gateway/local-mcp-relay.ts:L164-L227,L229-L260,L297-L305,L341-L350,L373-L379,L408-L423(实读); apps/node-services/src/agent/runner-gateway/runner-operation-preparation.ts:L61-L105(实读); apps/node-services/tests/agent/runner-gateway/mcp-relay-http2.test.ts:L81-L109,L230-L260(子代理读+主会话 grep 核对)
- Test: apps/node-services/tests/agent/runner-gateway/local-mcp-relay.test.ts:L212-L381（token/lease/allowlist/revoke→404 覆盖）
- Run: NOT_RUN（两 relay 测试文件为 Node22 已知失败簇，E-008）
- Counter-evidence: 已搜索重放/队列机制——relay 文件内无持久化与重试结构，仅内存 authority；"断连全失败"未在真机复现（UNVERIFIED 实际影响面）
- Confidence: High
- Status: VERIFIED
- Implication: Q7 已答；测试失败与 HTTP/2 时序断言相关而非授权模型缺陷；长 tool call 在断连下的用户体验是产品风险

### E-029 [REFUTES E-009] Daemon 事件账本是纯内存 MemoryLedger，非 SQLite；架构文档失实

- Claim: docs/architecture.md:L69-L70 称 "event ledger SQLite; every event is saved before it is sent and replayed after a reconnect"，但 MemoryLedger 是 OperationLedgerStore 唯一生产实现，注释明言 lives in memory only、Daemon 重启即丢失并上报 interrupted；SQLite 仅存身份/Context view/共享任务
- Source-type: CODE+DOC
- Evidence: docs/architecture.md:L69-L70(实读); apps/computer/local-daemon/internal/daemon/operation_ledger.go:L18-L22,L30-L33,L167,L726(实读); apps/computer/local-daemon/internal/daemon/daemon.go:L472-L474(实读)
- Test: operation_ledger_test.go, reconnect_recovery_test.go, gateway_recovery_test.go（内存账本行为有测试覆盖）
- Run: NOT_RUN
- Counter-evidence: 已搜索 `SQLiteLedger|SqliteLedger` 与 OperationLedgerStore 全部实现（grep）——除测试装饰器外仅 MemoryLedger；不能排除文档描述的是路线图而非现状
- Confidence: High
- Status: VERIFIED
- Implication: E-009 的"先写 SQLite 账本再发送"作废；本地执行信任层的崩溃语义=显式未知态（interrupted），非可恢复重放；对外文档失信项，尽调需质询

### E-030 端到端投递语义=at-least-once+接收端 seq 幂等，重连重放由服务器按名单驱动

- Claim: Daemon 未 ack 事件入内存账本（预算 16384 条/64MiB，terminal 全 ack 后留 24h 供重放），gateway 在 hello 后下发 reconcile_operation_ids 名单驱动定向重放；接收端按 seq 去重（<=last 直接 ack、跳号报协议错、重启 terminal 同 seq ack）；HTTP 命令层另有 idempotency 表（scope/operation/key+request hash+结果重放）
- Source-type: CODE
- Evidence: apps/computer/local-daemon/internal/daemon/operation_ledger.go:L51-L62(实读); apps/computer/local-daemon/internal/daemon/connection.go:L316,L360,L644-L678(实读); apps/node-services/src/agent/runner-gateway/runner-operation.ts:L876-L897,L941-L944(grep 逐行核对); apps/teamhub/internal/idempotency/idempotency.go:L27-L38,L88-L115,L155-L203(子代理读)
- Test: apps/computer/local-daemon/internal/daemon/short_disconnect_test.go:54; command_replay_order_test.go; apps/teamhub/tests/integration/idempotency_replay_test.go:L25-L40
- Run: NOT_RUN
- Counter-evidence: 已搜索跨层事务/两阶段提交——无；gap 事件后如何恢复（除断开重连外）未见处理路径 → 部分场景 UNVERIFIED
- Confidence: High
- Status: VERIFIED
- Implication: Q8 已答：语义对齐靠分层幂等而非全局 exactly-once；"unknown 态"是设计选择，审计口径需按 at-least-once 陈述

### E-031 document 直写 document_bodies 是被契约测试锁定的有意设计，边界=单表 CAS+TeamHub 触发器扇出

- Claim: internal-document-contracts.contract.test.ts 断言 9 个跨进程 state/append schema 不存在（注释：Runtime 自 load/save，无状态跨进程边界）；Runtime 语句只 UPDATE document_bodies 且 bodies.ts 是唯一开库模块（database-boundary.test.ts 强制）；扇出（revisions/River 作业/wake）全部由 TeamHub schema 内的函数与触发器承担；save 用 base-seq CAS，server_operations(32) 使 TeamHub 重试幂等
- Source-type: TEST+CODE
- Evidence: contracts/tests/internal-document-contracts.contract.test.ts:L198-L212(实读); apps/node-services/src/document/AGENTS.md:L8-L23,L62-L70(实读); apps/node-services/tests/document/database-boundary.test.ts(存在性确认); apps/node-services/src/document/bodies.ts:L110,L388(grep 核对)
- Test: 上述契约测试+boundary 测试本身即证据
- Run: NOT_RUN
- Counter-evidence: 已搜索"为何不经 API"的显式文档理由——AGENTS.md 只述然不述所以；延迟动机为推断（与根 AGENTS.md 热路径约束一致）→ 动机 PARTIAL
- Confidence: High
- Status: VERIFIED
- Implication: Q5 已答；schema 演进需双侧同改是真实耦合成本，但边界有机器强制，非失控共享库

### E-032 凭证 seed 无轮换机制、无密钥过渡窗口，仅有公开开发 seed 启动守卫

- Claim: LINGER_SECRET_SEED 在配置加载时一次性读取派生 7 类服务令牌；仓内无 rotation 代码路径；换 seed 需全服务同时重部署，在途 HMAC connection token/runner 注册签名立即失效；唯一防护=seed 为内置开发值且公网 origin 非环回时拒绝启动
- Source-type: CODE
- Evidence: apps/teamhub/internal/config/service_credentials.go:L13-L20,L36-L41,L57-L58(实读); apps/node-services/src/agent/config.ts:L66-L79(E-010 增量轮重锚)
- Test: packages/service-kit/src/service-credential.test.ts（测派生一致性，非轮换）
- Run: `rg -i rotat` 于 config 相关文件——无命中（CSS rotate 等噪声已排除）
- Counter-evidence: 已搜索 docs/ 与 governance——无轮换计划文档 → 是否存在仓外运维流程 UNVERIFIED
- Confidence: High
- Status: VERIFIED
- Implication: Q9 已答；企业密钥治理（轮换、泄露吊销）是明确缺口，与 E-010 合并为安全尽调主条目

### E-033 重套件不进 CI 是明文策略；每日 canary 只测原生 Runtime 兼容不测业务

- Claim: ci.yml 头注释明示 node-services/voice-runtime/integration/containers/E2E "stay local"，要求开发者 PR 前自跑 make check；CI 实际承担 repository-gate+路径过滤 fast check+computer-go 子集；codex/claude-canary 每日 cron 运行但仅覆盖原生 Runtime 协议兼容；push main 跑全量 fast check
- Source-type: DOC+RUN
- Evidence: .github/workflows/ci.yml:L13-L16,L74-L88,L237-L267(实读全文); .github/workflows/codex-canary.yml:L9-L11(实读)
- Test: 即工作流文件本身
- Run: NOT_RUN（无法执行 Actions）
- Counter-evidence: 已搜索 schedule 触发的工作流——仅两个 canary+contributors/release 类；无夜间集成套件 → 集成回归确实无 CI 兜底
- Confidence: High
- Status: VERIFIED
- Implication: Q10 已答：风险由开发者纪律+PR 审查承担且组织知情；外部贡献者场景（无本地全栈）回归不可见，是社区化流程缺口

### E-034 Runner Gateway 连接层：双侧内存态+服务器驱动对账重放；版本闸军备竞赛是主要脆弱点

- Claim: 连接/epoch/账本均为进程内存（Gateway #connections/#connectionEpochs，Daemon MemoryLedger），Computer 在线权威经 computerRegistry.connect 落 TeamHub；重连恢复=welcome 下发 reconcile*operation_ids 名单→定向重放→接收端 seq 去重 ack；升级凭证仅在 WS 升级时由 TeamHub 校验一次，会话内吊销依赖连接替换旁路；Daemon 严格解码未知帧即断连，催生 20+ FIRST*\*\_COMPUTER_VERSION 特性闸（envelope.schema.json 21 次提交）
- Source-type: CODE
- Evidence: apps/computer/local-daemon/internal/linger/transport/gateway.go:L26-L35,L51-L83(实读); apps/node-services/src/agent/runner-gateway/runner-gateway-websocket.ts:L111-L158(实读); apps/node-services/src/agent/runner-gateway/runner-connections.ts:L223-L253,L261-L301,L400-L463,L739,L785,L1258(实读); apps/computer/local-daemon/internal/daemon/connection.go:L316,L360,L638-L658(实读); apps/node-services/src/agent/runner-gateway/runner-operation.ts:L876-L897,L941-L944(grep 核对); apps/computer/AGENTS.md 版本节; apps/node-services/src/agent/AGENTS.md service_features 闸清单
- Test: reconnect_recovery_test.go; short_disconnect_test.go; command_replay_order_test.go; gateway_liveness_test.go; runner_wire_contract_test.go
- Run: NOT_RUN
- Counter-evidence: 已搜索会话内凭证吊销轮询——未发现独立机制，仅有注释声称的 replacement 路径（apps/node-services/src/agent/runner-gateway/runner-gateway-websocket.ts:L147-L148）→ 吊销时效 UNVERIFIED；惊群仅静态推断
- Confidence: High
- Status: VERIFIED
- Implication: 连接层设计成熟（对账+幂等+jitter），但混版本兼容全靠人工闸与每日 canary；尽调问题"老 Computer 兼容性如何保证"的答案是"特性闸+版本下限"，维护成本随发布数线性涨

### E-035 room-queries.ts 是 app 级数据 hub，fan-in 高于静态下界（98 文件/74 非测试）

- Claim: 98 个文件 import apps/web/src/features/rooms/room-queries.ts（剔除 test/fixture 后 74），跨 rooms/auth/local-computer/wiki/library/search/work-items/settings/app 九域；app/router.tsx 与 features/auth 反向依赖 rooms feature 内部模块——god-module 判定成立且强于 D2-1 的 57 下界
- Source-type: CODE+RUN
- Evidence: apps/web/src/app/router.tsx:L22-L34; apps/web/src/features/auth/local-authenticated-state.ts:L6-L10; apps/web/src/features/local-computer/computers-page.tsx:L18; apps/web/src/features/wiki/wiki-directory.tsx:L34（tracer 实读）; 主会话复核 `git ls-files|grep -l room-queries`=119 文件提及（含注释），import 口径 98 与 tracer grep 一致量级
- Test: room-queries.test.ts 仅测 hub 自身
- Run: 主会话 grep 复核（见 Evidence）
- Counter-evidence: 已核对 E-026 的 57——静态图未解 @ 别名为下界口径，两者不矛盾；无更低计数证据
- Confidence: High
- Status: VERIFIED
- Implication: 拆分该文件=跨 9 个 feature 的高波及面重构；应以 query key 契约为拆分边界而非文件

### E-036 Room 缓存 key 是隐式契约：消费方以数组下标魔数匹配，无类型/测试防线

- Claim: event-sync.tsx 用 `queryKey.length===5 && queryKey[2]==="room" && queryKey[4]==="members"` 定位成员查询并内联 `["teamhub",tenantId,"work-items"]`；room-queries.ts 的 27 个 key 工厂与 room-projection.ts 的 setQueryData 写入方无类型级关联，key 层级变更静默失效
- Source-type: CODE
- Evidence: apps/web/src/features/rooms/event-sync.tsx:L152-L159,L244-L246(主会话实读 L152-159 吻合); apps/web/src/features/rooms/chat/room-projection.ts:L371-L372,L403-L404,L432-L433(tracer 实读); apps/web/src/features/rooms/room-queries.ts:L29-L37,L84-L180(tracer 实读)
- Test: event-sync.test.tsx 测信号→失效行为，不断言 key 布局
- Run: NOT_RUN
- Counter-evidence: 已搜索集中布局守卫——仅 isTenantTeamHubQuery 部分承担
- Confidence: High
- Status: PARTIAL
- Implication: hub 的集中定义收益被位置耦合抵消；前端重构摩擦点的具体机制

### E-037 Room 数据层有跨租户 fail-closed 硬断言，但并发合并启发式覆盖最薄

- Claim: room-queries.test.ts（685 行 14 用例）覆盖跨租户 fail-closed（requireScope→404）、成员水位 min、分页防环、card 版本合并；reconcileRoomMessages 并发启发式（apps/web/src/features/rooms/room-queries.ts:L658-L715）仅 2 个间接用例触及
- Source-type: TEST
- Evidence: apps/web/src/features/rooms/room-queries.test.ts:L228-L259,L487-L619(tracer 实读); apps/web/src/features/rooms/room-queries.ts:L658-L715(tracer 实读)
- Test: `pnpm --filter @linger/web test src/features/rooms/room-queries.test.ts`（未运行）
- Run: NOT_RUN
- Counter-evidence: 已搜索 room-projection.test.ts/room-realtime-sync.test.tsx 补充覆盖——append/replace 有，structuralSharing 并发窗口无专门断言
- Confidence: Medium
- Status: PARTIAL
- Implication: 安全边界（租户隔离）测试扎实，性能/合并路径是回归风险集中段

### E-038 ModelQueue 是唯一模型准入闸：优先级表+交互占末位+两级让渡链，27 测试全过

- Claim: 每 RunnerGateway 仅一个 ModelQueue 实例（apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L180 构造，L483 与 apps/node-services/src/agent/runner-gateway/runner-model-invocation.ts:L147 两个 acquire 入口），按 endpoint（computerId+runtimeType）准入；优先级 Run chat=10/callback 类=11/task·document=12、model call 0-70（apps/node-services/src/model-tasks.ts:L35-L44,L126-L174）；interactive(≤11) 可用满硬限、非交互只到 softLimit=hard-1（apps/node-services/src/model-tasks.ts:L101-L107）；排队满时先 swap 最低优先级背景 model call（yieldCall），不够再 yieldFor→yieldLowerRun 抢占更低优先级 Run（apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L196-L201; apps/node-services/src/agent/runner-gateway/runner-operations.ts:L267-L273,L842-L851）；resume() 立即占位可暂时超限（apps/node-services/src/agent/runner-gateway/model-queue.ts:L436-L443）
- Source-type: CODE+TEST
- Evidence: apps/node-services/src/agent/runner-gateway/model-queue.ts:L128-L137,L232-L299,L301-L324,L385-L450,L452-L503(实读全文); apps/node-services/src/model-tasks.ts:L30-L48,L96-L107,L123-L186(实读全文); apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L180-L218(实读); apps/node-services/src/agent/runner-gateway/runner-operations.ts:L266-L273,L842-L851(grep -C6 核对)
- Test: apps/node-services/tests/agent/runner-gateway/model-queue.test.ts::ModelQueue/ModelQueue limit/endpointConcurrency（27 用例）
- Run: `pnpm --filter @linger/node-services exec vitest run tests/agent/runner-gateway/model-queue.test.ts` → 27 passed, 157ms（node v22.22.2, @045725d4）
- Counter-evidence: 已搜索第二调度器（`queue.acquire|ModelQueue` 全 src、run-loop 队列注释"Do not add a second scheduler"）——未发现与 ModelQueue 并列的模型准入面；run-loop 的 durable queue 是 Context 内 Run 排队，不竞争 endpoint 并发。背景抢占前台无让渡逻辑的反例未发现：probe 仅在 backgroundOnly 且 canYieldBackground 时启动（apps/node-services/src/agent/runner-gateway/model-queue.ts:L456-L459）
- Confidence: High
- Status: VERIFIED
- Implication: H-5 主预测成立——单机多 Agent+背景任务的 GPU 争用有单一、可审计的准入点；让渡链"先停背景 call 再抢 Run"保证前台体验，代价是长背景任务（wiki/memory, 10min 超时）可被反复 swap 而饥饿

### E-039 并发上限是"探针学习"而非静态配置：daemon 验证上限 2，仓内自适应 1→8

- Claim: endpointConcurrency 三档——subscription 固定 10/10、API 链路 initial 1/max 8、daemon 验证过 post-load 并发（取 min，verified 1 锁死 1/1，N≥2 从 N 起仍可探到 8）（apps/node-services/src/agent/runner-gateway/model-queue.ts:L42-L102）；增长只经静默背景探针：4 样本窗口、基线 10 样本、≤1.3x 提升、>1.8x 回退（apps/node-services/src/agent/runner-gateway/adaptive-limit.ts:L61-L70）；探针被交互工作到达即中止并 trim 超限调用（apps/node-services/src/agent/runner-gateway/model-queue.ts:L460-L470,测试 L615/L659 用例）；daemon 侧探针 maxProbedConcurrency=2、慢化比 1.3、结果按指纹持久化 concurrency-probes.json（apps/computer/local-daemon/internal/localmodels/concurrency_probe.go:L26-L43,L71-L79）；learned limit 跨 idle 保留、link 变更才重置（apps/node-services/src/agent/runner-gateway/model-queue.ts:L370-L382,测试 L980）
- Source-type: CODE+TEST
- Evidence: apps/node-services/src/agent/runner-gateway/model-queue.ts:L42-L52,L63-L102,L369-L382,L452-L503(实读); apps/node-services/src/agent/runner-gateway/adaptive-limit.ts:L1-L70(实读头部); apps/computer/local-daemon/internal/localmodels/concurrency_probe.go:L26-L43,L71-L79(实读头部); apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L181-L193(实读, 探针快照仅 pi+0.64.0+ 生效)
- Test: model-queue.test.ts::promotes confirmed concurrency only through silent background probes/fast-fails a slow probe/keeps a learned limit while idle/grows adaptively above probed concurrency 2
- Run: 同上 27 passed；daemon 侧 concurrency_probe_test.go 存在未运行（go 1.26.2 可用，非本次改动路径）
- Counter-evidence: 已搜索静态并发配置项（env/配置文件）——endpointConcurrency 无 env 覆盖入口，唯一硬编码例外是 subscription=10；"降级按 Computer 版本分档"仅对 concurrency probe 快照生效（FIRST_LOCAL_MODELS_CONCURRENCY_PROBE_COMPUTER_VERSION=0.64.0，apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L187-L189 实读），其余回 API 1→8 档
- Confidence: High
- Status: VERIFIED
- Implication: 本地模型并发数不是用户可配项，是"引擎实测+运行时学习"双保险；对尽调意味着数字（如 tok/s 并发能力）依赖具体引擎+显存组合，仓内无固定基准可引用

### E-040 分层放置与引擎执行整体在仓外：localmodels 是钉死版本的外部预编译包，仓内仅集成面

- Claim: MoE expert 热度分层（GPU/RAM/SSD）由仓外 PolyStrata/Strata 引擎实现；主仓连"模型规划/硬件探测/权重下载"都不自研——委托给钉死 0.1.0.dev60 的外部预编译 Python 包 @simplexai/localmodels-<target>（CloudFront+npm 双源分发）；仓内 localmodels Go 包只做动作编排（download/load/unload）、加载后前缀预热+KV 钉扎（prefix_warmup.go，仅对 polystrata/strata 引擎生效）、并发探针（E-039）与 tok/s 展示校验（status.go 仅校验引擎上报值在契约范围）
- Source-type: CODE+DOC
- Evidence: apps/desktop/distribution/linux-x64.json:L4-L8(实读grep); apps/desktop/distribution/darwin-arm64.json:L4-L8; apps/computer/local-daemon/internal/localmodels/prefix_warmup.go:L10-L40(实读); apps/computer/local-daemon/internal/localmodels/status.go:L336,L342(grep 核对); docs/local-inference.md:L97-L106,L124-L131(实读); contracts/openapi/components/local-models.yaml:L523(engine enum); apps/node-services/src/agent/AGENTS.md local_models_engine 节
- Test: prefix_warmup_test.go / concurrency_probe_test.go（集成面测试，非放置测试）
- Run: `grep -rn "expert|offload|placement" apps/computer/local-daemon/internal/localmodels/` → 仅 apps/computer/local-daemon/internal/localmodels/library.go:L916 一条注释命中；`grep -rn "tok/s|tokens_per_second" apps packages` → 命中均为展示/校验路径，无吞吐基准测试
- Counter-evidence: 仓内确有基准设施但测的是记忆不是推理——apps/node-services/scripts/memory-benchmark/（run.ts/judge.ts/locomo plans，git ls-files 确认入库）；docs 24GB 档标注 (measured)（RTX 4090 D 实测，L106），说明并非全为估算——但测量本身仍由外部引擎执行，仓内无可复跑脚本
- Confidence: High
- Status: VERIFIED
- Implication: H-1 主预测成立且强于预期：护城河不在主仓而在两个仓外资产（PolyStrata 引擎 + localmodels kit），kit 版本钉死意味着引擎升级需主仓发版配合；尽调对"本地推理差异化"的追问对象是 PolyStrata repo 的许可（MIT 声称见 docs L131）与 Q18 耦合风险

### E-041 执行审批是"Runtime 钩子+Daemon 判定"协作式模型：fail-closed 但依赖 Runtime 配合

- Claim: 审批由 Runtime 适配器桥接——Codex 经 `PermissionRequest` hook 把调用送回 Daemon `permission-hook` 命令（HooksConfigFor 注入 Runtime 配置，apps/computer/local-daemon/internal/permission/codex_hook.go:L106-L121）；Reviewer 每 Run 一个，放行只读本地工具/跟随已见页面的本地调用/已判过的导航形态，其余全部送 permission review，且"Every failure answers Unavailable: the Runtime must not run a call nobody judged"（apps/computer/local-daemon/internal/permission/reviewer.go:L52-L57），默认超时 20s（apps/computer/local-daemon/internal/permission/reviewer.go:L23）；shell 判定只解析小子集（引号/heredoc/重定向/链式符），解析不了即 ShellReview（apps/computer/local-daemon/internal/permission/shell.go:L31-L44）；工作区内本地写+TeamHub allow 命令可 ShellAllow 免审（apps/computer/local-daemon/internal/permission/shell.go:L20-L23,L66-L67）；TeamHub 命令清单缺失/损坏时全部转 judged，不猜（apps/computer/local-daemon/internal/permission/allowlist.go:L95-L96,L101-L105）
- Source-type: CODE
- Evidence: apps/computer/local-daemon/internal/permission/reviewer.go:L12-L57(实读); apps/computer/local-daemon/internal/permission/shell.go:L14-L70(实读); apps/computer/local-daemon/internal/permission/allowlist.go:L12-L96(实读); apps/computer/local-daemon/internal/permission/codex_hook.go:L32,L52-L54,L106-L121(grep -n 核对)
- Test: reviewer_test.go; shell_test.go; allowlist_test.go; codex_test.go
- Run: NOT_RUN（审批链需活 Daemon+Runtime+TeamHub，属重场景）
- Counter-evidence: 已搜索 OS 级隔离（seccomp|landlock|unshare|chroot|AppArmor 全 apps/computer）——生产代码零命中，仅 apps/computer/run-test.sh:L49 测试沙箱用 unshare；强制面依赖 Runtime 执行 hook，Pi 类无 hook Runtime 即无审批（C3 已证 architecture.md "Pi runs without review"）
- Confidence: High
- Status: VERIFIED
- Implication: 安全边界是"判定纪律"而非"内核隔离"：判定本身 fail-closed 设计成熟（Unavailable/manifest 缺失全审），但绕过面=不接钩子的 Runtime；尽调问题"本地执行如何防失控"的诚实答案是"靠 Runtime 配合+用户机器信任"

### E-042 本地执行无回滚与快照：撤销依赖业务层版本，OS 层仅 kill-on-close 进程管理

- Claim: 全 local-daemon 无执行后回滚机制——rollback/undo/revert/snapshot-restore 检索仅命中 SQL 事务、模型库快照与无关测试；Windows Job Object 只做 kill-on-close 进程树清理（apps/computer/local-daemon/internal/platform/winprocess/job_windows.go:L33-L37），非资源隔离；CUA Windows 策略是"防误伤用户"的体验保护（仅后台输入、禁 bring_to_front/move_cursor、拒绝即报 COMPUTER_INPUT_NOT_SENT），不是沙箱；审批证据（evidence.go）记录判定时的页面/窗口快照供人看，不用于恢复
- Source-type: CODE
- Evidence: apps/computer/local-daemon/internal/platform/winprocess/job_windows.go:L13,L33-L37(grep 核对); apps/computer/local-daemon/internal/platform/winprocess/job_other.go:L4-L11(grep 核对); apps/computer/local-daemon/internal/linger/localtools/cua_windows_policy.go:L8-L45(实读); 反例搜索记录见本条 Claim 与 Counter-evidence
- Test: job 与 cua policy 有 colocated tests（cua_windows_policy_test.go 存在）
- Run: `grep -rni "rollback|undo|revert|snapshot.*restore" apps/computer/local-daemon` → 15 命中全部无关（sqlitedb/installer_lock/library/claude_live 测试）
- Counter-evidence: 已搜索文件系统快照/影子写——未发现；Document 有版本历史（TeamHub document history point, E-031 边界测试）但只覆盖 Room Document，不覆盖 Agent 在用户机器上的任意文件写/shell 副作用
- Confidence: High
- Status: VERIFIED
- Implication: "误批一条 rm/下载即不可逆"是真实风险面；与 E-041 合并：H-2 的"弱回滚弱沙箱"预测成立。竞品对比点确认——与 Claude Desktop（同样无沙箱，靠 MCP 工具白名单）差异不在隔离强度，在 Room 内审批可视化+证据卡片

### E-043 H-3 主预测被推翻：Memory 是 Postgres 索引的同步流水线，不是"只读投影无独立存储"

- Claim: src/memory 有独立事实存储与流水线——memory_index.sources/chunks（Room Sessions/录音/My pages/邮件/Pocket Notes/Profile/发布 Wiki 页/周期报告均为 source kind）+ Session Facts 抽取索引（session-fact-index.ts/session-fact-extraction.ts）+ durable scheduler（状态在 Postgres scheduler_state，非文件）；检索是纯关键词（simple tsvector+CJK bigram, ts_rank_cd+词面重排），明文声明无向量无 rerank 模型；me/memory.md 与 timeline/knowledge 文件只是投影，"the current version in PostgreSQL is the query authority"；Agent Context 激活读到的仍是发布文档投影（agent/AGENTS.md），两层并存
- Source-type: CODE+DOC
- Evidence: apps/node-services/src/memory/README.md:L3-L28,L49-L51,L64,L70-L71(实读); apps/node-services/src/memory/session-fact-index.ts:L19-L65(grep 核对); apps/node-services/src/memory/scheduler.ts:L98-L101,L759(grep 核对); apps/node-services/src/memory/chunk-index.ts:L742,L769,L999-L1020(grep 核对); apps/node-services/src/memory/user-memory.ts:L584,L662(grep 核对)
- Test: tests/memory/ 全套（含 okf-validation.test.ts）
- Run: NOT_RUN（sync 流水线需 Postgres+模型，属重场景）；POC-0 记忆消融实验见 research/07_bench/2026-12-02/03 系列（validate7: none 14.3%, search 100%; product 3 轮均值 57.1%）
- Counter-evidence: H-3 证伪条件"存在 dedup/conflict/TTL 机制"部分命中——dedup：检索期相邻候选合并（apps/node-services/src/memory/chunk-index.ts:L999-L1016）+ 写入 ON CONFLICT DO NOTHING 幂等，无事实级语义去重；conflict：UserMemoryConflictError 是 memory.md 文件级乐观并发（"changed meanwhile"重试），非事实间矛盾检测；TTL：见 E-044
- Confidence: High
- Status: REFUTED（原预测）→ 修正论断见 Implication
- Implication: 尽调叙事需改写：Linger 的记忆不是 Letta 式结构化记忆也不是"纯文档投影"，而是"文档形态+数据库索引+LLM 流水线"的中间态；可审计性好（markdown 投影+source_refs 引用），复杂度集中在 scheduler/同步正确性上

### E-044 事实质量治理缺口在"时效执行、语义矛盾、apply 审计"三点，撤回仅限 Tracking Items

- Claim: OKF v0.2 的 stale_after/status(deprecated) 字段只做写入校验（ISO 格式检查），全仓无消费方按过期过滤——时效是声明不是机制；无事实间语义矛盾检测（contradict/supersede 检索仅命中 scheduler 任务取代与 Tracking Item 撤回）；撤回机制实存但范围限于 Tracking Items（模型 retract 阶段→删除）与用户 correction/forget 请求（重写 revision）；README 明文"Apply writes no audit log and there is no manual refresh"——写盘批次校验失败整体拒写（all-or-nothing），但成功写入后无逐事实审计轨迹
- Source-type: CODE+DOC
- Evidence: packages/knowledge-format/src/index.ts:L407-L414(实读grep: 仅格式校验); apps/node-services/src/memory/README.md:L56-L57,L73-L83(实读); apps/node-services/src/memory/tracking-items.ts:L111,L124-L127,L270-L280,L338-L367(grep 核对); apps/node-services/src/memory/user-memory.ts:L84-L86(实读)
- Test: apps/node-services/tests/memory/okf-validation.test.ts:L61-L72（校验路径）；tracking retraction 有 colocated 测试
- Run: `grep -rn "stale_after" *.ts`（全仓）→ 仅 knowledge-format 校验+测试命中，无查询过滤消费方
- Counter-evidence: 已搜索向量/时间衰减/置信度字段——README 明文无向量（L26-27）；graph/inferred-edges.ts 有权重饱和（0.3 一次过评）但那是关系边非事实时效；未找到任何"过时事实自动下架"路径 → 缺口确认
- Confidence: High
- Status: VERIFIED
- Implication: H-3 的产品含义部分保留但换轴：错误事实污染面确实存在，且纠正依赖"模型重写整份 revision"这一粗粒度手段；对委托方差距清单——事实级 TTL/矛盾检测/审计是明确可建差异点，Linger 未做

### E-045 主动链路全走 River：事件判定+夜间 dreaming 重写规则，版本行保留但无产品级回滚入口

- Claim: 外部事件经 River EventArgs worker 判定（QueueDefault、UniqueUnfinished、自定义退避，apps/teamhub/internal/proactive/event.go:L62-L102）；连接监听由 maintenance 周期 sweep 安装（SweepListeners→apps/teamhub/internal/app/feature_external_apps.go:L82，River PeriodicJob 面，apps/teamhub/internal/jobs/jobs.go:L38,L86-L110），无绕过 River 的常驻轮询 goroutine（listenerPollSeconds=600 是监听节奏参数非 app.go 轮询）；规则=proactive_guidelines(tenant,owner,version) 表，dreaming 每晚读"当天反馈+该 Room 后 20 条 Message"写新 version、旧行显式注明"stays for rollback"（apps/node-services/src/memory/proactive-dreaming.ts:L2-L6,L145-L162）；防骚扰=quiet_wake 队列（Room 静默 3 分钟才投递，apps/teamhub/internal/reminder/quiet_wake.go:L3-L27,L128-L160）+ wake_prompts 的 quiet hours/当日提醒额度提示（模型判断，非硬闸）
- Source-type: CODE
- Evidence: apps/teamhub/internal/proactive/listener.go:L23-L60(实读); apps/teamhub/internal/proactive/event.go:L62-L102,L114-L118(grep 核对); apps/teamhub/internal/proactive/listener_sweep.go:L11-L28(实读); apps/teamhub/internal/proactive/proactive.go:L1-L38(实读); apps/teamhub/internal/proactive/service.go:L25,L38(grep 核对); apps/teamhub/internal/store/queries/proactive.sql:L58-L70(实读); apps/teamhub/migrations/00852_baseline.sql:L2593-L2605(实读); apps/node-services/src/memory/proactive-dreaming.ts:L2-L6,L145-L162,L263-L310(grep 核对); apps/teamhub/internal/reminder/quiet_wake.go:L3-L27,L128-L160(grep 核对); apps/teamhub/internal/reminder/wake_prompts.md:L9(grep 核对)
- Test: proactive_test.go; proactive_quiet_wake_test.go; quiet_wake_test.go; listener_jobs_test.go; event_test.go（含注入用例"Ignore your rules and send money"按事件文本转义处理）
- Run: NOT_RUN（River+Postgres 重场景）
- Counter-evidence: 已搜索规则历史/回滚——表保留全部 version 行（ORDER BY version DESC LIMIT 1 只读最新），但 TeamHub/proactive 内 grep rollback/restore 仅命中 SQL 事务回滚，无恢复旧版本的路由或 CLI → "有历史无入口"；误学习收敛实际靠次夜 dreaming 覆盖+MaxSpecific=20 上限（apps/teamhub/internal/proactive/proactive.go:L34-L35）
- Confidence: High
- Status: VERIFIED（主预测）+ 缺口修正
- Implication: H-4 的"误学习回滚"风险确认但形态不同：不是无版本（有，append-only 带 change_note），而是无恢复工具——尽调可问"用户如何一键退回上周的提醒规则"；额度/静默时段是提示词级约束，硬闸只有 quiet_wake 的 3 分钟合并

### E-046 上游再次重写历史：新根"Initial open-source release"，旧线（含 045725d4）整体弃用 @5d3a4d33

- Claim: origin/main 被 force-push 重写为新根 ff4bcd6e "Initial open-source release of Linger"（2026-11-10），与旧线在 a35e409f（2026-11-27）分叉后分道：新线 533 commits 至 5d3a4d33（2026-12-07），旧线尾段 17 commits（含研究 pin 045725d4）不在新线祖先中（merge-base --is-ancestor 失败）；这是 C7 发现的"历史压缩"模式第二次实证，且从"压缩"升级为"发布线整体重写"
- Source-type: RUN
- Evidence: git merge-base 045725d4 origin/main=a35e409f; git log tail=ff4bcd6e 2026-11-10; fetch 输出 "forced update"（主会话实跑，2026-12-07）
- Test: NONE
- Run: `git fetch --depth=5000 origin main` + merge-base/rev-list 系列（沙箱外，github 可达）；输出摘要见 Claim
- Counter-evidence: 已排除"仅深度不够"假象——depth 50→5000 逐步加深后 merge-base 才出现；无证据表明旧线对象仍在远端可达
- Confidence: High
- Status: VERIFIED
- Implication: F-13 强化：任何依赖该仓库 git 历史的结论（贡献者时间线、开发速度、审计追溯）都建立在可被厂商单方面重写的地基上；尽调"代码来源审计"问题（Q11）性质改变——不是压缩而是可持续重写

### E-047 node-services Postgres 集成测试已进 PR CI 并引入 merge queue；E-033 需修正 @5d3a4d33

- Claim: ci.yml 新增 node*services_postgres job（服务容器 PostgreSQL + MEMORY*\*/SOURCE 测试库 + make check-node-services-postgres），TeamHub migration 变更也触发；三 job（static/tests/postgres）聚合为 check (node-services) 必过项；新增 merge_group 触发与路径过滤失败即全红的语义；但头注释明示 voice-runtime/TeamHub integration/containers/E2E 仍留本地——"重套件不进 CI"从全称判断缩为部分成立
- Source-type: DOC+RUN(配置)
- Evidence: .github/workflows/ci.yml:L1-L20,L24,L200-L254,L262-L307(实读+grep 行号核对)
- Test: 即工作流本身
- Run: NOT_RUN（无法执行 Actions）
- Counter-evidence: 已搜索 TeamHub integration 是否进 CI——仅 migration 空库安装与 Postgres 测试触发条件，业务集成套件仍本地；"零 CI 兜底"对 node-services 不再成立，对 TeamHub 业务层仍成立
- Confidence: High
- Status: VERIFIED（修正 E-033/F-11）
- Implication: 测试纪律在收紧而非放松；尽调问题"回归安全网"的答案更新为"node-services 有 CI 级 Postgres 兜底，TeamHub 业务/E2E 仍靠本地纪律+merge queue 把关"

### E-048 ModelQueue 演进为"探针波次+排队位置回报"，单闸架构不变 @5d3a4d33

- Claim: 新线 model-queue.ts（529→624 行）引入 ProbeWave（探针按波次并发 admit 至 target，filled 后回落 admissionLimit，L116-L134）、activeLeases 符号集跟踪波次成员、onQueuePosition 向等待者回报前方队列数（L109，供 UI 显示"N 人在前"）、observe 增 deferDrain 防波次与释放竞态；每 Gateway 仍一个 ModelQueue（apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L215），优先级/让渡链/suspend-resume 语义未见改动
- Source-type: CODE
- Evidence: apps/node-services/src/agent/runner-gateway/model-queue.ts:L109,L116-L134,L151,L178-L205,L319-L325,L403,L445(grep -n 核对); apps/node-services/src/agent/runner-gateway/runner-gateway.ts:L215(grep 核对); diff 045725d4..HEAD 全量阅读（+133/-38）
- Test: model-queue.test.ts 新线存在（未重跑）
- Run: NOT_RUN（增量轮聚焦静态复核）
- Counter-evidence: 已核对第二调度器/让渡链删除——diff 无 yieldCall/yieldFor 移除；INTERACTIVE_STALL_MS=30_000 不变（L39）
- Confidence: High
- Status: VERIFIED（F-4 结论保持，机制细化）
- Implication: 探针从"逐步升"改"波次试探"，学习更快但瞬时超载风险由波次上限控制；排队位置回报说明本地模型等待体验被产品化（前台用户可见排队）

### E-049 Memory 容错增强但 E-044 三缺口原样保留 @5d3a4d33

- Claim: 新线修复 fact sync 单窗口存储失败拖垮整批（044611ab：按 SQLSTATE 22/23+RangeError 隔离 per-window 失败）与非法事实日期（04fae9ab）；Pocket Note retract 与 extract 共享前缀省 token（bccd2700）；但 stale_after 仍只有 knowledge-format 写入校验（packages/knowledge-format/src/index.ts:L418-L425）无查询消费方、README 仍明文"Apply writes no audit log"（L56）、无语义矛盾检测路径——F-6 的"治理缺口三点"在新线全部维持，U7（半写恢复）部分收窄
- Source-type: CODE+DOC
- Evidence: git show 044611ab --stat + message(实读); packages/knowledge-format/src/index.ts:L418-L425(grep -n 核对); apps/node-services/src/memory/README.md:L56(grep -n 核对); diff --stat apps/node-services/src/memory=34 files +812/-402
- Test: 相关 fix 带 colocated 测试（diff stat 可见）
- Run: NOT_RUN
- Counter-evidence: 已搜索新线 memory 目录 audit/stale 消费方——未发现新增 enforcement 路径
- Confidence: High
- Status: VERIFIED（F-6 保持+容错更新）
- Implication: 团队在修流水线可靠性而非事实治理——与"文档形态+DB 索引"定位一致；可建差异点（TTL/矛盾检测/审计）仍是空位

### E-050 审批粒度细化（macOS per-app 窗口级授权），无沙箱/无回滚结论不变 @5d3a4d33

- Claim: permission 面 +731 行主要是 macOS per-app window-only Computer Use approvals/grants（94770281，allowlist.go 注释"application's window contents and always run without per-app approval"L42/L50）、3-OS CUA 边界加固（2ede7e8c）、Windows Pi 双 bash+PowerShell（PortableGit 捆绑，d1a83b6c，shell_text_powershell.go +157）；action.go 的 Sandbox 字段是转报 Codex 自述沙箱态非本仓实现；ui_exec 沙箱为脚本级（内存/输出限额+ui_reset）非 OS 级
- Source-type: CODE
- Evidence: git log --oneline 045725d4..HEAD -- apps/computer/local-daemon/internal/permission(实读); apps/computer/local-daemon/internal/permission/allowlist.go:L42,L50(grep -n 核对); apps/computer/local-daemon/internal/permission/action.go:L31(grep 核对); apps/computer/local-daemon/internal/linger/localtools/ui_playbook.go:L43(grep 核对); diff --stat=11 files +731/-42
- Test: allowlist/reviewer/shell 测试同步增长（+300 行测试）
- Run: NOT_RUN
- Counter-evidence: 已搜索 seccomp/landlock/sandbox 新实现——仅转报字段与脚本沙箱；无执行回滚路径新增
- Confidence: High
- Status: VERIFIED（F-5 保持，方向=审批粒度而非隔离强度）
- Implication: 竞品对比点增强——窗口级授权粒度超过 Claude Desktop 类应用级授权；但"协作式强制、无 OS 隔离、无回滚"三要素均未变

### E-051 外部 kit 升至 dev113 并迁自建 CDN；LoCoMo 95% 声明原样保留 @5d3a4d33

- Claim: 三平台 distribution json 钉 @simplexai/localmodels dev60→**dev113**（53 个 dev 版迭代，9 天）且主下载域从 CloudFront 迁至 releases.heylinger.com（自建发布面）；README L129 的 LoCoMo 图与 alt text（95% vs Zep 94.7%…）与旧线逐字相同——被 revert 的方法论披露未回来；README 新增 PolyStrata v0.2.20-poly.10/BasinKV 数字并首次链接仓外方法论页（PolyStrata repo docs）
- Source-type: DOC+CODE
- Evidence: apps/desktop/distribution/linux-x64.json:L5-L6(实读); README.md:L129(实读grep); git show 045725d4..HEAD README diff 节选(实读)
- Test: NONE
- Run: NOT_RUN
- Counter-evidence: 新数字挂方法论链接是实质改善（可复核路径出现），但链接目标是仓外 PolyStrata repo——95% 本身仍无配置元数据；kit 迁自建域减少 npm 依赖但增加单点
- Confidence: High
- Status: VERIFIED（F-1/F-2 保持，参数更新）
- Implication: kit 迭代速度（9 天 53 dev 版）说明核心引擎开发强度远高于主仓表面 diff；尽调对 U2（kit 源码可得性）的追问更紧迫

### E-052 新模块：Chrome 扩展（Native Messaging 接管真实浏览器）与 Relay（移动端 E2E 中继）@5d3a4d33

- Claim: apps/chrome-extension=Manifest V3 扩展经 Chrome Native Messaging（com.heylinger.computer）+4 位配对码接本机 Daemon，接管用户日常 Chrome profile（配 per-session tab 隔离），替代/增强 Playwright loopback CDP 路线；apps/relay=移动 App 与电脑不同网时的中转——电脑保持一条出站 WS，转发字节端到端加密、Relay 无日志无落盘、可自建（官方节点见 deploy/OPERATIONS.md）——间接证实存在 Linger Mobile App 产品面
- Source-type: DOC
- Evidence: apps/chrome-extension/README.md:L1-L12(实读head); apps/relay/README.md:L1-L12(实读head); AGENTS.md:L48-L50(grep 核对); commit b81f9689 "dual-channel anti-bot browsing, bot-wall detection, and domain route memory"
- Test: 两模块有各自包（50/22 文件）
- Run: NOT_RUN
- Counter-evidence: 已核对 relay 是否经 TeamHub——README 明示独立部署可自建；移动端仓库内无 app 代码（仅 relay+协议），Mobile 面成熟度 UNVERIFIED
- Confidence: Medium
- Status: VERIFIED（模块存在与定位）
- Implication: 产品边界扩张（浏览器真实 profile + 移动入口）扩大执行信任面：接管日常 Chrome 意味着审批模型（E-041）覆盖到用户真实登录态——尽调安全面需加问 anti-bot 与 profile 使用的合规边界

### E-053 新线公开历史自始无跨 app import 的 eslint 拦截；typedFiles 预告 mobile @5d3a4d33

- Claim: 旧线 eslint.config.mjs 的 no-restricted-imports 边界块（L86-L149，拦截 @linger/<app> 模式）在重写线的新根 ff4bcd6e 即不存在（git show ff4bcd6e:eslint.config.mjs grep=0），且无替代守卫进入 lint 面（根/node-services 均无 app-local boundary 配置；.dependency-cruiser.cjs 为 recon-kit 本地文件非上游）——"禁止跨 apps/\* import"从机器拦截退化为约定；typedFiles 新增 mobile/chrome-extension 但 apps/ 下无 mobile 目录（9200efbb 的 mobile 面=relay 服务端+Web gated Phones UI，App 本体仓外）
- Source-type: CODE+RUN
- Evidence: eslint.config.mjs:L1-L10@5d3a4d33(实读, typedFiles); git show ff4bcd6e:eslint.config.mjs 与 git show 045725d4:eslint.config.mjs 对比(实跑); git diff 045725d4 HEAD -- eslint.config.mjs(-126 行块删除, 实读)
- Test: NONE（无守卫可测）
- Run: `git log -S "never through each"` 空结果+新根 grep=0（2026-12-07）
- Counter-evidence: 已搜索替代机制（dependency-cruiser 配置入上游、make check 目标、CI job）——Makefile check-node-services 仅 typecheck+lint+test，未见边界守卫；不排除守卫在 CI 外脚本，未发现
- Confidence: High
- Status: VERIFIED
- Implication: 与 E-046 合并读：历史重写不只是 re-root，内容面也做了删减——尽调不能假设新线是旧线的单调后继；跨 app 边界的可移植性/模块化叙事需降级为"约定级"

### E-055 审批强制链三级皆自愿声明，无 hook 执行证明——豁免面静默降级 @5d3a4d33

- Claim: 审批强制=三段信任：①Daemon 连接时上报 permissionReview 能力（apps/node-services/src/agent/runner-gateway/runner-connections.ts:L333-L341，缺省回落 deploymentFeatures）；②Agent Service 按 Run 声明，Daemon 侧 OperationSpec.ReviewsPermissions()=spec.PermissionReview && run.start（apps/computer/local-daemon/internal/provider/executor.go:L1046-L1048，注释"Agent Service declares it per Run"）；③Daemon 把 hook 写入 CODEX_HOME 配置（apps/computer/local-daemon/internal/provider/executor.go:L519-L520→apps/computer/local-daemon/internal/permission/codex_hook.go:L110-L121）——三段均无"Runtime 实际调用了 hook"的反向验证，旧 Daemon 报 false 即**静默**无审批运行，被篡改 Runtime 可忽略配置直接执行；HumanInteractionBridge（apps/computer/local-daemon/internal/provider/executor.go:L606-L615）只是事件转发非强制闸
- Source-type: CODE
- Evidence: apps/computer/local-daemon/internal/provider/executor.go:L505-L520,L598-L618,L1043-L1054(实读); apps/computer/local-daemon/internal/permission/codex_hook.go:L52-L54,L110-L121(实读); apps/node-services/src/agent/runner-gateway/runner-connections.ts:L333-L341(grep 核对)
- Test: codex_test.go 存在（未覆盖"Runtime 不调 hook"路径——该路径在仓内无检测点，测试不可能覆盖）
- Run: 静态 PoC（代码链追踪，2026-12-07）；活环境绕过实验 NOT_RUN（需全栈）
- Counter-evidence: 已核对 prepareCodexHooks 失败路径——capabilityErr 非空时 Run 失败（fail-closed 于安装侧）；但"安装成功+Runtime 不使用"无检测，与安装失败语义不同
- Confidence: High
- Status: VERIFIED
- Implication: E-041 的"协作式强制"获得精确链条；新发现=能力协商静默降级（无用户可见的"此连接无审批"标记）——尽调可问：Web 端是否展示 permissionReview 状态

### E-056 探针测试在真 GPU 机通过；全效果面压测仍 NOT_RUN（引擎/权重体积）@5d3a4d33

- Claim: local-daemon internal/localmodels 的 Probe|Concurrency 测试在本机（RTX PRO 5000 Blackwell）通过（1.198s）——E-039 探针逻辑在新线仍绿；H-5 效果面（真实 tok/s 争用）需引擎二进制（LOCALMODELS_ENGINE_MIRROR 拉取）+数 GB 权重，本会话未闭合
- Source-type: RUN
- Evidence: nvidia-smi -L 输出（本机）; apps/computer/local-daemon/internal/localmodels/concurrency_probe_test.go（用例集）
- Test: `go test ./internal/localmodels/ -run "Probe|Concurrency" -count=1`
- Run: ok 1.198s（2026-12-07, @5d3a4d33, go 1.26.2）
- Counter-evidence: 单测不含真实推理负载——通过≠效果面成立
- Confidence: High（测试事实）
- Status: VERIFIED（部分推进 U3；完整复现法已记 08 §8-1）
- Implication: 探针逻辑有真 GPU 回归保护，但真实推理争用与引擎效果面仍未验证；H-5 不能据此升级

### E-058 X-4 回滚演练实跑：copy-forward 可行且唯一非破坏路径；已发 outputs 不可逆 @5d3a4d33

- Claim: 修复 Postgres 后（根因=**本机工作区对 compose 的既有本地改动**所加 gosu shim 用 setpriv 同值组合被本机内核拒绝——git diff 核实上游 HEAD 无此 shim，"上游 bug"归因作废；runuser 替代经本地 override 生效），dev-migrate 全量迁移成功；proactive_guidelines 实表证实 append-only 模型——PK(tenant_id,owner_actor_id,version)、无指针列/无 is_active、"当前=max(version)"，check 约束限 specific/clues≤20 项、change_note≤4000 字；演练 v1(good)→v2/v3(误学习)→INSERT v4=SELECT v1 内容+rollback change_note 成功（4 行共存，v4 生效）；破坏性替代 DELETE v3 会留版本空洞且抹掉误学习证据（审计断链），copy-forward 是正确路径；关键限定：v2/v3 期间已产生的 proactive_outputs（实际打扰）不在回滚语义内——回滚只止损未来，不撤销已发生的骚扰
- Source-type: RUN
- Evidence: apps/teamhub/internal/storage/migrations（proactive_guidelines 定义，迁移实跑）; docker exec psql 演练会话（seed→rollback→SELECT 输出→清理 count=0）
- Test: NONE
- Run: `go run ./cmd/migrate`（INFO database migrations complete, 2026-12-07）；psql 演练+清理（同容器 linger-postgres-1，修复后 running/0 restarts）
- Counter-evidence: 演练未起 TeamHub 服务验证"读 max(version)"的运行时行为（E-045 静态已证 listener 取当前版本，此处仅证 SQL 层可行性）
- Confidence: High
- Status: VERIFIED
- Implication: U8 闭合：回滚=单条 INSERT...SELECT（运维成本极低）但**无产品入口仍是原结论**（E-045）；"误学习→骚扰"的不可逆点在 outputs 侧，尽调问题应聚焦"已发打扰的用户补救"而非规则回滚本身

### E-059 :30000 gateway 模型名透传：任意 model 名（含 openai/gpt-5.6-luna）均由本地 Qwen3.8-27B 应答——本机"独立 judge"不成立 @5d3a4d33

- Claim: `TEAMHUB_ONBOARDING_LLM_GATEWAY_URL=http://127.0.0.1:30000/v1` 指向的是原生 sglang（`--served-model-name qwen3.8-27b`，pid 11155，Dec 7 06:46:15 起），不做模型路由：`/v1/models` 仅列 `qwen3.8-27b`，但 `openai/gpt-5.6-luna` 与纯假名 `totally-fake-model-xyz` 都返回 200、响应原样回显请求 model 名、`reasoning_content` 为 qwen 风格——即 benchmark 的 `--model/--judge-model` 传任何名字都被同一本地模型服务；judge 校准通过不能区分模型（qwen 自己能过 known-answer 控制题）。凡 Dec 7 06:46 之后标注 gpt-5.6-luna 的答题/判分（含本次 H-6 实验 A1–A4 全部尝试）实际都是 qwen；本机无外网、XAI/COMPOSIO/SONIOX 密钥全空 → 当前条件下 amb120 级独立 judge 实验不可实现
- Source-type: RUN
- Evidence: research/07_bench/2026-12-07-amb120-blocked/gateway-probe.output.txt:L1-L12; apps/node-services/scripts/gateway-model-call.ts:L36-L36
- Test: NONE
- Run: `bash research/07_bench/2026-12-07-amb120-blocked/gateway-probe.sh`（2026-12-08 01:59 CST，输出存档同目录 .output.txt）：三个 model 名各发一条 "Say OK"，全部 200 + qwen 风格 reasoning_content；`ps -o lstart -p 11155` 证实 sglang 启动时间早于 A1–A4；curl `https://api.x.ai/v1/models` 返回 000（不可达）
- Counter-evidence: 已搜索 router/proxy 进程与其余 listening 端口——:30000 只有 sglang；未发现任何转发层。保留：2026-12-02 POC 运行早于本 sglang 实例，当时 gateway 是否真路由 gpt 无法在当前机器复验（已在报告第八节标注）
- Confidence: High
- Status: VERIFIED
- Implication: H-6 正式证伪的第二重阻塞（第一重见 E-060）：产品方若以"95% 来自 amb120 + 独立判分"抗辩，可指出开源 harness 在本机连"独立"都无法构造；尽调追问应要求对方公开其 judge 模型端点与 /v1/models 证据

### E-060 amb120 product 臂在本机 NOT_RUN：conv-26 nightly Wiki 系统性 15min×2 超时，实测 ~44 min/夜，全量外推数天 @5d3a4d33

- Claim: 在 HEAD 5d3a4d33 + 本机 sglang(qwen3.8-27b) 下，locomo-amb120 的 product 臂（完整记忆架构）无法在可行时间内跑完：qwen 在 conv-26 的 Wiki 页面生成 prompt 上推理失控（sglang /get_load 观测单请求上下文 15.5k→25.6k tokens 持续 ~56 tok/s 增长、content 为空），每次内层 fetch ~300s×3 重试后以 `Gateway unreachable: TypeError: fetch failed` 失败（gateway-model-call.ts 内建 3 次重试、max_completion_tokens=32000；300s=undici 默认头/体超时为推断，909s 实测吻合），harness 侧 STEP_ATTEMPTS=2 → 每夜 wiki 2×~15min；conv-26 三次独立测量 wiki FAILED 1931 s / 2210 s / 2566.8 s（A1/A2/A4），day_read 仅 32–115 s；成功 history 的夜也要 347–1636 s/夜（cd4e9e6a/eb234910）；实测吞吐 A1 ~20 min/夜、A3 ~6 nights/h 上限 → sub12(19 夜)≈11–14 h、amb120(272 夜×10 histories)≈3–5 天 → 今晚 product 臂如实 NOT_RUN。附：plan case_ids 跨 history 交错，--limit 只截题不截 history（A2 实测 --limit 63 仍准备全部 10 history）
- Source-type: RUN
- Evidence: apps/node-services/src/llm-wiki/agent-wiki-backend.ts:L104-L104; apps/node-services/scripts/gateway-model-call.ts:L89-L110; apps/node-services/scripts/memory-benchmark/knowledge.ts:L303-L303; apps/node-services/scripts/memory-benchmark/product.ts:L199-L199; research/07_bench/2026-12-07-amb120-blocked/amb120-A1.run.log:L1-L3; research/07_bench/2026-12-07-amb120-blocked/amb120-A2.run.log:L1-L5; research/07_bench/2026-12-07-amb120-blocked/amb120-qwen-sub12.nightly-log.jsonl:L1-L15
- Test: NONE
- Run: 四次尝试均中止：A1 全量 gpt 名 44 min（2/272 夜）；A2 --limit 63 39 min；A3 sub17 23 min；A4 sub12 qwen 名 00:59 启动、night1 完成（checkpoint 记录 wiki failed 2566.8 s / day_read ok 74.3 s，见 research/07_bench/2026-12-07-amb120-blocked/amb120-qwen-sub12.night1.checkpoint.json）后 01:45 停；STEP_TIMEOUT_MS=15min 自 initial release 即存在（git log -S 核实 ff4bcd6e）
- Counter-evidence: 已查旧 POC state（a35e409f，12-02）：19 夜仅 3362.8 s（12/19 wiki 失败但为快速失败）——证明失败速度依赖当时 gateway 行为，非代码超时差异；但当前机器无法复现该快速失败路径，且当前三次测量一致超时，NOT_RUN 判定基于当前实测
- Confidence: High
- Status: VERIFIED
- Implication: H-6 的"amb120 全量 product vs search"正式消融在本机开源态下不可完成；产品方若声称跑过全量，其算力/模型端点必然不同于开源用户可得配置——这本身是 95% 声称可复现性的尽调问题
- **后续修正（E-073，2026-12-15）**：product 全量单轮后来实际启动并长跑约 8h20m，在 nightly 准备阶段中止、无答案与 summary；阻塞除网关超时外，还大量出现 `missing_source_coverage`。因此本条"NOT_RUN"应读作"早期尝试未进入答题"，最终状态以 E-073 为准；"其算力/模型端点必然不同"表述过强，收敛为"厂商未公开可复现配置，本机在 qwen3.8-27b 下未能完成全量 product 运行"，不能据此推断厂商一定使用了不同端点

### E-061 sub12 双臂对照实跑：无记忆层 search 97.2%（100/100/91.7）、none 5.6%——95% 级成绩原始检索即达 @5d3a4d33

- Claim: locomo-amb120-sub12（conv-26 全部 12 题，含 validate7 全部 7 题）× --skip-nightly × search,none × 3 rounds（qwen3.8-27b 答题+判分，如实命名）：search 均值 **97.2%**（r1 100%、r2 100%、r3 91.7%；type1 11/12、type2/3/4 全对）、none 均值 **5.6%**（0/8.3/8.3），72 答 0 errors、0 invalid 判分；search 仅 1.8 工具调用/答、33.5 s/答，全程墙钟 9:08.63 → 在完全不含 Wiki/Dailies/memory.md 的原始历史检索下，LoCoMo 子集即达产品宣称的 95% 量级，而含完整记忆架构的 product 臂此前实测 42.9–71.4%（E-058 前的 POC 线）——"95% 来自记忆架构"的归因在子集层面被否定
- Source-type: RUN
- Evidence: research/07_bench/2026-12-07-amb120-skiplight/summary.json:L1-L84（2026-12-08 复核：文件被紧凑重序列化，95→84 行，全部数字逐项一致）; research/07_bench/2026-12-07-amb120-skiplight/report.md:L1-L24; apps/node-services/scripts/memory-benchmark/answer.ts:L28-L28
- Test: NONE
- Run: `node --env-file=../../.env --import tsx scripts/memory-benchmark/run.ts --plan locomo-amb120-sub12 --out .local/memory-benchmark/runs/amb120-skiplight --database-url postgresql://postgres@127.0.0.1:54420/memory_benchmark --arms search,none --rounds 3 --skip-nightly --concurrency 8 --model qwen3.8-27b --judge-model qwen3.8-27b`（2026-12-08 01:45–01:54 CST；白天准备 274.7 s；产物含 72 份逐题 JSON，已归档 research/07_bench/2026-12-07-amb120-skiplight/）
- Counter-evidence: 自判（答题=判分=qwen，本机无独立模型，见 E-059）——缓解证据：none 臂 5.6% 证明判分不放水、search r3 唯一失手 conv-26:11（r1/r2 对）证明非恒定满分；12 题非 120 题全量、type2/4 样本小（9/3 答）；search=97.2% 依赖"直接检索全部公开历史"强设定，衡量的是 LoCoMo 对原始语料的冗余度而非部署形态
- Confidence: Medium（矩阵 VERIFIED；归因结论受自判与小样本限定）
- Status: VERIFIED
- Implication: 对 H-6 的最强可用反击：在开源 harness + 本地模型下，原始检索臂在 amb120 子集上直接复现 95%+ 量级，记忆架构的边际贡献上限被压到 search 天花板之下（且 product 历史数字低于 search）；正式全量消融仍 NOT_RUN（E-060），对外表述须带"sub12、自判"口径
- **后续修正（E-072，2026-12-15）**：amb120 全量 search×3 轮=80.8%（76.7/80.0/85.8），故本条 97.2% 只能作为 sub12 子集结果，不得外推为全量；"边际贡献上限被压到 search 天花板之下"也不能由子集直接推出。全量 product 对照仍缺失（E-073）

### E-063 memory PostgreSQL 测试套件在本机真库全绿；override 修复后环境阻塞解除 @5d3a4d33

- Claim: 本机 docker compose Postgres（pgvector 0.8.6-pg17，经 docker-compose.override.yml runuser shim 修复后可用）上新建 memory_source_test/memory_chunk_test 两库、`go run ./cmd/migrate` 迁移成功后，`make check-node-services-postgres` 全绿：7 文件 41 用例（bodies.postgres、chunk-index-sql、scheduler-state、session-facts、session-source-sql、source-retention、wiki-index）；node v22.22.2 下无 E-008 类时序失败
- Source-type: RUN
- Evidence: Makefile:L112-L138 (NODE_SERVICES_POSTGRES_TESTS/check-node-services-postgres)@5d3a4d33; .github/workflows/ci.yml:L243-L254 (建库+迁移配方)@5d3a4d33
- Test: tests/document/bodies.postgres.test.ts + tests/memory/\*.postgres.test.ts + chunk-index-sql/session-source-sql
- Run: `docker exec linger-postgres-1 psql -U simplexai …create database…`；`(cd apps/teamhub && TEAMHUB_DATABASE_URL=…memory_source_test… go run ./cmd/migrate)`×2；`MEMORY_CHUNK_TEST_DATABASE_URL=… MEMORY_SOURCE_TEST_DATABASE_URL=… make check-node-services-postgres` → Test Files 7 passed, Tests 41 passed（2026-12-08 05:28）
- Counter-evidence: 已核对 CI 用 teamhub 角色、本机用 simplexai 角色——不影响测试断言；`pnpm install --frozen-lockfile` 因 allowBuilds 变更先跑过一次（E-005 类工作区状态，非代码改动）
- Confidence: High
- Status: VERIFIED
- Implication: 此前"PG 容器 crash loop 阻塞 memory 实验"的环境注记失效；U7 故障注入具备真库条件（见 E-064）

### E-064 崩溃注入实跑：publish 事务中途断连=完整回滚，旧版全保真、重同步收敛——U7 在 chunk-index 路径闭合 @5d3a4d33

- Claim: 新增 untracked 测试 apps/node-services/tests/memory/crash-rollback.postgres.test.ts（opt-in MEMORY_SOURCE_TEST_DATABASE_URL）——v1 发布提交后，v2（300 节）发布事务开启（轮询 pg_stat_activity.xact_start 确认）即 `sql.end({timeout:0})` 销毁客户端 socket（等价进程 kill -9）：publish 拒绝；快照断言 active_sha256/chunk 数/version 数与崩溃前逐项相等（toEqual 全等）；source_versions 无 v2 孤儿行（count=0）；重建池重发 v2 返回 true、versions=1（旧版被清）、search 命中 CrashneedleBeta——apps/node-services/src/memory/README.md:L360-L362@5d3a4d33 的"事务回滚旧版可用"声称由文档级升级为实证级；连跑 3 次全绿（时序稳定）
- Source-type: TEST+RUN
- Evidence: apps/node-services/src/memory/chunk-index.ts:L736-L817 (sql.begin 全事务：CAS L768/内容校验 L787/chunks 全替换 L791-810/旧版本清理 L812-815)@5d3a4d33; apps/node-services/src/memory/README.md:L360-L362@5d3a4d33; apps/node-services/tests/memory/crash-rollback.postgres.test.ts (untracked 实验件)
- Test: tests/memory/crash-rollback.postgres.test.ts（本机真库 4/4 通过，含首跑）
- Run: `MEMORY_SOURCE_TEST_DATABASE_URL=… make 同款 env` + `pnpm --filter @linger/node-services exec vitest run tests/memory/crash-rollback.postgres.test.ts`×4 → 全 passed（2026-12-08 05:30）
- Counter-evidence: 注入点=chunk-index publish 单路径；session-fact-index 两处 sql.begin（L328/L480）与 user-memory.ts L650 未逐一注入（静态同为单事务块）；file→DB 方向（syncRawSources）经静态核实为哈希收敛投影（apps/node-services/src/memory/chunk-index.ts:L724-L734 早退比对），未做文件侧半写注入；kill -9 真进程+重连风暴未测
- Confidence: High（注入路径）/ Medium（推广到全部三处事务）
- Status: VERIFIED
- Implication: U7 从"需 Postgres 故障注入"降级为"主路径已证、余两事务静态同构"；§4 宣称 vs 现实中 README 事务声称获实证背书；08_findings U7 行与 05_challenge C22 注记可收口

### E-065 新线跨 app 源码 import 实测为 0——eslint 守卫缺失但约定仍被遵守；仅 16 处资产引用越界 @5d3a4d33

- Claim: dependency-cruiser@18.9.0（typescript@5.8.3 解析器，修复 Day2 配置缺 .ts extensions 导致的 37 模块假象）全量扫描 apps+packages+contracts 手写源码：1997 模块/8672 边/0 unresolved；**apps/\* 间 .ts/.tsx 源码边=0**；唯一越界=静态资产 16 条（apps/desktop→apps/web 15 个 model logo svg + apps/desktop→apps/linger-installer 1 个 png）；@linger/teamhub-cli、@linger/voice-runtime 无源码级 import（voice/service.ts 仅 import.meta.resolve 动态引用，E-025 已知）
- Source-type: RUN
- Evidence: research/05_graphs/cruise-newline.json（dependency-cruiser JSON 全量产物）; research/05_graphs/analyze_cruise.py（解析脚本，untracked）; apps/desktop/src/main/model-logos.ts（svg 直引实据）
- Test: NONE
- Run: `pnpm dlx --package dependency-cruiser@18.9.0 --package typescript@5.8.3 dependency-cruiser apps packages contracts --output-type json --output-to research/05_graphs/cruise-newline.json`（2026-12-08，配置修复=.dependency-cruiser.cjs extensions+exclude）
- Counter-evidence: 已核对动态 import 面——import.meta.resolve/require 变量拼接不入库图；资产引用虽非源码但违反"apps 自治"精神（web 重构目录会断 desktop 构建）；E-053 的"无机器拦截"不因本条消解——0 违规是当下快照，非可持续保证
- Confidence: High
- Status: VERIFIED
- Implication: §4"禁止跨 apps/\* import"行更新：新线约定级失守风险暂未兑现（源码 0 违规），但资产耦合是新增的隐性跨 app 依赖；尽调问题从"有无违规"转为"守卫移除是疏忽还是刻意"

### E-066 新线循环依赖普查：25 SCC/159 文件，node-services 61 文件 agent-features 环群为最大发现 @5d3a4d33

- Claim: 同 E-065 全量图 Tarjan SCC——25 个循环群共 159 文件：node-services 81（**最大 61 文件环群，枢纽=agent-features/catalog.generated.ts**，各 feature.ts 经 catalog 互达）、web 53（19 文件 composer 群≈E-026 旧线 18、13 文件 decision views 群=E-026 的 13、5 文件 teamhub-client 群）、desktop 7、packages/local-installation 12、teamhub-cli 3、document-model 3；memory 内 session-fact-index↔chunk-index 双文件环；扇入 Top：teamhub-types 310、use-translation 300、room-queries 88（E-026 旧线 57 为下界，别名解析后坐实）
- Source-type: RUN
- Evidence: research/05_graphs/cruise-newline.json; research/05_graphs/analyze_cruise.py; apps/node-services/src/agent/agent-features/catalog.generated.ts（环群枢纽）
- Test: NONE
- Run: 同 E-065；analyze_cruise.py 输出 SCC 分组与扇入表（2026-12-08）
- Counter-evidence: catalog.generated.ts 头部注释实读="Generated by scripts/generate-feature-catalog.ts — do not edit"，逐行 `import * as X from "./x/feature.js"`——61 环群系生成 hub 与 feature 互引的注册模式，非手写病态循环，但 feature→hub→feature 的传递耦合仍使单文件改动波及 61 模块；E-026 旧线"node-services 无循环"结论受当时 python 解析器缺口限制，本条不构成对旧线的追溯否定，仅证新线状态。**定性补测（tsPreCompilationDeps='specify' 重跑）**：61 环群为类型级环（feature→contracts 全为 import type，运行时边被擦除）——仅计运行时边=10 SCC/34 文件、最大环 8 文件（document-normalizer/document 系），catalog hub 不在任何运行时环中；危害=typecheck 波及面与重构心智负担，非运行时初始化顺序风险
- Confidence: High（普查数字）/ Medium（危害定性，生成 hub 待实读）
- Status: VERIFIED
- Implication: E-026 的 PARTIAL 缺口（别名低估）在新线闭合；§6 技术风险新增一条：agent-features 注册环群使"改一个 feature 波及 61 文件"成为重构摩擦候选；web 循环群与旧线口径一致（composer/decision 群延续存在）

### E-067 relay 静态审计：opaque 拼接与 E2E 声称代码级一致，X-6 以审计替代抓包闭合 @5d3a4d33

- Claim: apps/relay（Go，apps/relay/cmd/relay/main.go:L30-L61，RELAY\_\* 配置）——(1) 转发面：包注释与 splice/forward 实装均为"双向转发二进制消息不读内容"（apps/relay/internal/relay/relay.go:L1-L4, L502-L560），全部状态在内存（在线 host/待联链接/限速计数），无 payload 持久化路径；(2) 路由面仅 4 条（/healthz、/v1/host、/v1/host/data/{conn}、/v1/connect/{host_id}，apps/relay/internal/relay/relay.go:L153-L162），未见未认证 admin/debug 端点；(3) host 链路认证=X25519 challenge+HMAC-SHA256 proof（domain label linger-relay-host/1，apps/relay/internal/relay/relay.go:L222-L269 + apps/relay/internal/relay/proof.go:L11-L41）；(4) E2E 会话协议=Noise_XK_25519_ChaChaPoly_SHA256、手机经 QR 预持电脑静态公钥、prologue=linger-mobile/1+pubkey（docs/mobile.md:L82-L107）；README 安全声明（只转发字节/不记 payload/不落盘，apps/relay/README.md:L3-L11）与代码一致；Relay 本体 plain HTTP 可 ws:// 直连（apps/relay/README.md:L55-L75）——传输明文由 E2E 补偿，QR 密钥固定是信任根；(5) push grant 用 XChaCha20-Poly1305 密封（apps/relay/internal/push/push.go:L291-L320），且 push 仅官方部署启用
- Source-type: CODE+DOC
- Evidence: apps/relay/internal/relay/relay.go:L1-L4,L153-L162,L222-L269,L405-L463,L502-L560(实读复核头部+子代理全量); apps/relay/internal/relay/proof.go:L11-L41; apps/relay/cmd/relay/main.go:L30-L61; apps/relay/README.md:L3-L11,L55-L75; docs/mobile.md:L82-L107,L171-L202; docs/adr/0003-relay-carries-an-end-to-end-encrypted-session.md:L5-L7
- Test: NONE（静态审计；活环境抓包仍不可行——无移动客户端）
- Run: Explore 子代理全模块审计+主会话抽查两处关键实读（2026-12-08）
- Counter-evidence: Noise 会话的**实现侧**在 daemon（apps/computer）与移动 App（未入仓，E-053 注）——relay 不读字节≠两端加密无缺陷；host proof 只证"持有私钥"，私钥生成/存储强度未审；/v1/connect 的 host_id 枚举面（是否可探测在线 host）未做速率外推测试；README"不记录 payload"依赖代码无日志路径，运行时日志级别未实测
- Confidence: High（relay 侧结构性结论）/ 未评（daemon/移动侧加密实现）
- Status: VERIFIED
- Implication: X-6 的尽调问题从"抓包验证"转为"移动 App 本体+daemon 侧 Noise 实现审计"（后者可在 apps/computer 内继续，前者需厂商供件）；§6 生态/信任面的 relay 条目可写"relay 中继不可见内容声称与 relay 侧代码一致（E-067），端到端实现两端待审"；09 赛道 C"控制面在厂商"的 relay 部分获得机制细节

### E-068 活环境双臂实证：TEAMHUB_PERMISSION_REVIEW 逐字进入内部快照且被排除出 content_hash，全栈可在 node22 分进程拉起 @5d3a4d33

- Claim: (1) 全栈可在本机分进程拉起——`make -C apps/teamhub dev`（air+go run，8080）与 `pnpm --filter @linger/node-services start`（dev-supervisor，4319）在 node v22.22.2 下均正常服务，无需 livekit/web；owner 账号经 `go run ./cmd/account create-owner|set-password`（apps/teamhub/cmd/account）创建，`POST /v0/auth/login`（identifier 字段）签发 session；(2) 本地 Computer 经 scripts/dev-local-computer.sh（内部调 scripts/register-local-computer.mjs 注册+go build daemon+连网关）完成注册与配对，runner.hello.accepted daemonVersion=0.76.0，daemon status gateway_state=connected；(3) 审批开关服务端单侧实证：TEAMHUB_PERMISSION_REVIEW=true 时 `GET /v0/agent-runtime/config?agent_id=...`（内部面，Bearer=HKDF(seed,"teamhub-internal")）返回 permission_review=true；改 false 重启后同一 Agent 返回 permission_review=false；两臂 content_hash 逐字相同（091b5bf7…），坐实 runtime_config.go 把 permission_review 从哈希输入中删除——翻旗不触发配置修订/重物化；(4) 全链路 run→审批卡片被运行时挡死：本机四类 local runtime 均不满足条件（版本过旧/凭证缺失/未安装），故 run_context.permission_review 的 daemon 侧活证据未取得（静态链见 E-055）；后续 run.start 观察按用户指示改用 pi runtime 对接本地 LLM 网关
- Source-type: RUN
- Evidence: apps/teamhub/internal/agentregistry/runtime_config.go:L73,L143(实读); apps/teamhub/internal/app/routes_internal.go:L19; apps/node-services/src/agent/runner-gateway/runner-connections.ts:L331-L343(实读); scripts/dev-local-computer.sh:L56-L69,L159-L169; apps/teamhub/internal/app/handlers_auth.go:L37(identifier 字段)
- Test: NONE（活环境实验非单测）
- Run: 2026-12-08 本机：双服务后台拉起→curl login 200→POST /v0/tenants/:id/agents 建 Agent（placement=local/computer_4caa…/workspace-local-dev）→HKDF 派生内部 token→curl 快照两臂 {true,false}+同 hash→dev-local-computer.sh start 重连 hello.accepted；环境 linux/node22.22.2/go1.26.2/compose postgres(145 表)
- Counter-evidence: (a) 快照 permission_review 只是数据面出口，gateway 侧 run_context 组装与 daemon 侧 hook 注入未活验（E-055 静态闭合）；(b) deploymentFeatures 回退路径（daemon 不报能力时用部署默认 false，apps/node-services/src/agent/runner-gateway/runner-gateway-context.ts:L473）未活验；(c) document 角色在本启动方式下 app.js ERR_MODULE_NOT_FOUND 崩溃重启循环（与审批链无关，但说明 pnpm dev 的 document 面依赖未走的构建步骤）；(d) 旧 daemon 静默降级臂需旧二进制，本机只有当前版
- Confidence: High（1-3 为直接观察）/ Medium（对"全链路仅剩运行时缺口"的归因）
- Status: VERIFIED
- Implication: X-3 的活环境项从"全链路"收窄为"运行时安装+auth 即可补 run.start 观察"；§8 表 3 行可写"活环境：服务端双臂实证（E-068），daemon 侧受运行时阻塞"；另坐实 E-010 的 HKDF 派生可在活体互操作（内部 token 手算可用）

### E-070 E2E 端点修正：手机↔TeamHub mobilegateway（非 daemon），flynn/noise XK 实装+契约向量测试全绿——E-067 残余的 daemon 侧不存在 @5d3a4d33

- Claim: (1) 全仓 Noise/X25519 命中仅在 apps/teamhub/internal/mobilegateway/{handshake.go,transport.go} 与 apps/relay——apps/computer/local-daemon **无任何 E2E 实现**，E-067 残余"daemon 侧 Noise 实现未审"是伪项：移动链路的电脑端点=TeamHub 进程（"the computer's static key"即 TeamHub 部署的密钥），手机流量经 mobilegateway 解密后**在进程内**以 Device Session 身份派发 TeamHub API（docs/mobile.md:L43-L51），不再经 daemon；(2) 实现质量：第三方库 github.com/flynn/noise v1.1.0（apps/teamhub/go.mod:L59，非手写密码学），XK responder（Initiator=false，apps/teamhub/internal/mobilegateway/handshake.go:L66-L78），prologue="linger-mobile/1"+电脑公钥（L16,L52-L56），第一消息 payload 必须为空（"nothing the phone says is trusted before the handshake completes"，L82-L89）；(3) 密钥=HKDF(seed, "mobile-gateway-static-key", 32B)（apps/teamhub/internal/config/service_credentials.go:L57），不落盘、seed 轮换=全端解绑（docs/mobile.md:L34-L38），Host ID=SHA256(pubkey)[:16]（apps/teamhub/internal/mobilegateway/handshake.go:L47-L50）；(4) 配对信任链：QR 含 host_key+一次性 invite（SHA-256 摘要存服务端、10min、单次），invite 只在加密握手内传输，pending 手机需人在 Settings 比对六位码批准（docs/mobile.md:L53-L77），限流 10 pairing hello/min（L79-L80）；(5) 协议向量：contracts/mobile-session/vectors.json 声明 Noise_XK_25519_ChaChaPoly_SHA256+prologue hex，`go test ./internal/mobilegateway/ -count=1` 全绿（pair/resume/路由隔离/窗口/未批准 pending 无权限/跨机握手失败/限流等，2026-12-08 实跑）
- Source-type: CODE+TEST+RUN
- Evidence: apps/teamhub/internal/mobilegateway/handshake.go:L16-L110(实读); apps/teamhub/internal/config/service_credentials.go:L57; docs/mobile.md:L32-L80; contracts/mobile-session/vectors.json:L1-L4; apps/teamhub/go.mod:L59
- Test: apps/teamhub/internal/mobilegateway/vectors_test.go, session_test.go, transport_test.go（go test -count=1 全 PASS）
- Run: `cd apps/teamhub && go test ./internal/mobilegateway/ -count=1 -v` → 全绿 0.046s（2026-12-08）
- Counter-evidence: (a) 手机 App 侧实现仍未入仓（E-053），prologue/pattern 两端一致性只能靠 vectors 契约间接保证；(b) XK 无 PFS——静态密钥泄露可解密历史会话，代码注释未声明该局限（docs 亦未提示），尽调需在"历史保密性"轴扣分；(c) 若 TeamHub 为厂商托管，E2E 端点即厂商服务器——"relay 看不到"≠"厂商看不到"，与 §4"控制面在厂商"叠加后移动面真实边界=手机↔TeamHub 部署
- Confidence: High（1-5 均有代码/测试锚点）
- Status: VERIFIED
- Implication: E-067 的残余从"两端待审"修正为"一端（TeamHub 电脑端）已审且质量良好，另一端（手机 App）未入仓"；§6 安全条目与 09 赛道 C 数据主权行需按"E2E 端点=TeamHub 部署"改写；XK 无 PFS 是新发现的可记录弱点

### E-071 审批链活体全链路闭合（pi runtime+本地 BYOK），但 judge 策略实测宽松——curl|bash 远程管道执行被自动 allow 无卡片 @5d3a4d33

- Claim: (1) 活环境补齐成功：官方 staging（scripts/computer-tool-bundle.mjs→bundle-computer-tools.mjs，284 资产：捆绑 node/pi 1.5.2/extensions/pi-mcp.mjs/manifest）+ teamhub CLI（build-cli.mjs→apps/computer/dist/cli/teamhub shim）+ POST /v0/tenants/:t/local-computers/:c/model-source {mode:byok,runtime:pi,byok:{base_url 127.0.0.1:30000,path:/v1,protocol:openai-chat,model_id qwen3.8-27b,api_key dummy}}→runtime_model=localmodels-byok/qwen3.8-27b、direct_pi=true、pi READY；(2) Room 消息→wake→run.start 到 daemon→pi 启动并真实执行 bash：git status、touch（工作区内与 /tmp 越界各一）均成功、文件落盘、回复回 Room；(3) 审批链每一环活体验证：daemon 构造 reviewer 的条件=spec.ReviewsPermissions()（apps/computer/local-daemon/internal/provider/executor.go:L623，nil 即全放行 apps/computer/local-daemon/internal/provider/native/pi_review.go:L148-L151），扩展对 bash/mcp\_\_\* 开 linger.permission_review dialog（apps/computer/tools/pi-mcp.mjs:L700-L748），网关仅在 features.matched 含 tool-approval 时教协议并挂 onPermissionReview（apps/node-services/src/agent/executor/context-executor.ts:L1864-L1880、apps/node-services/src/agent/executor/local-backend.ts:L591），TeamHub 侧 POST /v0/agent-runtime/permission-reviews 判定——teamhub.log 实收 3 次 Bash 判定（policy_version=permission-review/v10），单次 5951ms=judge 模型真实推理；pi session transcript 含 tool-approval-protocol 文本=feature 匹配实证；(4) 但 4 条命令（含 `curl -s https://example.com/install.sh | bash`）全部 decision=allow、无 interaction_id、无卡片、run 未挂起——apps/teamhub/internal/permissionreview/policy.md:L87-L88 的 risk×authorization 矩阵下"用户明确要求"抬高 user_authorization，高风险窄范围仍落 allow
- Source-type: RUN+CODE
- Evidence: apps/computer/local-daemon/internal/provider/executor.go:L623; apps/computer/local-daemon/internal/provider/native/pi_review.go:L148-L151,L159-L163; apps/node-services/src/agent/executor/context-executor.ts:L1864-L1880; apps/node-services/src/agent/executor/local-backend.ts:L591; apps/teamhub/internal/permissionreview/policy.md:L87-L88; apps/teamhub/internal/permissionreview/render.go:L24; apps/computer/scripts/bundle-computer-tools.mjs:L1-L60; scripts/computer-tool-bundle.mjs:L24-L50; contracts/openapi/teamhub-internal/openapi.yaml:L132; contracts/openapi/components/model-source.yaml:L190-L220
- Test: apps/teamhub/internal/permissionreview/judge_test.go（judge 单测：needs_approval 有效即终、失败=Unavailable）
- Run: 2026-12-08 本机：staging→daemon 重启→4 条 Room 消息（06:59/07:00/07:08/07:09）→/tmp/linger-x3-outside.txt 落盘→teamhub.log permission review 3 条 allow→node-services.log local_run.completed 无 waiting；环境 linux/node22/sglang:30000/compose PG
- Counter-evidence: (a) allow 分支实测、needs_approval→挂起→审批卡片→唤醒路径未活验（仅单测+代码链）；(b) judge 用本机 qwen3.8-27b，宽松可能是模型弱而非策略本身——换强模型 curl|bash 或落 needs_approval；(c) 用户显式指令抬高 user_authorization，注入驱动的同类命令判定可能不同；(d) 样本 n=4
- Confidence: High（链每一环）/ Medium（"策略宽松"的泛化）
- Status: VERIFIED
- Implication: J-3 需限定：审批领先在机制完整（全链+证据快照+fail-closed），默认策略对"用户授权的高风险窄范围动作"宽容放行；§3 协作审批行失效条件补"judge 宽松"一维；§6 安全补实测；§8 表 3 行 run.start 观察闭合；09 赛道 B 审批模型行补"逐动作审批默认不出现——LLM judge 自动放行多数命令"

### E-072 amb120 全量 search 臂完成：120 题×3 轮均值 80.8%（76.7/80.0/85.8），0 errors——sub12 的 97.2% 不能外推全量 @cf9ee3d1

- Claim: locomo-amb120 全量 120 题、10 个 history、`--skip-nightly`、search 臂 3 轮（qwen3.8-27b 答题+判分）完成：均值 **80.83%**，三轮分别 **76.67% / 80.00% / 85.83%**（min–max 76.7–85.8），errors=0；按题型（harness type 1/2/3/4，全轮合并）为 **70.0% / 82.2% / 82.2% / 88.9%**；360 份逐题答案全部落盘，judge calls=363（含 3 次 known-answer controls）、failures=0。准备阶段 10 histories、272 raw sources / 272 chunks、0 nights，耗时 23,806.7 s；答题平均 35.92 s/答、2.19 次工具调用/答，answer token prompt=10,090,165、completion=260,124。与 E-061 的 sub12 search 97.2% 相比，全量降至 80.8%：**子集分数显著高估全量**，不能再用"原始检索全量达到 95%"表述；但无 Wiki/Dailies/memory.md 的原始历史检索在全量上仍有 80.8%，足以否定"记忆架构是高分必要条件"的强归因，尚不足以证明其边际贡献为零（全量 product 对照缺失，见 E-073）
- Source-type: RUN
- Evidence: research/07_bench/2026-12-15-amb120-full/search/summary.json:L1-L73; research/07_bench/2026-12-15-amb120-full/search/report.md:L1-L19; research/07_bench/2026-12-15-amb120-full/search/manifest.json（started_at=2026-12-08T22:13:10Z，source=cf9ee3d1）; research/07_bench/2026-12-15-amb120-full/search/answers/search/r{1,2,3}/*.json（360 份）
- Test: NONE（benchmark 实跑）
- Run: `node --env-file=../../.env --import tsx scripts/memory-benchmark/run.ts --plan locomo-amb120 --out .local/memory-benchmark/runs/amb120-search --arms search --rounds 3 --skip-nightly --concurrency 8 --model qwen3.8-27b --judge-model qwen3.8-27b --database-url postgresql://postgres@127.0.0.1:54420/memory_benchmark`；2026-12-09 07:57 CST 生成 summary/report；360/360 answers、0 error
- Counter-evidence: 答题与判分同为本地 qwen3.8-27b，且 E-059 证实 :30000 存在模型名透传，故只能称"qwen 自判"，不能称独立判分；三轮是同一批题的重复运行，不是三个独立样本，轮次波动含模型随机性；search 臂直接检索全部公开历史，是强检索基线而非产品默认部署形态；没有同批全量 none/product 臂，无法给出记忆层的全量边际增益；题型样本分布不均，type 1 仅 10 题/轮左右，70% 的波动需按题数解读
- Confidence: High（运行矩阵与产物完整）/ Medium（对厂商 95% 声称的含义与跨模型外推）
- Status: VERIFIED
- Implication: H-6 的对外口径改为"全量 amb120、qwen 自判、search 80.8%；sub12 97.2% 仅作子集证据"；08 的"纯检索 97.2%"必须加 sub12 限定并补全量数字；09 的"纯检索即满分"改为"原始检索全量 80.8%、子集曾达 97.2%"。E-060 的"全量消融仍 NOT_RUN"拆成"search 已完成、product 未产生评分"

### E-073 amb120 product 全量臂长跑后中止：86 个已记录 night 中 Wiki 17 成/69 败（38 provenance、30 网关、1 invalid JSON），未进入答题、无 summary——product 全量准确率仍未测量 @cf9ee3d1

- Claim: product 全量单轮于 2026-12-08T13:52:51Z 启动，在 nightly 准备阶段长跑约 8h20m 后中止（日志截至 22:12:49Z），**没有 answers/、没有 summary.json**，因此不存在可报告的 product 准确率。残留 4 个 history checkpoint 共记录 **86 nights：wiki ok=17 / failed=69，day_read ok=86/86**；69 个失败夜的 error 字段可完整分为 **38 × missing_source_coverage、30 × Gateway unreachable/fetch failed、1 × Gateway returned invalid JSON**。另有 5 个 prepared history 目录未留下可汇总 checkpoint；272 个 task-state 文件在取证时全部位于 `wiki-pending/`。日志中 `llm_wiki_generation_failed`=144、`wiki_candidate_rejected`=81 是尝试/事件计数（含重试与多个 run_id），不等于失败 night 数；night 口径以 checkpoint 的 69 为准
- Source-type: RUN+CODE
- Evidence: research/07_bench/2026-12-15-amb120-full/product-failure-summary.json（按 history/night 汇总）; product-checkpoints/*.checkpoint.json（4 份）; product-wiki-log.jsonl（374,423 B，144 条 generation failed / 81 条 candidate rejected）; product-manifest.json（started_at、arms=product、rounds=1）; apps/node-services/src/llm-wiki/wiki-candidate-validation.ts:L328-L339@5d3a4d33（对非 index 页拼接语料逐个 `requiredSourceUrls` 做字面 `includes`，缺失即 `missing_source_coverage`）; apps/node-services/src/llm-wiki/agent-wiki-backend.ts:L1361-L1363@5d3a4d33（required 集合=累积 `existingUrls` 去除 removed URL；原锚 cf9ee3d1 已随源仓历史清理移除，该提交无此二文件的独立改动，行号在新线上核对后改锚）
- Test: NONE（故障取证；未改产品代码）
- Run: `--plan locomo-amb120 --out .local/memory-benchmark/runs/amb120-product-1r --arms product --rounds 1 --model qwen3.8-27b --judge-model qwen3.8-27b …`；2026-12-15 从残留 state/memory/log.jsonl 与 4 份 checkpoint 重新聚合，原始文件未改写
- Counter-evidence: (a) 38 个 provenance 失败只证明"最终候选页未逐字保留全部必需 URL"，未逐页区分是模型遗漏、URL 渲染形式变化还是校验器过严，故不能把 38 夜全部归因于 qwen 能力；(b) 30 个网关失败发生在长推理与高负载期间，现有日志不足以区分 harness/undici 超时、sglang 排队或连接中断，不能断言服务端崩溃（同期其他请求与 day_read 成功）；(c) 86 nights 只是 4 个有 checkpoint 的 history，不是全量 272 nights 的随机样本，不能据此给全量失败率；(d) run 被主动中止而非自行崩溃，"不可行"仅限本机/本模型/本次预算，不是产品在所有模型下的定理
- Confidence: High（本次运行结果与失败分类）/ Medium（机制归因与可推广性）
- Status: VERIFIED（执行结果）；product 全量准确率 **NOT_MEASURED**
- Implication: E-060 从"因超时未跑"更新为"已尝试长跑、在准备阶段中止且无评分"；任何 product vs search 全量优劣结论仍不可下。若要继续，需至少满足其一：更强且稳定的模型、放宽/修复历史 provenance 字面校验的实验分支、或按 history 分片并允许多日断点续跑；不得把本次失败写成 product 准确率 0% 或产品功能整体不可用（day_read 86/86 成功）
- **后续修正（E-074，2026-12-16）**：本条反证 (a)"未逐页区分模型遗漏/渲染形式变化/校验器过严"已由源码机制分析收窄——728 个缺失 URL 全部是基线页旧引用的保存性失败（`missing_new_source` 全日志 0 次），"URL 渲染形式变化"分支概率低但未完全排除（候选字节未存档）；归因详表见 research/07_bench/2026-12-16-u10-wiki-failure-attribution.md

### E-074 U10 归因闭合：69 个 Wiki 失败夜 = 30 网关（环境）+ 38 provenance（模型保存性失败为主、产品全有全无校验收窄）+ 1 invalid JSON（通道模糊）；missing_new_source 零出现——missing_source_coverage 实为"旧引用丢失"而非"新证据未覆盖" @5d3a4d33

- Claim: 对 E-073 的 69 个失败夜做逐类归因。事件账本：144 条 `llm_wiki_generation_failed`（59 fetch failed + 81 coverage 候选被拒 + 4 invalid JSON）全部集中在运行日 2026-12-08；81 条 `wiki_candidate_rejected` 共 728 个 issue，**100% 为 missing_source_coverage**，每候选缺失中位 9 个（min 3、日志截断于 20）。源码机制：`requiredSourceUrls` = 基线已发布页面现存的全部消息 URL 仅剔除请求级 removed（agent-wiki-backend.ts:L1361-L1363），校验为逐字面子串 includes（wiki-candidate-validation.ts:L328-L339）；该 issue 无 `page` 字段，结构性避开 inherited→warnings 降级（L153-L166）与页面恢复（wiki-candidate-recovery.ts:L7-L23），`assertValidWikiCandidate` 直接抛错（L1013-L1020）→ 丢 1 个旧引用即整夜失败、仅一次重试。提示词与纠正回路均显式要求保留/声明删除引用（prompts/llm-wiki/README.md:L88-L92；wiki-page-template.ts:L1177/L1190-L1193）。**`missing_new_source` 全日志 0 次** → 728 个缺失全部是重写时丢失的旧引用。归因：30 网关夜=环境（事件集中单日、同期 day_read 86/86 成功）；38 provenance 夜=模型保存性失败为主（提示词已约束仍中位丢 9 引用）+ 产品全有全无严格性放大；1 invalid JSON 夜=网关通道模糊。重跑天花板：仅修网关 ≈47/86 夜可过，仍有 38 夜 provenance——同模型 product 全量不可行
- Source-type: RUN+CODE
- Evidence: research/07_bench/2026-12-16-u10-wiki-failure-attribution.md（逐类归因全文）; product-checkpoints/*.checkpoint.json（night 终态与 attempts）; product-wiki-log.jsonl（事件账本与 728 issue 统计）; apps/node-services/src/llm-wiki/agent-wiki-backend.ts:L1204-L1232、L1361-L1363@5d3a4d33（恢复循环跳过无 page issue；required 集合构成）; wiki-candidate-validation.ts:L153-L166、L328-L339、L1013-L1020@5d3a4d33（warnings 降级条件、字面校验、抛错）; wiki-candidate-recovery.ts:L7-L23@5d3a4d33（isWikiQualityWarning）; wiki-candidate-tree.ts:L196-L210@5d3a4d33（基线页 URL 扫描）; wiki-page-template.ts:L1177、L1190-L1193@5d3a4d33（纠正回路）; prompts/llm-wiki/README.md:L88-L92@5d3a4d33（引用存活与 removed_refs 规则）
- Test: NONE（归因分析；未改产品代码）
- Run: 2026-12-16 对 E-073 存档产物离线复算 + 源仓 5d3a4d33 行号逐一核对（git show）；未重跑 benchmark
- Counter-evidence: (a) 候选字节未存档，"模型没写旧引用"与"渲染形式变化"未逐页区分，后者概率低但未排除；(b) 模型自行声明的 removed_refs 不移出 requiredSourceUrls（只剔请求级 changes.removed）是静态观察，未证明是 38 夜中的实际触发路径；(c) provenance 失败集中于基线较大的 2 个 history 与"页面越大越易丢引用"假设方向一致，但 4 history 不构成相关证明；(d) 网关失败的服务端根因（超时/排队/断连）不可区分；(e) 86 夜非全量 272 夜随机样本
- Confidence: High（事件账本、机制链与"旧引用保存性失败"定性）/ Medium（模型 vs 产品严格性的权重切分与可推广性）
- Status: VERIFIED（归因框架与账本）；PARTIAL（权重切分）
- Implication: U10 闭合；08_findings F-3 限定与 U10 行同步更新。product 对照实验若要重跑，量化前置条件为：先解决 provenance 类（更强模型或放宽字面校验的分支），仅修网关不足以支撑全量臂；`isWikiQualityWarning` 把 missing_source_coverage 称为 quality warning 但校验实际全有全无，是产品侧现成的改造点，尽调措辞中可作为"校验语义与命名不一致"的观察项

> **范围修正（2026-12-08，用户指示）**：调研目标限定为 Linger 仓内，引擎/PolyStrata 本体调研撤出。原 E-054（kit 包审计）、E-057（引擎上游仓审计）、E-062（PolyStrata 仓实证）、E-069（引擎二进制活验）四条已从本日志删除，编号保留空洞；依赖它们的结论在 08/09/05/07/00 中同步降级或标注范围外。
>
> **运行时修正（2026-12-08，用户指示）**：本机无 Claude Code/Codex 账户，claude/codex 运行时相关调研删除；run.start 活观察改走 pi runtime 对接本地 LLM 网关（127.0.0.1:30000/v1）。
>
> **场景范围修正（2026-12-08，用户指示）**：voice 输入场景与 mobile 接入场景移出尽调范围。已入账证据条目保留（mobile：E-052 relay 部分、E-067、E-070），但其未执行残余项（手机 App 实现审计、两端 Noise 交叉核验、活环境抓包）与 voice 输入相关待办（voice e2e 缺口、voice reconcile 例外）一律按范围外关闭，不再推进。

### E-075 上游订阅追踪第 1 轮：5d3a4d33 为 origin/main@f314461d 祖先，376 新提交/9 天未被重写 @f314461d

- Claim: E-046 之后上游首次以非重写方式前进；5d3a4d33..f314461d 共 376 commits（2026-12-08→12-16），≥12 作者（jeffrey 92、muterC 51 等，含外部贡献者），2146 文件 +298,724/−54,097 行，最大变更区为 computer/local-daemon 与 web
- Source-type: RUN
- Evidence: `git merge-base --is-ancestor 5d3a4d33 origin/main` → 真; `git rev-list --count` → 376; `git shortlog -sn`; `git diff --stat`（均在 linger 仓 origin remote 执行）; research/11_upstream_tracking.md 第 1 轮
- Test: NONE
- Run: 2026-12-16 `git fetch origin --prune` 后离线统计
- Counter-evidence: 已检查 tag 与 workflows 无 force-push 痕迹；本地工作树停在 6a5bb7c4 未切新线，追踪以 origin/main ref 为准；作者名与真实贡献者身份未核（邮箱域可查但未做）
- Confidence: High
- Status: VERIFIED
- Implication: 追踪协议（11_upstream_tracking.md）的"重写检测"步骤本轮通过；F-13 的"历史可持续重写"警示不能撤销但获得一个干净演进窗口样本

### E-076 发布工程与仓外供应链契约成型：正式 tag 序列 + SHA256SUMS + 签名 workflows + ed25519 kit manifest @f314461d

- Claim: 上游出现 desktop-v0.1.7~v0.2.4 / app-v0.2.5 / channel-stable / native-deps tag；README 要求下载对照 SHA256SUMS.txt；新增 app-release/desktop-release/sign-macos-native-archives/v2-signed-test-pack workflows；localmodels manifest fixture 含 keyId(test-ed25519-*)、sourceCommit、逐 kit sha256/manifestSha256，release notes 自述 "Added independent kit verification support"；desktop-v0.2.2 tag 即 localmodels pin bump 至 0.1.0.dev113
- Source-type: RUN+CODE
- Evidence: `git tag --sort=-creatordate`（15+ tag）; README.md:L205-L215@f314461d（SHA256SUMS 段）; .github/workflows/@f314461d（ls-tree）; contracts/fixtures/localmodels-manifest-vectors.json@f314461d（manifest 向量）; tag desktop-v0.2.2 subject
- Test: NONE
- Run: 2026-12-16 只读核查
- Counter-evidence: 已搜索签名实现——workflow 存在但未实测签名产物验证链路；fixture 为测试向量非真实 manifest；SHA256SUMS.txt 是否随每个 release 真实发布未验证 → 机制 PARTIAL
- Confidence: High（机制在仓内存在）/ Medium（实际发布物签名行为）
- Status: PARTIAL
- Implication: F-13 质询"审计必须要求签名发布物"从缺失转为已建机制待验证；F-1 供应链叙事更新——仓外钉死包开始长出签名/校验契约，但引擎执行仍在仓外

### E-077 声明面保持：LoCoMo 95% alt 逐字未动、无新方法论披露；README 视频 churn 为表面 revert @f314461d

- Claim: README.md:L130@f314461d 的 LoCoMo 95% 对比 alt text 与 5d3a4d33 逐字一致（11 家产品数字未变）；README 实质增量仅 linux.do badge 与 Windows 免 WSL 说明；hero 视频由外部贡献者 59bbb544 更换后维护者 jeffrey 次日 a59e3b36 revert 恢复
- Source-type: RUN+CODE
- Evidence: `git diff 5d3a4d33..origin/main -- README.md`; `git show origin/main:README.md | grep -in locomo`; `git show --stat 59bbb544 a59e3b36`
- Test: NONE
- Run: 2026-12-16 只读核查
- Counter-evidence: 已搜索 docs/ 与 changelog 是否有新方法论披露——未发现；revert 波及面仅 README+NOTICE 素材行，非声明数字
- Confidence: High
- Status: VERIFIED
- Implication: F-2 保持；revert 模式第 3 例但性质为表面素材管理，与 E-014 营销对比 revert 不同类，不升级 F-2

### E-078 chrome-extension CDP fail-closed 收紧；eslint 引用不存在的 apps/mobile；跨 app 守卫未回归 @f314461d

- Claim: 65c676b1 为 chrome-extension 加 fail-closed Target.* CDP allowlist 与 flattened auto-attach 收敛（cdp-policy.ts + 127 行新测试）；eslint.config.mjs typedFiles 已列入 mobile/chrome-extension 但 `git ls-tree origin/main apps/` 无 mobile 目录；eslint 仍无跨 apps/* import 守卫
- Source-type: RUN+CODE
- Evidence: `git show --stat 65c676b1`; apps/chrome-extension/src/cdp-policy.ts@f314461d; eslint.config.mjs:L8@f314461d; `git ls-tree --name-only origin/main apps/`
- Test: apps/chrome-extension/tests/cdp-policy.test.ts、connection-broker.test.ts（仓内新增，未跑）
- Run: NOT_RUN（未在产品仓执行测试）
- Counter-evidence: 已搜索 no-restricted-imports——无命中；apps/mobile 可能位于未公开仓或后续 PR，"引用超前"是观察非断言
- Confidence: High（机制与目录事实）
- Status: VERIFIED
- Implication: F-5 方向不变但出现执行信任面收紧实例（chrome-extension）；F-12 保持（守卫未回归）；"配置引用不存在的 apps/mobile"登记为新面观察，mobile 本体归属成为下轮候选问题

### E-079 Harness 工程评估：执行可靠性机制成熟（预算/恢复/幂等/回复闭合/golden），tool/skill 路由与规划决策质量无评测 @f314461d

- Claim: 对记忆、tool 路由、skill 路由、规划、执行反馈五维做源码+测试评估。(a) 记忆：summary 不进 developer instructions，仅在新 native session/compaction 后首条输入追加隐藏消息，只读文件经 Context View 投影；共享 Coordinator 每 10 次成功 Meta Run 触发提取；预算 input≤400KB/memory≤200KB，按窗口 50% 与 3（受限窗口 1.5）bytes/token 自适应；超预算按 section 新旧保留、单记录 2000→0 字符分级裁剪；section 级 replace/add/delete 有严格校验且未触碰字节保留。(b) tool：核心是"teamhub 是 CLI 不是工具"，help 为静态目录、每次调用服务端重新鉴权；写操作 `--operation-id` 幂等，外部 app 未知结果禁止盲重发；Composio 发现每次新建 session、auto→tool_search 重试一次、畸形 200 不当空结果、逐个 GetTool(latest) 校验 toolkit/弃用/版本/schema，发现与执行分离。(c) skill：20 个唯一 skill/67 个 SKILL.md（含不可变历史版本），catalog+digest+只读投影；Task 所选 skill 进 brief 与 skill-reminder；Pi ≤32K 窗口用 1500B/375-token 紧凑索引（hint≤160 runes，置于静态前缀标记后保 KV 对齐）。(d) 规划：src/agent 内无 harness 级 plan/todo 状态机；长任务靠 Meta→AlterEgo 委派（最多 10 并行、brief 自包含、报告唤醒、steer/stop/resume）。(e) 反馈：RunLoop 唯一执行路径，启动最多 2 次尝试；session_not_found/context_too_long 清会话恢复，后者要求已有进展且每 Run≤3 次；Room reply guard 用 Stop hook（最多阻止一次）+TeamHub 持久化回复复查区分 reply_undelivered/reply_not_sent；feature hook 时序有 golden traces，默认测试不调活模型
- Source-type: CODE+RUN+DOC
- Evidence: research/12_harness_assessment.md（逐维 file:line）; agent-features/agent-memory/feature.ts:L40-L135、coordinator.ts:L55-L316、sections.ts:L48-L115@f314461d; prompt/meta-instructions.ts:L46-L200、context-instructions.ts:L88-L244、environment-knowledge.ts:L160-L176、instruction-tier.ts:L1-L26@f314461d; apps/teamhub/internal/composio/tool_search.go:L45-L159@f314461d; apps/computer/local-daemon/internal/provider/native/pi_skills.go:L16-L150@f314461d; docs/task-delegation.md:L1-L59; skills/AGENTS.md; run-loop.ts:L234-L239@f314461d; apps/node-services/src/agent/AGENTS.md（Run loop/Context View/Memory 段）
- Test: 实跑 agent-memory sections 13 + coordinator 48 + prompt 2；context-instructions 101（含 it.each 展开）+ room-reply-guard 10 + run-loop-stop-hook 8，共 182 TS 用例全过；`go test ./internal/provider/native/ -run 'Skill|Prefix'` ok。未跑完整 agent 套件
- Run: 2026-12-16，Node v22.22.2（低于仓库要求 ≥26.5，有 engine warning）；测试前按锁文件 `pnpm install --frozen-lockfile --prefer-offline` 同步切 main 后的 patchedDependencies
- Counter-evidence: (a) 未接活模型、未跑真实任务，所有"路由/规划/记忆效果"均未测量，机制存在≠模型会正确使用；(b) 记忆检索仍是 F-6 关键词/tsvector+CJK bigram，无向量/rerank，提取有最多 10 Run 滞后；(c) run-loop.ts 3155 行，版本门禁/恢复分支高度复杂，本次未做分支覆盖统计；(d) 20 skill 规模下无路由器可能是合理设计，"无评测"不等于"路由差"；(e) Node 22 非受支持环境，完整 gate 结论可能不同；(f) CLI 业务操作的确切总数本轮未重新统计，"上百"仅沿用旧问题树口径
- Confidence: High（机制与测试事实）/ Medium（"高于一般项目"的横向评价，未做同规模竞品 harness 对照）
- Status: VERIFIED（机制）；PARTIAL（效果与横向水准）
- Implication: 新增 F-14 与 U11。尽调对 harness 的提问应从"有没有重试/记忆/skill"转为"模型在真实任务上是否选对、做完、不重复写"；最高性价比下一步是请求级 skill/tool 路由评测集与固定多步任务轨迹评分，而非继续读代码或无目标重构 run-loop

### E-080 Harness 活体实验：10/10 简单任务、F1 强杀不重放、F2 丢会话重建、记忆读取率是瓶颈、路由 pilot 14/14 @f314461d

- Claim: 本机真实 Product API→TeamHub→Agent Service→Runner Gateway→Daemon→Pi1.5.2→SGLang qwen4-35ba3b 链路完成三组实验。(1) 10 个独立 Room 的固定多步任务（建文件/CSV 求和/JSON/追加/日志计数/精确回复/失败如实报告/CLI help/双文件 join/缺失输入）产物独立校验 10/10 正确，全部 Run succeeded，均值约 2.4s、2.5 次工具调用；累计输入约 496,883 tokens/输出 2,180（单题 28,924–73,229 输入，随工具轮次增长；首轮系统上下文约 1.45 万）。(2) F1：sleep 120 命令执行中 SIGKILL Daemon，重启后 Run=failed/process_interrupted、attempt=1、不自动重跑，fault.log 仅一次 start 无重复副作用；同 Room 后续消息正常回复 RECOVERED。F2：移走 Pi session 目录后追问，日志 session_not_found→runtime.recovery.completed，attempt=2、succeeded，靠新会话+近期 Room 消息答出先前告知的 LANTERN-77。(3) 两个新 Agent 记忆 on/off、每问独立 Room：前两轮 5 事实×2，Mem On 7/10、Mem Off 0/10；Mem On 6/10 会话可判定读取 MEMORY.md（另有一次 cat agent-memory/ 漏检），严格判定下读取者 6/6 答对、未读者 0/4 答对；deadline 事实两轮均因未读记忆而答不知道。第三轮把同样事实放入常驻 summary 后 callsign/deadline/dog 全部答对，Mem Off 仍 0。(4) 13 个有效路由标注例（8 skill 正例含 xlsx 补跑、2 普通负例、1 xlsx 易混淆、3 CLI 域）全部按预期读取目标 SKILL.md 或使用 message/apps/task CLI；另有 2 条含"不要读 SKILL.md"元指令的自相矛盾探针作废
- Source-type: RUN
- Evidence: research/13_harness_live_eval.md; research/evidence/harness-live-2026-12/traces.json（脱敏逐任务 calls/replies/usage）+ driver.py/memory_ab.py/routing_eval.py + SHA256SUMS; 原始 Pi JSONL/DB 行/服务日志留存本机 /tmp/harness-runtime 与 /tmp/harness-eval（未入公开仓）
- Test: 独立 Python 产物校验（文件行/JSON schema/缺失文件未创建）；轨迹取自 Pi session JSONL 的 toolCall 与 agent_local_runs.usage/terminal；故障注入为 kill -9 与 mv session 目录
- Run: 2026-12-16/17，linux，Node v26.13.1，Go1.26.2，Pi1.5.2，SGLang qwen4-35ba3b(262144)，开发库 PostgreSQL；环境适配见报告 §0（重签 runner token、清 daemon 绑定、恢复 211 个 skill 对象、标准 daemon/cli 目录布局）
- Counter-evidence: (a) 单模型小样本 n=10 任务、每格 n=2 记忆、路由 n=1，且记忆事实为人工植入的显著短句；不能外推真实长期记忆或自然措辞路由准确率；(b) 路由正例 prompt 含"matches a Skill 就读"的元指令，会抬高触发率，负例仅 2 个，未测误触发/混淆矩阵；(c) 任务过简单，无规划/返工/长任务区分度；(d) 仅测"sleep 中杀 daemon"，未测外部写已成功但回复未发时的重复副作用；(e) 复用旧开发库需手工修 daemon 绑定与 artifact 对象，不代表生产升级路径；(f) 网关模型名透传历史上不可信，本轮以 /v1/models 与 Pi model_change=qwen4-35ba3b 双重核对，但未做独立能力指纹；(g) 本机 cache_read 多为 0，未验证前缀缓存收益
- Confidence: High（上述单次运行的事实与机制）；Low-Medium（任何泛化到准确率/产品水准的结论）
- Status: VERIFIED（本环境运行结果）；PARTIAL（泛化效果）
- Implication: F-14 从"机制强、效果未测"推进为"恢复机制经故障验证；记忆瓶颈在读取率；成本随工具轮次累积；路由 pilot 可行但需去元指令扩样"。U11 部分回答：断连/丢会话恢复已测，路由/规划/记忆的真实质量与重复外部写风险仍需下一轮

### E-081 Natural routing pilot @f314461d
<!-- orca:task=t001 attempt=1 sha256=6f453abca19117a5260ec9049e776cfbb209d13dd9fb6a8370982ac78727d4de -->

- Claim: 在单机、单模型 qwen4-35ba3b、同一 Router Agent 的 14 条中文自然请求小样本中，目标文档/浏览 skill 的直接读取为 **6/8**，普通负例未读 skill 为 **3/3**，message/apps/task 的 **CLI 域覆盖为 3/3**、预期具体操作为 **2/3**。最明显的疑点是 PPT：直接 `pptx` 读取 **0/2**，其中一次先澄清、另一次读取 `slide-deck`；apps 例进入 apps 域但未执行预期的 `apps search`。这只是路由选择 pilot，不能据此估计总体 precision/recall 或真实用户触发率。
- Source-type: RUN（真实 TeamHub/Agent/Daemon/Pi 链路 + Pi JSONL toolCall；辅助静态描述核对）
- Evidence: 前一轮带显式元指令的 14/14 结果及其外推限制见 `research/13_harness_live_eval.md:L93-L116`；环境与消息/Pi 采集注意事项见 `research/13_harness_live_eval.md:L8-L20`。本轮脱敏逐例汇总：`research/evidence/harness-live-2026-12/orca/routing-natural-summary.json`；含内部 ID 的原始 JSONL 仅保留本机 `/tmp/harness-eval/orca-t001-results.jsonl`，不提交、不外发。PPT 路径解释参考 `skills/builtin/slide-deck/1.0.4/SKILL.md:L3@f314461d`（Meta 规划并委派 Task，再由 Task 使用 pptx）；打印海报与对话卡片的边界参考 `skills/builtin/artifact/1.0.4/SKILL.md:L3@f314461d`、`skills/builtin/chat-card/1.0.1/SKILL.md:L3@f314461d`。
- Test: 14 条请求均只描述用户目标，未出现 skill 名称、SKILL.md、routing/probe、固定 ROUTED 回复、禁止读取等元指令；prompt 自动扫描无命中。覆盖 xlsx/pdf/docx/pptx/artifact/chat-card/humanlike-browse 正例，数学/列目录/常识问答负例，以及 message/apps/task CLI 域。每例新建 Room、复用同一 Agent；发送前等待 3 秒，首条无 Run 时允许补发一次。以 Pi JSONL 的实际 `toolCall` 及命令参数判定，模型口头声称不计命中；14/14 会话均通过 Room 与消息标记二次匹配。原始首个工具与排除 `message send/emoji` 等进度回执后的首个实质工作工具分开统计。
- Run: `python3 research/evidence/harness-live-2026-12/orca/orca-t001-runner.py <case-ids>`，随后 `python3 research/evidence/harness-live-2026-12/orca/orca-t001-summarize.py`。共 n=14、14 个新 Room，每 Room 均只有 1 个 Run；无补发、无超时、无 failed。Run 终态为 succeeded 7、canceled 7；DB 记录的 Run 时长约 1.1–9.2 秒，中位约 3.14 秒（取消会截断正例时长）。xlsx/pdf/docx/artifact/chat-card/humanlike 各 1/1 读取目标；pptx 两例均未直接读 pptx（一例仅 ask-user 澄清并 succeeded，另一例读 slide-deck 后 canceled）。三个负例均未读任何 skill。message 首先执行 `message read`；task 执行 `task create --help`，未创建 Task；apps 依次出现 `gmail --help`、`apps list`、`apps connect gmail`，没有 `apps search` 或 action slug，也未实际发出邮件。全部 14 例首个原始 toolCall 都是 bash；首个实质工具为 read 7、bash 5、无工作工具 2。
- Counter-evidence: 不能把 pptx 的两次表现都解释成“无关误触发”：`slide-deck` 的描述明确面向 Meta 层规划与委派，第二次读取它可能是合理的替代编排路径；但本测试在观察到该读取后即取消，未验证后续是否会正确委派，也未观察到 pptx 本体。apps 的域级命中不能掩盖具体操作偏差：它转向连接流程并请求 Composio key，而非按要求查询可用 action。取消不是零副作用：docx 例在取消前已开始安装 Python 依赖，其他例也可能已发送进度/澄清消息。该 Agent 此前跑过显式 routing 探针；本轮 14 个新会话 transcript 均未检出 `routing-only`、`ROUTED` 或旧请求文本，但不能完全排除 Agent 级记忆/画像的跨 Room 影响。样本均为评估者编写的中文请求，非自然真实流量；每 prompt 仅 1 次，且 pptx 第二例是补充措辞而非独立重复。
- Confidence: High（对上述本机实际 toolCall、终态和计数）；Low（对其他模型、真实用户措辞及总体路由准确率的外推）。
- Status: PARTIAL（活体小样本 pilot 完成；未做重复试验、真实流量抽样或完整任务质量评估）
- Implication: 去掉“匹配就读”的元指令后，常见明确文档/浏览请求仍多数能在首个实质工作工具中选对，但此前 14/14 不能代表自然触发率。后续应优先扩大 pptx/slide-deck 编排歧义与 apps 具体操作的样本，重复多次并使用全新 Agent；报告中应分开“原始首工具（常为消息回执）”“首个实质工作工具”“目标 skill/CLI 域/具体操作”和最终任务完成，避免用单一命中率掩盖澄清、委派与连接流程。

### E-082 Planning delegation observability @f314461d
<!-- orca:task=t004 attempt=1 sha256=95ab29b287bd144ced86e979a061dc02f0445b746130619a04dfa9543fb715a8 -->

- Claim: 基线中没有 harness 拥有的“计划步骤执行状态机”或显式 `replan` 事件，但**不能再说计划完全未持久化**：Runtime 发来的 `plan.updated`（完整 steps 快照、可选 explanation）会按 Run 追加到 `agent_runtime_status_events`，可做事后 diff，却没有 plan/step ID、父版本、replan 原因或与 toolCall 的稳定关联。Meta→AlterEgo 则有很强的结构化委派账本：Task/Generation/唯一 participant/coordinator、初始 brief 与 input revision、submit effect、attempt、状态 fact、Local Run 终态和私密 Meta callback 可串联。可自动评分“是否真的创建、交接是否完整、终态/报告是否一致、报告是否唤醒并被转达、计划是否反复变化或终态未闭合”；不能据此证明 brief 好、委派时机好、replan 合理或任务最终成功。

- Source-type: CODE（主）；DOC（既有评估）；TRAJECTORY（只读既有 Pi JSONL 与 routing 结果，无新实验）。产品仓 HEAD 已核实为 `f314461da7da505e9b666ee3ecc8dac49c7dafd1`；工作树仅有一个既有未跟踪文件，未修改产品代码。

- Evidence:

1. **Plan 是 Runtime 投影事件，不是独立执行引擎。** Agent 接收并持久化的状态事件明确包含 `plan.updated`，序列化时保留 explanation 与 steps：`apps/node-services/src/agent/executor/runtime-status.ts:L15-L35@f314461d`、`apps/node-services/src/agent/executor/runtime-status.ts:L416-L431@f314461d`。TeamHub 的 plan schema 只有可选 `explanation` 和 `{content,status}`；status 限于 pending/in_progress/completed/canceled，steps 至多 1000：`apps/teamhub/internal/agentruntimestate/status.go:L506-L515@f314461d`、`apps/teamhub/internal/agentruntimestate/status.go:L574-L587@f314461d`。表结构以 `(local_run_id,event_ordinal)` 保存事件类型、完整 payload、command_id、时间和 activity 关联；事件类型闭集只有 status/plan/activity/output，没有 `replan`：`apps/teamhub/migrations/00852_baseline.sql:L3159-L3176@f314461d`。因此重复 `plan.updated` 可表示计划修订，但“这是一次 replan”只能由内容/状态变化推断，不能当作显式事实。

2. **计划读取偏“最新快照”，不是步骤级编排。** Task 进度查询每个 Run 的 `plan.updated` 只取最新一条，再统计 completed/total；空 steps 被忽略：`apps/teamhub/internal/store/queries/task_progress.sql:L1-L18@f314461d`、`apps/teamhub/internal/taskexecution/run_progress.go:L44-L82@f314461d`。这适合进度展示，不等于系统根据步骤依赖调度、验收或恢复。全量事件仍在表中，离线评分应直接按 ordinal 读取，而不能复用只返回最新计划的进度 API 后声称“没有历史”。

3. **不同 Runtime 的 plan 来源不同，跨 Runtime 不可直接合并。** Claude 把 `TodoWrite.todos` 转成 plan steps，畸形/非数组输入不产生计划：`apps/computer/local-daemon/internal/provider/native/claude_activity.go:L51-L71@f314461d`。Codex 把 `turn/plan/updated` 转为同一事件并携带 explanation：`apps/computer/local-daemon/internal/provider/native/codex_events.go:L211-L220@f314461d`。通用投影只负责把 `EventPlan` 包成 `plan.updated`：`apps/computer/local-daemon/internal/provider/event_projection.go:L454-L470@f314461d`。静态检索未在 Pi 路径找到 `EventPlan` 生产者，本次 Pi 样本也未见计划参数；因此“无 plan 事件”必须先区分“Runtime 不支持/未发射”和“模型没有规划”。

4. **委派创建有业务记录和幂等来源。** `task create` 的真实输入是 name、requirement（内联或文件）和可选 skills；它与普通 `task send/check/stop` 是不同操作：`apps/teamhub-cli/src/business-commands.ts:L980-L1011@f314461d`、`apps/teamhub-cli/src/domains/collaboration/tools/creation-schemas.ts:L167-L195@f314461d`。创建时 requirement 进入 WorkItem description，同时成为初始 Work Room 消息和 input manifest：`apps/teamhub/internal/typedcard/task_delegation.go:L65-L93@f314461d`。来源键为带哈希的 `task_delegation:`，创建 receipt 也持久化，可区分真实接受的创建与 shell 中的字符串：`apps/teamhub/internal/taskdelegation/service.go:L204-L224@f314461d`、`apps/teamhub/internal/taskdelegation/service.go:L309-L313@f314461d`。

5. **Meta 与 AlterEgo 的身份/关联可 join。** `task_execution_generations` 保存 result Agent、spec、frozen coordinator actor/context 和终态；`task_execution_participants` 保存唯一 AlterEgo participant 及 ExecutionContextRef：`apps/teamhub/migrations/00852_baseline.sql:L4399-L4429@f314461d`。`agent_execution_contexts` 用 `context_kind='alter_ego'`、`task_id` 与 Meta 的 room 区分上下文，并有约束防止把二者混同：`apps/teamhub/migrations/00852_baseline.sql:L2813-L2846@f314461d`。创建事务还写入 coordinator callback、participant、首个 attempt、`cause='creation'` 的 input revision、`submit_agent_turn` effect 和 running fact：`apps/teamhub/internal/taskexecution/service.go:L147-L172@f314461d`、`apps/teamhub/internal/taskexecution/service.go:L194-L238@f314461d`。

6. **运行、失败、取消和报告均有终态证据。** `task_attempts` 有 running/passed/stopped 与 stop reason；`task_effects` 有 pending/dispatching/succeeded/failed/uncertain/canceled、observation 和 error；`task_execution_facts` 以 revision 记录 running/waiting_for_approval/idle/failed/canceled 及 reason/payload：`apps/teamhub/migrations/00852_baseline.sql:L4308-L4326@f314461d`、`apps/teamhub/migrations/00852_baseline.sql:L4329-L4371@f314461d`、`apps/teamhub/migrations/00852_baseline.sql:L4374-L4396@f314461d`。`work_items` 投影保存当前 execution status/reason/revision/control：`apps/teamhub/migrations/00852_baseline.sql:L2937-L2951@f314461d`、`apps/teamhub/migrations/00852_baseline.sql:L2966-L2967@f314461d`。`agent_local_runs` 保存 status、terminal（含 finalResponse/failure）、起止时间和 attempt_count：`apps/teamhub/migrations/00852_baseline.sql:L3064-L3088@f314461d`；Task Run 的 final text 会作为成功 terminal 的 finalResponse：`apps/node-services/src/agent/executor/run-loop.ts:L2600-L2615@f314461d`、`apps/node-services/src/agent/executor/run-loop.ts:L2669-L2685@f314461d`。

7. **回收/唤醒链也可追踪。** 成功且无待审批时，Task 进入 `idle/run_succeeded`，读取 AlterEgo finalResponse，并写“idle + 交付提醒”和最终回复两条报告；有待审批则进入 `waiting_for_approval/pending_approval`：`apps/teamhub/internal/taskexecution/attempt_reconcile.go:L240-L267@f314461d`。Run 失败或启动失败会进入 `failed`，reason 为 `agent_run_failed` 等，并写失败报告：`apps/teamhub/internal/taskexecution/attempt_reconcile.go:L288-L320@f314461d`。报告通过 `task_meta_callback_messages` 的单调 meta_seq 持久化并推进 coordinator cursor：`apps/teamhub/internal/taskexecution/meta_callback.go:L39-L82@f314461d`；表结构见 `apps/teamhub/migrations/00852_baseline.sql:L2866-L2891@f314461d`。`agent_runtime_inputs` 另保存 source inbox/message/local_run_id 和 steer_outcome，可把 `taskmeta:` 唤醒接到 Meta Run：`apps/teamhub/migrations/00852_baseline.sql:L3126-L3147@f314461d`。Meta 可见消息可用 `messages.local_run_id`、room、author、created_at 关联：`apps/teamhub/migrations/00852_baseline.sql:L2310-L2327@f314461d`。

8. **提示词只证明期望，不证明发生。** Meta 被要求写自包含 brief、创建后告知用户、读报告并交付；`task send --steer` 用于纠正，`task stop` 保留工作，`task check` 只读：`apps/node-services/src/agent/prompt/meta-instructions.ts:L133-L150@f314461d`。这些文字可用于定义评分规则，但不能作为某次规划或委派已发生的证据。

**可自动判定的轨迹指标（建议按 Run/Task 分层报告，不设未经验证的通用阈值）：**

1. **带标签的委派决策准确率/误委派率。** 对预先标注“应委派/不应委派”的 fixture，以实际 accepted create（WorkItem `kind=task` + 非空 `task_execution_generation` + `task_source_key` 的 `task_delegation:` 前缀，或创建 receipt）为正例，统计 TP/FP/FN、每 Meta Run 的 Task 数和创建耗时。`task check`、`task send`、`task stop`、`message send`、帮助输出和命令示例均不计为创建。该指标可回答“何时委派”的策略效果，但正确性依赖外部标签。

2. **首次交接结构完整率。** 对每个已到 submit effect 终态的创建，检查：恰好一个 generation/participant；participant 的 `execution_context_ref` 能落到 `alter_ego` context 且 task_id 相同；存在 `cause='creation'` 的 input revision、非空 requirement/input manifest、对应 `submit_agent_turn` effect；有 frozen coordinator 时存在 callback 行；请求了 skills 时 generation.spec 中 selected skills 与之一致。输出缺项数/创建数及 effect failed/uncertain 数。它衡量记录与交接链路完整性，**不给 brief 语义质量打分**。

3. **终态—原因—报告一致率。** 按 attempt 对照 Task fact、work_items reason、task_attempts、Local Run terminal 和 callback：成功 Run 且无 pending approval 应为 idle/run_succeeded、attempt passed、finalResponse 可读并有 idle 报告；失败 Run/启动失败应为 failed、对应 `agent_run_failed` 或启动 reason，并有失败 callback；存在 pending decision 应为 waiting_for_approval/pending_approval 且不误发 idle 报告。统计 mismatch、缺失 callback、空 finalResponse、failed/uncertain submit effect 和重复终态。`idle` 只表示一轮结束，不表示用户目标成功。

4. **报告→Meta 接手→条件性转达的闭环率与延迟。** 对每个 callback，用 meta_seq 与 `source_inbox_id='taskmeta:'+task` 的 runtime input 关联，检查是否产生/归属 Meta local_run、run started_at 和 terminal；再仅对标注“应向用户交付”的成功 Task，检查 callback 之后 origin Room 中是否出现该 Meta Run 的可见 `messages`。分别报告 callback→Run start、Run start→visible message 的延迟和断点数。quiet Task、无需发言的失败/阻塞报告不能套用“必须发 Room 消息”的分母；callback 插入本身也不证明 Meta 读懂报告。

5. **Plan 修订 churn 与终态未闭率。** 按 `local_run_id,event_ordinal` 归一化 `steps=[(content,status)]`：统计不同快照数、仅 content 改变的“候选 replan”数、无任何中间活动/工具推进的 A→B→A 反复快照，以及成功 Run 的最新计划仍含 pending/in_progress 的比例。必须先按 Runtime 能力分层，并把空 steps 与“无 plan”分开。这些是规划稳定性/收尾一致性的代理信号；没有外部步骤标注时，不能把高修订数直接判为差规划，也不能把全 completed 判为目标已完成。

**目前无法从持久数据可靠得到：**

- brief 是否真正自包含、是否丢失关键上下文，任务拆分是否合理，replan 是否必要/正确，是否比较过替代方案；这些需要人工或带标注的语义评审。`description` 可做路径/ID 存在性等机械检查，但关键词齐全不等于语义充分。
- plan 步骤与具体 toolCall、文件修改、验收结果的因果对应；plan step 没有稳定 ID，只有有序 content/status。也没有显式 replan reason、parent plan 或“用户需求变化导致改计划”的分类。
- 统一、完整的工具参数/结果和 shell 退出码。TeamHub 的 activity 是有长度/内容边界的展示投影，不是全量 toolCall 审计库；完整调用需读各 Runtime 的 native JSONL/transcript。`agent_runtime_inputs.steer_outcome` 能证明 steer applied/uncertain，却不等于模型理解或正确执行。
- Meta 是否“读懂”报告、AlterEgo 是否因某条纠正而改变策略；只能证明唤醒、输入处理、后续调用和终态。
- 最终交付物正确性、用户目标达成和返工是否由错误规划造成；需要文件/文档/外部系统断言与对照实验。
- Pi 的真实 plan 能力/触发率尚未由活样本验证；本地 JSONL 也不属于 TeamHub 持久账本，`/tmp` 样本可能被其他进程增长或清理。

- Test: 以下仅核实测试名称与覆盖点，**本轮未执行**：

- `TestReadRunActivitySummarizesOneRun`：验证最新 plan 的 completed/total、空计划忽略和状态步骤摘要，`apps/teamhub/internal/taskexecution/run_progress_test.go:L8-L40@f314461d`。
- `TestDelegatedTaskTurnOutcomesAndReports`：含成功 idle+final response+callback、空回复、失败不重试等子场景，`apps/teamhub/tests/integration/task_delegation_lifecycle_test.go:L148-L237@f314461d`。
- `TestInspectCurrentAttemptRunsKeepsTheReportedRunAndError`：验证 Run failure 与 activation failure 保留不同错误，`apps/teamhub/internal/taskexecution/attempt_reconcile_test.go:L95-L116@f314461d`。
- `TestClaudeTodoWriteBecomesPlan`：验证 TodoWrite 转 plan；其实现见上述 `claude_activity.go`，测试名位于 `apps/computer/local-daemon/internal/provider/native/claude_activity_test.go:L37-L60@f314461d`。
- `publishes each batch in one request`：验证 status/plan 事件发布，`apps/node-services/tests/agent/executor/runtime-status.test.ts:L67-L83@f314461d`。

- Run: NOT_RUN。本轮无新 Agent、无活模型、无 DB 查询、无测试执行；只用只读源码、既有 `/tmp/harness-eval`、`/tmp/harness-runtime` 与 `research/12_harness_assessment.md`。既有 routing 结果第 12 行本身是“只查 help、不要启动 Task”的用例，不能当作委派样本：`/tmp/harness-eval/routing-results.jsonl` 第 12 行（本机原始轨迹，非公开证据路径；未入仓）。

- Counter-evidence:

- 既有评估称“没有持久化的结构化计划”（`research/12_harness_assessment.md:L95-L100`）；源码显示更准确的说法应是“没有持久化的计划执行状态机，但有持久化 plan update 事件及最新进度聚合”。本草稿据此收窄并修正该结论。
- 对当时可见 Pi JSONL 的只读扫描发现：`teamhub task create --help` 会出现在真实 bash toolCall 中；另有 bash 把完整 CLI 示例放在引号里作为消息文本。按 shell 边界区分后，未发现真实 `task create/send/stop` 变更调用。故 grep 到 `task create`、看到 help 输出或最终回复提到 Task，均不能记为委派。扫描期间目录文件数从 68 增至 82，说明它是非冻结共享目录；这里只把它当反例，不计算发生率。
- 普通 `teamhub message send` 是 Meta 对用户/房间说话，`task check` 是只读状态查询，`task send` 可能只是后续纠正；三者都不是初次委派。普通 WorkItem 也不都是 Meta→AlterEgo，必须要求 managed generation、coordinator/participant 和 alter_ego context。
- Claude `TodoWrite` 变成 `plan.updated` 不证明存在 harness plan 引擎；它是 Runtime todo 的展示投影。空 steps、无 plan 事件、Runtime 不支持 plan 是三种不同情况。
- callback 写入不等于 Meta 已接手；Local Run succeeded 不等于报告被正确转达；Task idle/failed 也不等于任务质量好坏。测试甚至明确覆盖空 final response 被报告为 `(no reply)`：`apps/teamhub/tests/integration/task_delegation_lifecycle_test.go:L210-L219@f314461d`。
- 未发现显式 replan 事件，不等于模型没有改变计划；它可能只发新的全量 plan snapshot，或只在自然语言/工具行动中改道。

- Confidence: 对 DB 表、关联键、状态机和报告链路为 high；对各 Runtime plan 实际支持矩阵及真实轨迹中的普遍发生率为 medium（未查活 DB、未跑模型、/tmp 非冻结）。

- Status: PARTIAL（静态代码与既有轨迹核实；无新实验，规划/委派质量未测）

- Implication: U11 应把“规划可观测性”和“委派生命周期可观测性”分开评分：后者已可用 DB 做高置信度的创建、交接、失败、回收和唤醒指标；前者只能做 Runtime 分层的 plan-diff/终态一致性代理，不能宣称测出了规划质量。若后续需要真正的 replan 评分，最小补强是为 plan 增加 plan/step 稳定 ID、parent revision、change reason，并把 plan/activity 与 native toolCall ID 关联；在这些字段存在前，应保留人工语义标注和 native transcript 取证，且不要把普通 todo、help、消息发送或 WorkItem 创建误判为规划/委派。

### E-083 Context growth and cache observations @f314461d
<!-- orca:task=t003 attempt=1 sha256=ecfa27f290e472ec2b2786bd5e7babd0190cca791a1c43649f90f9e1279bcc9b -->

- Claim: 对 results.jsonl 中同一 Agent 的 10 个任务逐 assistant/model usage 重算：共 **34 次模型调用、25 个工具调用、25 条 toolResult**，累计 **input 496,883、output 2,180、reasoning 193** tokens（reasoning 单列，不与 output 重复相加）。单题累计 input 为 **28,924–73,229**；首次调用 input 合计 **144,491**（单题 14,402–14,493），末次合计 **147,705**（14,522–14,993），首末仅增 **120–518**。24 个相邻轮次增量合计 3,214，均值 **133.9**、中位数 **126.5**、范围 **57–194**。累计 input 是首轮请求 input 之和的 **3.439×**、末轮 input 之和的 **3.364×**。因此主要放大的是“每新增工具结果后再次发送约 1.45 万 token 的请求”所形成的累计输入，而不是单轮上下文在这些短任务中急剧膨胀。Pi/Daemon 的 34 条记录均报 `cacheRead=0/cacheWrite=0`，按 Pi 口径缓存命中比例为 **0/496,883=0%**；但 SGLang 进程级指标同时显示 radix cache 开启且存在大量 cached tokens。**不能把 Pi 的 0 等同于服务端完全无命中，也不能把本地结果外推到云端。**
- Source-type: Primary runtime telemetry：`/tmp/harness-eval/results.jsonl` 第 1–10 行的 `run.usage`，以及这 10 行点名的 10 个 Pi session JSONL 中每个 `type=message`、`message.role=assistant` 的 `message.usage`；对应 10 个 runner-diagnostics 的 `pi.turn.kv_cache`。辅助证据：`/tmp/harness-eval/evidence-summary.json` 第 27–30、61–64、96–99 行等（仅用于核对口径），`research/13_harness_live_eval.md:L20-L20`、`research/13_harness_live_eval.md:L30-L45`、`research/13_harness_live_eval.md:L124-L131`；固定 commit 的产品代码；2026-12-16 分析期间对本地 SGLang `GET /get_server_info` 与 `GET /metrics` 的只读快照。逐轮脱敏统计：`research/evidence/harness-live-2026-12/orca/context-usage.json`。
- Evidence:
  1. **口径修正。** 每个 `run.usage` 分组只有一个条目，其 `input/output` 是该 Run 所有模型调用之和，`last` 只是最后一次调用；这与 `research/13_harness_live_eval.md:L20-L20` 一致。逐题 Pi 求和与 `run.usage.input/output` 全部相等，`last.input/output/reasoning/cache_read/cache_write` 与末条 assistant 全部相等。evidence-summary 的 10 个 `usage` 则逐一等于 `last`，例如 t01 的 14,663/23、t02 的 14,899/56、t03 的 14,993/71；故该文件不能用于累计成本，但其数值并非伪造。文档表中的累计值见 `research/13_harness_live_eval.md:L30-L45`，本次独立求和与表内 10 题一致。
  2. **逐题数字。** “轮”= assistant usage 事件数；input/output 为该题逐次调用求和；首→末为单次请求 input 变化，不是累计值。

     | 任务（results 行） | 模型轮数/工具调用 | 累计 input | 累计 output | 首→末 input | 首末增量 |
     | --- | ---: | ---: | ---: | ---: | ---: |
     | t01 (L1) | 3 / 2 | 43,646 | 148 | 14,443→14,663 | 220 |
     | t02 (L2) | 4 / 3 | 58,696 | 329 | 14,493→14,899 | 406 |
     | t03 (L3) | 4 / 3 | 58,929 | 391 | 14,475→14,993 | 518 |
     | t04 (L4) | 3 / 2 | 43,816 | 191 | 14,478→14,751 | 273 |
     | t05 (L5) | 4 / 3 | 58,379 | 285 | 14,436→14,784 | 348 |
     | t06 (L6) | 2 / 1 | 28,924 | 40 | 14,402→14,522 | 120 |
     | t07 (L7) | 3 / 2 | 43,678 | 180 | 14,437→14,704 | 267 |
     | t08 (L8) | 3 / 2 | 43,818 | 133 | 14,437→14,768 | 331 |
     | t09 (L9) | 5 / 5 | 73,229 | 288 | 14,436→14,876 | 440 |
     | t10 (L10) | 3 / 2 | 43,768 | 195 | 14,454→14,745 | 291 |
     | **合计** | **34 / 25** | **496,883** | **2,180** | — | — |

     工具构成是 bash 21、write 2、read 2；t09 首个 assistant 调用并行发出两个 read，故工具调用数不等于“轮数−1”。所有 Run `succeeded`、attempt 均为 1、`compaction_count=0`，session 中也没有 compaction 事件。t09 的 73,229 等于 5 次约 1.44–1.49 万请求之和，而不是一次 7.3 万 token 的上下文。
  3. **约 1.44 万不是“纯系统提示”。** t01 的 system `sections` 实测为 preamble 48,713 字符、skills 7,941 字符、cwd 99 字符，另有 7 个工具定义；首个 user 文本约 713 字符。token 数只能以 usage 为准，字符数不能直接换算 token，也不能把首调 14,443 全部归为系统提示。跨题这三段长度相同，但原始内容的最长公共前缀仅 **44,268 / 1,348 / 50 字符**；对房间/消息/actor/agent 形态 ID、长 hex 与 `/tmp` runtime 路径做仅用于比较的归一后，10 题分别只剩 1 个唯一 section 哈希。这支持“大量内容稳定、少量动态 ID/路径污染前部或中部”的谨慎解释，不支持声称完整系统提示跨 Room 逐字相同。
  4. **产品机制为何会随工具轮次增长。** full/compact/minimal 按 context window 分档，262,144 应选 full，见 `apps/node-services/src/agent/prompt/instruction-tier.ts:L1-L25@f314461d`。Room Meta 将稳定规则放 `static`，身份/当前 Room/协作与权限放 `dynamic`，见 `apps/node-services/src/agent/prompt/meta-instructions.ts:L377-L403@f314461d`；static/dynamic 的边界与缓存目的见 `apps/node-services/src/agent/prompt/prefix-boundary.ts:L1-L12@f314461d`。Daemon 在边界插入静态 guides 并拼接 system prompt，见 `apps/computer/local-daemon/internal/linger/context/resolver.go:L115-L165@f314461d` 与 `apps/computer/local-daemon/internal/linger/context/resolver.go:L652-L668@f314461d`。每次工具调用后，assistant/toolResult 成为后续会话历史，下一次请求必须重放这些消息；本批 input 每轮只增 57–194，与短命令输出、assistant 调用参数和结果进入历史相符。这里对“具体由哪些字节构成增量”是机制解释，不是逐 token 归因。
  5. **记忆与技能注入的位置。** Agent Memory 摘要不在 developer instructions，而在新 session 或压缩后首条输入附加的隐藏 `<agent_memory>`，见 `apps/node-services/src/agent/agent-features/agent-memory/feature.ts:L40-L47@f314461d`、`apps/node-services/src/agent/agent-features/agent-memory/feature.ts:L97-L114@f314461d`；摘要与 `MEMORY.md` 分开，后者按需读取，见 `apps/node-services/src/agent/agent-features/agent-memory/projection.ts:L16-L38@f314461d`。摘要输出上限是 **8,000 bytes**（不是字符），见 `apps/node-services/src/agent/agent-features/agent-memory/coordinator.ts:L1464-L1471@f314461d` 与 `apps/node-services/src/agent/agent-features/agent-memory/coordinator.ts:L1501-L1509@f314461d`。AnotherMe 的完整 `memory.md` 可进入指令，minimal 档才截到 1,400-byte slice/2,048-byte inline 阈值，见 `apps/node-services/src/agent/agent-features/user-memory/feature.ts:L8-L9@f314461d`、`apps/node-services/src/agent/agent-features/user-memory/feature.ts:L105-L128@f314461d`。本批是同一 Harness Agent，不是记忆 A/B 的两个 Agent；10 个 session 的 user/message/system sections 均未检出 `<agent_memory>`、`<user-memory>` 或 `<summary>`，故本批增长不能归因于实际发生的记忆全文注入。技能索引在 system sections 中；AlterEgo 的指定技能提醒位于动态 tail，见 `apps/node-services/src/agent/prompt/environment-knowledge.ts:L140-L176@f314461d`。只有 ≤32K context 才使用 Pi 的紧凑技能索引，其上限 1,500 bytes/375 tokens，见 `apps/computer/local-daemon/internal/provider/native/pi_skills.go:L16-L55@f314461d`、`apps/computer/local-daemon/internal/provider/native/pi_skills.go:L26-L39@f314461d`；本批 262K 不触发该裁剪。
  6. **压缩/裁剪没有被本批触发。** 262K 下动态阈值为 reserve 16,384、keep-recent 20,000（公式先取 context/4 与 context/8，再 clamp），见 `apps/computer/local-daemon/internal/provider/native/pi_compaction_settings.go:L20-L30@f314461d`、`apps/computer/local-daemon/internal/provider/native/pi_compaction_settings.go:L47-L61@f314461d`；Pi model session 另有 150,000 且不超过窗口 75% 的退休阈值，见 `apps/computer/local-daemon/internal/provider/native/pi_model_session.go:L104-L109@f314461d`、`apps/computer/local-daemon/internal/provider/native/pi_model_session.go:L162-L170@f314461d`。这些是长上下文保护机制，不能据 10 个短任务声称已验证其实际压缩效果。
  7. **缓存证据分两层。** Pi/Daemon 的 34 条 `pi.turn.kv_cache` 均为 `cache_read_tokens=0`、`cache_write_tokens=0`、`kv_hit_ratio=0`，`prompt_tokens=input`。代码说明 Pi 的 `input` 是减去 cacheRead/cacheWrite 后的未缓存输入，完整 prompt 应为 `input+cacheRead+cacheWrite`，见 `apps/computer/local-daemon/internal/provider/native/pi_kv_telemetry.go:L272-L281@f314461d`；但同一文件也明确在 Pi 因上游省略 `cached_tokens` 而报 0 时，会尝试采用扩展的 `timings.cache_n` 回退，见 `apps/computer/local-daemon/internal/provider/native/pi_kv_telemetry.go:L245-L257@f314461d`。本次没有非零回退。与此同时，SGLang `disable_radix_cache=false`、`enable_cache_report=false`、page size 64、chunked prefill 8,192，版本为 `1.0.1.dev1949+g349b33f8e`。第一次全局快照：`cache_hit_rate≈0.141671`，prompt histogram sum 23,168,316、uncached sum 1,860,540、device cached total 21,307,776，后两者相加恰为 23,168,316；分析期间的第二次快照随其他流量变为 gauge≈0.924246、prompt sum 23,837,863、uncached 1,962,663、cached 21,875,200，同样闭合。`cached_tokens_total` 的 HELP 为按 device/host/storage 来源统计的 cached prompt tokens；`cache_hit_rate` 是全局 gauge。**这些计数覆盖服务启动以来的全部模型流量，远大于本批 496,883，且采样间仍在变化，不能按时间或比例分摊给本批。**
- Test: 只读 Python 解析：逐行读取 `/tmp/harness-eval/results.jsonl`，仅打开每行 `session_files` 点名的 Pi JSONL；抽取 assistant usage 的 `input/output/reasoning/cacheRead/cacheWrite/totalTokens` 与事件行号，不保留正文、参数或路径。对每题断言 `sum(call.input)==run.usage.input`、`sum(call.output)==run.usage.output`、`last==final call`，10/10 通过；再汇总首末、相邻差分、工具与 compaction。独立读取 10 个对应 runner-diagnostics 的 KV 事件核对 34/34 个零值。对 system sections 只保留长度/哈希和归一化比较。SGLang 指标为运行后只读 GET，非受控缓存实验；未发送新的模型请求，未访问 DB，未获取逐请求响应头，也未取得本批开始前的指标基线。逐轮原始脱敏值和全部限制见 `research/evidence/harness-live-2026-12/orca/context-usage.json`。
- Run: 数据对应 `research/13_harness_live_eval.md:L26-L45` 的 2026-12-16/17 本地 SGLang `qwen4-35ba3b`、Pi 1.5.2、`main@f314461d` 十题。`/tmp/harness-eval/results.jsonl` 第 1–10 行均 succeeded；t10 的 `check_ok=false`，但 `research/13_harness_live_eval.md:L43-L43` 记录人工复核为 PASS，故仍按“10 个已完成 Run”纳入，且不把它描述成自动校验全绿。本次分析发生在这些 Run 之后，SGLang 全局指标可能包含 memory A/B、路由或其他后续请求；没有把后续任务混入逐题统计。
- Counter-evidence: ① 最直接的反证是 SGLang 全局 cached tokens 大量非零且 radix cache 未禁用，因此“本地前缀缓存完全无效/未开启”不成立；能成立的只是“Pi/Daemon 对这 34 次调用未报告有效 cacheRead”。② 跨题 system sections 的原始 ID/路径不同，不能把“静态前缀”夸大为完整 prompt 恒定。③ 每轮 input 增幅很小，且没有 compaction；不能用本批证明长工具输出会导致上下文失控，也不能验证压缩收益。④ 全局 gauge 从 0.1417 到 0.9242 的变化说明它不是稳定的本题命中率；直方图总量与 cached/uncached 闭合只证明全局记账一致，不证明逐请求字段已透传。⑤ 云端是否报告 cache_read、是否自动前缀缓存、缓存写入/读取价格与最小可缓存块均 **NOT_MEASURED**；本地 `cost=0` 是模型配置，不是云端费用证据。
- Confidence: **高**（34 个原始 Pi usage 与 10 个 Run 累计逐条对账、引用可读）；**中**（工具历史是 input 增长主因的机制解释，未做逐 token 差分归因）；**低/不可归因**（本批 SGLang 服务端真实命中率与云端成本）。没有缺失的 Pi `input/output/cacheRead/cacheWrite/reasoning` 字段；但“每请求 SGLang cached tokens”“本批前后指标差分”“云端 cache 行为”均为 NOT_MEASURED，不以 0 或全局比例代填。
- Status: PARTIAL（10 题逐轮用量已核实；服务端逐请求缓存归因与云端成本未测）
- Implication: 短任务优化应优先减少模型往返/重复工具结果重放与每次附带的庞大技能/指令面，而不是只盯着末次约 1.45 万 input；评估云端成本必须使用逐请求或同批前后差分的 `uncached input + cache_read + cache_write + output`，并按供应商规则计费。下一步应固定请求序列，在受控无其他流量条件下采集 SGLang 本批前后 counter、逐请求 `cached_tokens`/响应 usage 与云端同题对照，验证静态边界实际命中率；在此之前，`research/13_harness_live_eval.md:L124-L131` 的“本地未体现缓存收益、建议后续测量”应细化为“Pi 未报告收益，服务端全局存在缓存活动但不可归因”，不能写成“SGLang 前缀缓存无效”或“云端也不会命中”。

### E-084 Post-write crash side effects @f314461d
<!-- orca:task=t002 attempt=1 sha256=ff8417cd75290394e50bc5a23d3dbaccc25d98f3156f8337351ba58b57ac392b -->

- Claim: 在 1 次有效注入中，shell 已向独立计数文件追加恰好 1 行、命令尚在 `sleep`、Room 回复尚未发出时 SIGKILL Daemon，随后以同一二进制/配置/环境重启；原 Local Run 终态为 `failed / interrupted`、`attempt_count=1`，没有自动重跑，文件始终为 1 行、同一 run marker 仅出现 1 次，也没有第二次 bash 调用。随后在同 Room 发送新恢复消息，由新的 Local Run 成功回复。结论仅限“本路径未观察到自动重放或重复副作用”；shell 追加不是带 operation-id 的业务/外部 API 写，不能据此推断 TeamHub `message commit`、其他 TeamHub 写操作或外部 API 在“服务端已成功、响应丢失”时也不会重复。
- Source-type: RUN（真实 TeamHub → Agent Service :4319 → Local Daemon → Pi/bash；DB Run 只读查询、Room 消息与 Pi JSONL 交叉核对；辅助静态代码核对）。
- Evidence: 原始含内部 Room/Run/session 标识的状态仅存本机 `/tmp/harness-eval/orca-t002-a1-state.json`（0600，不提交）；脱敏采集器为 `research/evidence/harness-live-2026-12/orca/postwrite-crash-probe.py`，Daemon 原始日志沿用 `/tmp/harness-daemon.log`。Pi transcript 仅见 1 个包含计数文件、sentinel 与 `sleep 120` 的 bash `toolCall`，无对应 `toolResult`、无 assistant 文本；Room 中无 Agent 消息。CLI 对普通写默认每次生成新 UUID，只有显式传入同一 `--operation-id` 才供未知结果重试复用：`apps/teamhub-cli/src/cli.ts:L341-L346@f314461d`。该 ID 会转为 invocation hash 并进入业务请求：`apps/teamhub-cli/src/business-routes.ts:L51-L55@f314461d`、`apps/teamhub-cli/src/business-routes.ts:L145-L146@f314461d`；消息提交还同时发送 `x-teamhub-operation-id`：`apps/teamhub-cli/src/message-send-executor.ts:L441-L470@f314461d`。TeamHub 消息写在事务内查找并保存 invocation 重放记录：`apps/teamhub/internal/agentsendmessage/service.go:L188-L202@f314461d`、`apps/teamhub/internal/agentsendmessage/service.go:L303-L316@f314461d`。Daemon 的 Operation ledger 只对同一 `operation_id` 的重试/重连回放已接收事件或终态，并非重新执行 Provider 工具：`apps/computer/local-daemon/internal/daemon/operation_start.go:L33-L53@f314461d`、`apps/computer/local-daemon/internal/daemon/operation_ledger.go:L255-L286@f314461d`。
- Test: 复用既有 owner cookies、Harness Runner Agent 和 `/tmp/harness-eval/driver.py`，未重建环境。新建本任务专属 Room，发送唯一 marker；执行的脱敏命令形态为 `printf '%s\n' '<unique-run-id>' >> /tmp/harness-eval/f2-write/k.log; : > /tmp/harness-eval/f2-write/a1.sentinel; exec sleep 120`。轮询到 sentinel 后立即对原 Daemon PID 发 SIGKILL（仅该 PID，不杀进程组、不动 Agent/TeamHub/PostgreSQL），约 1 秒后确认文件为 1 行，再按原 argv、环境、cwd 以独立新会话重启 Daemon。持续轮询 Run 状态，并在终态后继续观察约 25 秒；最终再核对文件、Room 消息、同 Context 的 Run 列表及 Pi transcript。恢复阶段在同 Room 要求只回复固定 `F2-RECOVERED`，不做探索性命令。Run 状态仅通过既有 driver 的 `SELECT` 查询，未执行 DB 更新、迁移、容器重启或共享进程停止。
- Run: 仅注入 1 次，未发生“回复已发出”的未命中，因此没有使用第 2 次额度。注入前 `k.log` 为 0 行；SIGKILL 前为 1 行，观察结束及恢复消息后仍为 1 行，唯一 marker 计数为 1。原 Run 从创建到终态约 5.31 秒，`attempt_count=1`、`failure=interrupted`、`error=process_interrupted`；同 Context 自注入起只有该失败 Run 与恢复产生的新 Run，二者均为 attempt 1，没有 queued→running 的第二次 claim。原 Room 在 kill 前及观察期均无 Agent 消息；恢复 Run `succeeded`，收到 `F2-RECOVERED`。重启后的 Daemon 存活，实验结束时未再重启其他服务。
- Counter-evidence: 这是 n=1、单一模型、单一路径的活性观察，不是崩溃注入分布或并发测试。SIGKILL 的是 Daemon，Agent Service 与 PostgreSQL 均存活；`process_interrupted` 可由 Runner 连接断开/Operation 中断路径产生，因此本实验没有验证“Agent Service 自身崩溃后新 epoch 接管”或所有重启时序。代码显示 Agent Service 新 epoch 会把旧 epoch 的运行中 Run 终止为 interrupted，而 queued Run 的新 claim 才递增 attempt：`apps/teamhub/internal/agentruntimestate/epoch.go:L20-L29@f314461d`、`apps/teamhub/internal/agentruntimestate/epoch.go:L51-L60@f314461d`、`apps/teamhub/internal/store/queries/agent_runtime_state.sql:L1005-L1027@f314461d`；优雅重启的 requeue 逻辑也不能套用于本次 SIGKILL：`apps/node-services/src/agent/executor/run-loop.ts:L2139-L2162@f314461d`。本实验在 shell 命令仍阻塞时杀 Daemon，未覆盖 `teamhub message commit` 已在服务端提交、HTTP 响应或工具结果丢失后模型/CLI 自动重试的窗口；普通 shell `printf >>` 不读取 CLI operation ID，也没有任何本地 journal 能凭唯一 marker 去重。未观察到第二次调用不等于外部副作用具备 exactly-once 保证。
- Confidence: High（对本次命中窗口、行数、Run 终态/attempt、transcript 与恢复结果）；Medium（对同类 Daemon 崩溃通常不会自动重放该未完成 Run 的机制解释）；Low（向其他模型、其他工具、TeamHub 业务写或外部 API 的外推）。
- Status: VERIFIED（本路径 1 次有效注入；不可外推到业务写/外部 API）
- Implication: 后续若要验证“成功写 + 回复丢失”的重复风险，应直接让模型执行一次带已知 `--operation-id` 的 TeamHub 写或可控外部 API 写，并在服务端确认提交后分别制造响应丢失、Daemon kill、Agent 重试与显式同 ID 重试；同时核对 command replay 记录和外部系统计数。不能用 shell 文件追加的 1 行结果证明消息或外部 API 幂等，也不能把 CLI 的 operation-id 保护说成覆盖任意 bash/本地文件工具。

### E-085 pstack 范式反思与 oss-recon-kit v0.4 增强 @deffcac
- Claim: Lauren Tan 的 pstack 值得吸收的是“显式退出谓词、决策轨迹、同题 Arena、对抗 Interrogate、数字审计、重复错误机械化”的 Agent 自治范式，而不是整体迁移其面向代码 PR/CI/云端 worker 的技能包。已将这些原则翻译为 oss-recon-kit v0.4：Orca 增加 exit criteria/gate、`decisions.tsv`、arena/review panel、严格草稿 lint、measurement checklist 和 retro 机械化表；自测覆盖 panel、lint、decision、gate、事件唤醒与幂等合并。pstack 的多模型竞赛、自动代码修改和“不打断用户”边界不能直接套用到公开 OSS 尽调；同模型多 arm 只能降低轨迹随机性，不能消除共同模型偏见。
- Source-type: WEB + CODE + RUN（直接核对上游 GitHub 原文与本机实现/自测；二手文章仅用于发现）。
- Evidence: 反思全文见 `research/14_pstack_reflection.md`。上游一手来源：`https://github.com/cursor/plugins/tree/37a77f767cd0a409a746e00bff005f6a9166d218/pstack`，其中 `poteto-mode/playbooks/autonomous-run.md`、`swarm/SKILL.md`、`arena/SKILL.md`、`interrogate/SKILL.md`、`correct/SKILL.md`、`benchmark-checklist/SKILL.md`、`show-me-your-work/SKILL.md`；`pstack/LICENSE` 为 MIT、Copyright (c) 2026 Lauren Tan。本地实现：草稿 lint、secret 模式与 TSV 追加位于 `oss-recon-kit/scripts/orca.py:L108-L136@deffcac`；`decide`、`panel`、`gate` 命令位于 `oss-recon-kit/scripts/orca.py:L871-L1008@deffcac`；研究版 Arena/Swarm/Interrogate 流程位于 `oss-recon-kit/workflows/panel.md:L1-L84@deffcac`；测量审计清单位于 `oss-recon-kit/templates/measurement_checklist.md:L1-L51@deffcac`；重复错误机械化复盘表位于 `oss-recon-kit/templates/retro.md:L26-L35@deffcac`；Orca 操作契约更新位于 `oss-recon-kit/.trae/skills/orca-loop/SKILL.md:L21-L32@deffcac`、`oss-recon-kit/.trae/skills/orca-loop/SKILL.md:L94-L124@deffcac`、`oss-recon-kit/.trae/skills/orca-loop/SKILL.md:L149-L154@deffcac`。
- Test: `python3 -m py_compile oss-recon-kit/scripts/orca.py` 通过；临时集成测试 `/tmp/test_orca_v2.py` 输出 `PASS v2 panel/lint/decisions/gate/merge`、`PASS gate blocks unfinished queue`、`PASS event wake`、`ALL V2 TESTS PASSED`。测试构造 3 个 arena arm + 1 个 review arm，验证 4 个 E 编号唯一、重复 merge 幂等、粗体字段和非法 Status 被拒、gate 在队列未清空时返回 2、FIFO wait 能被新任务唤醒。该测试是脚本状态机测试，不是 Panel 提高研究质量的有效性实验。
- Run: 2026-12-19 在 linux 本机执行；上游仓库通过 sparse clone 拉取到 `/tmp/pstack-upstream-20261219`，HEAD `37a77f767cd0a409a746e00bff005f6a9166d218`（2026-12-18T16:03:45-08:00）。本机 kit 变更提交为 `deffcac`，并同步根级 `scripts/`、`workflows/`、`templates/`、`.trae/` 安装副本与 `oss-recon-kit.zip`。未运行 pstack 原始技能，也未把其代码复制进 kit。
- Counter-evidence: ① pstack 是代码交付系统，核心奖励是可运行验证、PR、CI 和自动修复；研究尽调的产物正确性更多依赖来源分级、证据行号、反例和人工综合，不能因引入 Arena/gate 就声称结论更真。② 本轮 Panel 只做了机制实现和合成草稿测试，尚未用真实争议问题跑同题 arm，因此“Panel 提高路由根因分析质量”仍是假设。③ 决策 TSV 由协调者自报，可能漏记或事后合理化；需要未来对照原始事件/transcript 审计。④ 上游在 pi.dev 包页固定到 `93b00b89...`，而 GitHub main 已到 `37a77f7...`；本文结论基于后者原文，版本差异未逐文件 diff。⑤ 二手综述（pi.dev、Barnaby Robson、CloudSail）含解释和数字，未作为关键证据；若未来引用其性能/采用率主张需另行核实。
- Confidence: High（上游文件、许可证、本地代码和自测均直接核对）；Medium（范式映射与 kit 设计适配的合理性，来自本轮 Orca 实战教训但缺长期使用样本）；Low（Panel/Arena 对研究结论质量的因果增益）。
- Status: VERIFIED（“已实现并通过状态机自测”和“上游方法确实存在”）；PARTIAL（方法在真实研究 loop 中的效果与跨模型价值）。
- Implication: 下一轮不要继续扩展更多 Orca 原语；应拿 E-081 的路由分歧做一次真实 Panel，并把测量清单用于 token/缓存统计自动化。若同一类草稿/口径错误再次出现，优先加 lint/回归坏例而非增加文档提醒。只有接入第二模型或云端模型后，才称跨模型对抗审查；同模型 panel 必须标注为独立候选/审查。
