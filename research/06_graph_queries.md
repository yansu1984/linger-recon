# 06 Graph Queries — 技术问题逐条查询与源码复核 @045725d4（Day2-3 D2-2/D2-3）

## D2-2 退化记录（Codebase Memory MCP 未启用）

- `mcp/mcp.json.example` 为占位符（启动命令与包名均为 `<按官方 README 填写>`）；当前会话 ToolSearch 未发现任何 codebase-memory/代码图谱 MCP 工具；github.com 网络被沙箱阻断，无法按 README 安装。
- **退化方案**（skill 明示允许）：rg 精确检索 + D2-1 静态 import 图/`go list` 结果 + 子代理分段源码实读。所有进入 EVIDENCE_LOG 的结论均带实读行号。
- 影响：无法做函数级 callers/callees 图查询，调用链以"入口→grep 符号→实读"人工重建；影响面表（06_symbol_index.md）以**文件级扇入**为粒度。

## Q5 [H] Document Runtime 为何直写 TeamHub 库 document_bodies？双写一致性边界？

- 查询：`rg "document_bodies" apps/node-services/src/document apps/teamhub/migrations contracts/tests`；实读 `apps/node-services/src/document/AGENTS.md`、`contracts/tests/internal-document-contracts.contract.test.ts`。
- 结果：这是**被契约测试锁定的有意设计**。契约测试 L198-L212 断言 node-services-internal 组件中**不存在** `AppendDocumentUpdateBatchRequest`/`DocumentStateBundle`/`OpenDocumentSessionRequest` 等 9 个 schema，注释明言："The Runtime loads and saves document_bodies itself, so no state load, reference check or append crosses a process boundary"（L198-L199）。
- 源码复核（一致性边界，document/AGENTS.md:L8-L23, L62-L70）：
  - 所有权：TeamHub 拥有 migrations、建 Document 时插入行、History point 时清 editors；Runtime 的语句**只 UPDATE document_bodies**、只读 6 张白名单表；`bodies.ts` 是唯一开库模块，由 `apps/node-services/tests/document/database-boundary.test.ts`（存在，已确认）机器强制。
  - 级联写不经代码：`record_document_history_point` 与 `document_bodies` 触发器（TeamHub schema 内）负责写 document_revisions、投 River 作业（document_text.sync / document.comment_input）、发 wake——即**扇出逻辑归属 TeamHub 的 schema 而非 Runtime**。
  - 冲突处理：save=对 base sequence 的单条 CAS UPDATE；更新 0 行则读一次——更新 seq=stale base 重载合并，同 seq+1=回执丢失的自身重放（幂等成功），其余 `append_rejected`；TeamHub 服务端变更以 `server_operations`（保留最近 32 个 operation_id）去重实现重试幂等。
- 结论：**PARTIAL→VERIFIED（设计意图与边界均有代码/测试证据）**。不收回 TeamHub API 的原因是实时数据面每帧/每次保存的往返成本（推断，与根 AGENTS.md 热路径约束文化一致）；代价是 schema 演进耦合——document_bodies 列变更必须同时改 TeamHub migration 与 node-services bodies.ts，仅靠集成测试（room_document_realtime_test.go）兜底。→ E-031

## Q6 [H] 单进程 5 角色共享 :4319、document 独立 :4321 的拆分标准？

- （Day1 已答，见 E-027）拆分标准=**进程全局污染隔离**：document 角色安装 jsdom 全局并替换 Request/Response，故独占端口且跑独立 worker 线程（`apps/node-services/src/document/main.ts` 起 `worker.ts`，线程崩溃 1-60s 退避重建，进程不受连累——document/AGENTS.md:L34-L40 实读复核，比 E-027 更细）。故障隔离=线程级重建而非进程级。

## Q7 [H] local-mcp-relay 的租约/授权/取消模型与真实断连行为？

