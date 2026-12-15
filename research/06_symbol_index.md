# 06 Symbol Index + 影响面表 @045725d4（Day2-3 D3-2）

方法注记：无代码图谱 MCP（退化记录见 06_graph_queries.md 头部），符号索引来自本会话（含子代理）实读行号；影响面=静态 import 反查（go list / python import 图 / rg）+ 测试文件 grep。仅收录尽调关键枢纽，非全量索引。

## 1. 关键符号索引

### Runner Gateway 连接层（node-services 侧）

| 符号                                        | 位置                                                                                 | 角色                                                       |
| ------------------------------------------- | ------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| class RunnerConnections                     | apps/node-services/src/agent/runner-gateway/runner-connections.ts:L69                | 连接注册表/心跳/epoch 持有者                               |
| acceptOutdatedComputer                      | 同文件:L223                                                                          | 旧版本特判：只回 target_release                            |
| #acceptConnectionInternal                   | 同文件:L261                                                                          | hello 准入主流程（版本闸/身份 HMAC/单 owner/TeamHub 注册） |
| #replaceConnection                          | 同文件:L400-L449                                                                     | epoch 递增、旧连接 1012 替换                               |
| #welcome                                    | 同文件:L452-L463                                                                     | 下发 reconcile_operation_ids                               |
| isServingConnection                         | 同文件:L1168                                                                         | 在线判定                                                   |
| nextConnectionEpoch                         | 同文件:L1258 附近                                                                    | epoch 耗尽防护                                             |
| createRunnerGatewayWebSocket                | apps/node-services/src/agent/runner-gateway/runner-gateway-websocket.ts:L95-L174     | 升级鉴权+会话装配（凭证升级时校验一次）                    |
| RunnerOperation.#lastSequence / ingest 去重 | apps/node-services/src/agent/runner-gateway/runner-operation.ts:L271,L876-L944       | seq 幂等消费/ack                                           |
| LocalMcpRelay.register/revoke/rebind        | apps/node-services/src/agent/runner-gateway/local-mcp-relay.ts:L164,L229,L243        | relay authority 生命周期                                   |
| authorizeLocalMcpRelay                      | apps/node-services/src/agent/runner-gateway/runner-operation-preparation.ts:L48-L106 | relay 动态授权（等 accepted 帧+递归重验）                  |

### Computer Daemon 侧

| 符号                                     | 位置                                                                | 角色                                              |
| ---------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------- |
| GatewayControlPlane.Connect              | apps/computer/local-daemon/internal/linger/transport/gateway.go:L51 | 出站拨号+错误分类                                 |
| MaxFrameBytes=4MiB / ping 10s / read 30s | 同文件:L28-L35                                                      | 帧限额与半开判定                                  |
| interface OperationLedgerStore           | apps/computer/local-daemon/internal/daemon/operation_ledger.go:L23  | 账本契约（含 Replay/Acknowledge/Interrupt）       |
| MemoryLedger（唯一生产实现）             | 同文件:L167,L726                                                    | 进程内存账本；预算 L51-L56；24h terminal 保留 L62 |
| MemoryLedger.Replay                      | 同文件:L377                                                         | 按名单取未 ack 事件                               |
| Daemon.activateStreamAndReplay           | apps/computer/local-daemon/internal/daemon/connection.go:L666       | 重连激活+定向重放                                 |
| ledger.Acknowledge 调用点                | 同文件:L316                                                         | through_seq 收缩账本                              |

### TeamHub 侧枢纽

| 符号                                                  | 位置                                                          | 角色                                       |
| ----------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------ |
| internal/store（包）                                  | apps/teamhub/internal/store/                                  | sqlc 生成层，全仓最大 Go 扇入（41 包）     |
| idempotency.Key / Lock/Lookup / Save/Reserve/Complete | apps/teamhub/internal/idempotency/idempotency.go:L27,L88,L155 | scope/operation/key 幂等+结果重放          |
| document_bodies 触发器/序列                           | apps/teamhub/migrations/00852_baseline.sql:L1068-L1070        | document_event_sequences 自增（DB 侧权威） |

### Document Runtime 侧