- 查询：子代理分段实读 `apps/node-services/src/agent/runner-gateway/local-mcp-relay.ts`、`runner-operation-preparation.ts` + 两个失败测试文件；主会话复核 L164-L270、L297-L426、L48-L106。
- 结果（租约/授权/取消三模型）：
  - **租约**：无独立租约对象，authority 生命周期=Run：`register()` 为每个 MCP server 生成 relayId(UUID)+token(32B random，仅存 hash)+expires_at，同一 run 重复 register 先 revoke 再挂新（local-mcp-relay.ts:L164-L227）；`revoke(run)` 删除 authority 并 `controller.abort()` 全部在途请求（L229-L241）；`rebind()` 在 Run 身份迁移时原样搬移 authority（L243-L260）——**relay 授权跟着 execution lease 走，lease 失效即 revoke**。
  - **授权**：每请求四道：bearer token 比对 hash（L297-L300）→ 必带 `x-linger-operation-id`+`x-linger-execution-lease-id` 头（L301-L305）→ 双层并发闸（per-operation + 全局，超限 429，L341-L350）→ `authorizeLocalMcpRelay()` 动态复核：operation 存在且非 terminal、run 身份/lease id/MCP descriptor 与 start 帧一致（runner-operation-preparation.ts:L61-L83）；operation 未 accepted 时仅 initialize/initialized/tools_list 且连接 epoch 精确匹配可放行，否则等 accepted 帧（≤10s）后**递归重验**（L84-L105）。
  - **取消**：`AbortSignal.any([request.signal, requestController.signal, timeout(min(10s, 剩余租期))])`（local-mcp-relay.ts:L373-L379；上游转发同构）；revoke/close 主动 abort。
  - **断连行为**：relay 是同步 HTTP 转发、无重放队列——runner WS 断开→run 终态化→revoke→在途请求 abort，客户端得到失败（测试断言取消记为 `outcome: "canceled", httpStatus: 499` 且不断开其他订阅，mcp-relay-http2.test.ts:L81-L109）。**MCP 调用结果不持久化于 relay 层**，重试责任在模型/Runtime 侧。
  - 测试敏感原因：断言依赖 HTTP/2 会话与 `AbortSignal.timeout(1_500)` 的时序（L230-L260），Node 22 与 26 的 HTTP/2 keepalive/流控行为差异即 E-008 失败簇根因候选。
- 结论：VERIFIED。设计自洽（无重放=把 exactly-once 留给上游 operation 事件层），但"断连即全失败"对长 tool call 不友好。→ E-028

## Q8 [M] Daemon 账本与 River 作业的 exactly-once/at-least-once 对齐？

- 查询：子代理读 daemon transport/ledger + TeamHub idempotency；主会话实读 `operation_ledger.go:L18-L63`、`connection.go:L316,L360,L644-L678`、`daemon.go:L472-L474`、`runner-operation.ts` seq 处理（grep 命中 L876-L944 逐行核对）。
- **重大发现（DOC-CODE MISMATCH）**：docs/architecture.md:L69-L70 声称 "event ledger SQLite; every event is saved before it is sent and replayed after a reconnect"——**代码是纯内存账本**：`MemoryLedger` 是 OperationLedgerStore 唯一生产实现（operation_ledger.go:L167, L726 编译期断言；L18-L22 注释明言 "lives in memory only… a Daemon restart loses it, and the restarted process reports such an Operation as interrupted"；daemon.go:L473 重申）。SQLite 只存身份/Context view/共享任务，不存事件。→ E-029 [REFUTES E-009]
- 真实语义链（at-least-once + 接收端幂等）：
  1. Daemon 侧：事件先入内存账本（未 ack 预算 16384 条/64MiB，operation_ledger.go:L51-L56），发送后等 `through_seq` ack（connection.go:L316 `ledger.Acknowledge`）；全 ack 的 terminal 保留 24h 使重复 start/input 返回已录结果（L60-L62）。
  2. 重连重放是**服务器驱动**：hello 后 gateway 下发 `reconcile_operation_ids`，Daemon 按名单 `Replay` 未 ack 事件（connection.go:L360, L644-L658）——不是盲目全量重发。
  3. Gateway 接收端按 seq 幂等：`seq <= lastSequence` → 直接 ack 不重应用；`seq != last+1` → "sequence contains a gap" 协议错误；重启 Daemon 的 terminal 在同 seq ack（runner-operation.ts:L876-L897, L941-L944）。
  4. 崩溃边界：Daemon 重启丢未 ack 事件 → 以 `Interrupt` 记 terminal"效果未知"，后续输入报 uncertain 而非假装恢复（operation_ledger.go:L30-L33）——**语义降级为 at-least-once + 显式未知态，不追求 exactly-once**。
  5. TeamHub 侧 HTTP 命令层：`internal/idempotency` Key{Scope,Operation,Key} + Lock/Lookup 校验 request hash + Save/Complete 结果重放（idempotency.go:L27-L38, L88-L115, L155-L203；integration idempotency_replay_test.go:L25-L40）；River 作业重试由同一记录兜底。
- 结论：VERIFIED。对齐方式=**分层各管一段**：帧层 seq 去重、命令层 idempotency 表、作业层 River 重试+记录重放；无跨层事务。文档宣称的 SQLite 持久账本不存在，是尽调要点的文档失信项。

## Q9 [M] LINGER_SECRET_SEED 有轮换机制吗？爆炸半径？