| 符号                       | 位置                                                                   | 角色                            |
| -------------------------- | ---------------------------------------------------------------------- | ------------------------------- |
| bodies.ts（唯一开库模块）  | apps/node-services/src/document/bodies.ts:L110,L388                    | 单条 CAS UPDATE document_bodies |
| database-boundary 守卫测试 | apps/node-services/tests/document/database-boundary.test.ts            | 机器强制开库面                  |
| 契约负断言                 | contracts/tests/internal-document-contracts.contract.test.ts:L198-L212 | 锁定"无跨进程状态面"设计        |

### Web 数据层

| 符号            | 位置                                                           | 角色                                                           |
| --------------- | -------------------------------------------------------------- | -------------------------------------------------------------- |
| room-queries.ts | apps/web/src/features/rooms/room-queries.ts（833 行，57 入边） | TanStack Query 枢纽（细目见 trace_room_queries_data_layer.md） |

## 2. 影响面表

### 表 A：改 `apps/teamhub/internal/store`（或其所依 schema/migration）

- **直接影响**：41 个 Go 包（account…workitem 全业务域，完整名单见 Shell 实跑：cmd/proactive-event + internal/{account,agentauth,agentconnectedapps,agentcreationapproval,agentdirectmessage,agentmessages,agentregistry,agentroomhandoff,agentruntimestate,agentsendmessage,app,collaboration,document,documenttext,externalsource,idempotency,mailcanvas,mcpcontext,messagecreation,messagereaction,permissionreview,personalinsight,personalprofile,proactive,realtime,reminder,retention,roomattention,roomcreation,roomevent,taskdelegation,taskexecution,tenantmembership,typedcard,voice,voicekey,voicelive,voicemedia,websearch,workitem}）。
- **间接影响**：node-services document 角色（直写同库 document_bodies 行，E-031）；web/CLI 仅经 API 不感知。
- **测试兜底**：internal/store 自身无单测（sqlc 生成，E-011）；行为靠 `make -C apps/teamhub test`（各域单测）+ tests/integration（需 Docker/PG，CI 不跑，E-033）。
- **变更半径评级**：**极高**——任何列/约束变更需同步 goose migration、sqlc 查询、document_bodies 触发器（Runtime 侧 bodies.ts 的 SET 列名硬耦合）。

### 表 B：改 `contracts/runner-gateway/envelope.schema.json`

- **直接影响**：重新生成 contracts-go/runnergateway（Daemon 6 包 import：cmd/linger-computer-daemon, internal/{daemon,protocol,localmodels,linger/localskills,linger/transport}）+ TS generated/runner-gateway（node-services 31 个源文件 import，其中 runner-gateway 目录 28 个）。
- **断连风险**：Daemon 严格解码、未知帧/字段即关连接（apps/computer/AGENTS.md）→ 必须走 `runner.welcome.service_features` 特性闸 + Computer 版本下限，历史已积累 20+ 个 FIRST\_\* 闸（agent/AGENTS.md）。
- **测试兜底**：wire 契约测试双侧——apps/computer/local-daemon/internal/linger/transport/runner_wire_contract_test.go、apps/computer/tests/runner-wire-contract.test.ts、node-services tests/agent/runner-gateway/\*（29 个测试文件引用生成类型）；`pnpm contracts:verify`。
- **变更半径评级**：**高且跨进程**——单文件 21 次提交（E-015）即其热度证明；混版本组合仅靠每日 canary（E-033）+真进程测试覆盖。

### 表 C：改 `apps/web/src/features/rooms/room-queries.ts`

- **直接影响**：import 口径 98 文件（剔除 test 后 74，E-035；D2-1 静态图 57 为 @ 别名未解的下界），跨 rooms/auth/local-computer/wiki/library/search/work-items/settings/app 九域，含 app/router.tsx 反向依赖；属 web rooms 最大循环群（composer hooks 18-file SCC）成员。
- **隐式契约风险**：消费方以数组下标魔数匹配 query key（E-036），key 布局变更无编译期/测试期防线。
- **测试兜底**：room-queries.test.ts 14 用例（fail-closed/水位/分页强断言，并发合并弱，E-037）；`pnpm --filter @linger/web test`（jsdom；E-027 全局污染教训）。
- **变更半径评级**：**前端最高**——query key/返回类型改动波及聊天、成员、文档、work-item 面板多特性；详见 trace_room_queries_data_layer.md。