- 查询：`rg -i "rotat" apps/teamhub/internal/config apps/node-services/src/agent/config.ts docs/`；实读 service_credentials.go:L13-L58。
- 结果：无任何轮换代码路径。seed 在配置加载时一次性读取（service_credentials.go:L36），派生 7 类令牌；唯一的防护是**公开开发 seed 守卫**：seed 等于内置 developmentSecretSeed 且 WEB_PUBLIC_ORIGIN 非环回时直接启动失败（L57-L58，实读）。seed 更换=所有服务同时重启重派生（Go/TS 双侧同算法），在途 HMAC connection token / runner 注册签名立即失效——无过渡双读窗口。
- 结论：VERIFIED（延续 E-010）：**无轮换机制，无密钥过渡期支持**；爆炸半径=全链路伪造。企业化缺口坐实。→ E-032

## Q10 [M] workitem/platform/retention 无单测、CI 不跑重套件——回归风险谁承担？

- 查询：实读 `.github/workflows/ci.yml` 全文；Glob `.github/workflows/*`。
- 结果：这是**明文声明的策略而非疏漏**——ci.yml:L13-L16 注释："the heavier suites (node-services, voice-runtime, integration, containers and E2E) stay local: run `make check BASE=<target-ref>` … before you open a pull request"。CI 承担的部分：repository-gate（每 PR，L74-L88）+ 各 app fast check（路径过滤）+ computer-go 单测/Windows 子集（L237-L326）。补充兜底：codex/claude canary **每日定时**（codex-canary.yml:L9-L11 cron "0 1 \* \* \*"）但只测原生 Runtime 兼容性，不测业务逻辑；push 到 main 才跑全量 fast check（L8-L10 注释）。
- 结论：VERIFIED：回归风险由**开发者本地纪律 + PR 审查**承担，组织知情（策略写在 CI 头注释与根 AGENTS.md）；workitem 状态机行为唯一防线是需 Docker 的集成测试——小团队快迭代下可接受，外部贡献者流程是薄弱点（无 CI 重跑权限时行为回归不可见）。→ E-033

## 汇总

| 问题 | 结论                                             | 证据              |
| ---- | ------------------------------------------------ | ----------------- |
| Q5   | 有意设计，契约测试锁定；边界=单表 CAS+触发器扇出 | E-031             |
| Q6   | 拆分标准=jsdom 全局污染隔离（线程级重建）        | E-027（复核补细） |
| Q7   | 租约随 run、四道授权、abort 取消、断连无重放     | E-028             |
| Q8   | at-least-once+seq 去重；**文档谎称 SQLite 账本** | E-029, E-030      |
| Q9   | 无轮换、无过渡窗口，仅公开 seed 守卫             | E-032             |
| Q10  | 策略明文"重套件留本地"，风险=开发者纪律          | E-033             |

## D2-1/D2-2 新线复核（@5d3a4d33，2026-12-08 执行轮）

- **工具修复**：Day2 dependency-cruiser 只解析 37 模块的两重根因——(a) 生成的 `.dependency-cruiser.cjs` extensions 缺 .ts/.tsx；(b) dlx 环境自动拉 typescript 7.0.2 不满足 peer 范围（`>=2 <7 || >=7.1 <8`）致 TS 扩展整体禁用。钉 `typescript@5.8.3` 后全量解析：1997 模块/8672 边/0 unresolved（产物 research/05_graphs/cruise-newline.json，解析脚本 research/05_graphs/analyze_cruise.py）。
- **跨 app import**：apps/\* 间源码边=0；唯一越界=16 条静态资产引用（desktop→web 15 svg + desktop→installer 1 png）。E-053"新线无 eslint 拦截"的兑现风险暂未发生 → E-065。
- **循环普查**：25 SCC/159 文件——node-services 81（最大 61 文件环群，枢纽 catalog.generated.ts，实读为生成 hub 注册模式，传递耦合仍在）、web 53（composer 19 群/decision 13 群与 E-026 旧线口径一致）、desktop 7、local-installation 12、teamhub-cli 3、document-model 3；room-queries 扇入 88（E-026 的 57 下界经别名解析坐实）→ E-066。
- **对 E-026 的影响**：其 PARTIAL 的 @ 别名缺口在新线闭合；旧线数字不追溯修订。
- **定性补测**：`tsPreCompilationDeps:'specify'` 重跑区分类型边——61 环群为类型级环（contracts.ts 全 import type），运行时边仅 10 SCC/34 文件、最大 8 环，catalog hub 不入任何运行时环；危害=typecheck 波及面，非运行时初始化风险。
