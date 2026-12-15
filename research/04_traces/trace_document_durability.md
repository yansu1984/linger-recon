# Trace: Room 文档协作编辑持久化与恢复 | 类型: 最复杂（CRDT 双主边界） @045725d4

入口: apps/node-services/src/document/realtime.ts:65-112（Hocuspocus WS :4321）

| #   | 步骤     | 位置 path:line                                           | 输入→输出                                                                                 | 状态写入                    | 错误处理                                                                  |
| --- | -------- | -------------------------------------------------------- | ----------------------------------------------------------------------------------------- | --------------------------- | ------------------------------------------------------------------------- |
| 1   | 连接准入 | realtime.ts:155-188                                      | onConnect 限流/payload 上限→onAuthenticate                                                | —                           | 拒绝连接                                                                  |
| 2   | 会话建立 | realtime-session.ts:52-118                               | 校验 TeamHub 签名的 connection token→加载 body→权限+Yjs state vector 校验                 | durable state 注册          | token 失效→断开                                                           |
| 3   | 变更准入 | realtime-durability.ts:211-284                           | reserveMutation 记录未应用 update；assertWritable 限 backlog                              | 内存 durable queue          | 重复未应用→DurabilityError                                                |
| 4   | 批量合并 | realtime-durability-batches.ts:36-85                     | 多 mutation→immutable batch（baseSeq、state、hash、references、editorIds、historyPoints） | batch 记录                  | —                                                                         |
| 5   | 落库     | bodies.ts:207-290                                        | UPDATE document_bodies（TeamHub 库）→saved/stale/rejected                                 | document_bodies 行          | stale→以 baseSeq CAS 拒绝                                                 |
| 6   | 持久 ACK | realtime.ts:65-112                                       | onCommitted→向连接客户端发 durable ACK→应用到 resident Y.Doc                              | local-pending→durable-saved | settle 等待在途 batch 或证明 base stale（realtime-durability.ts:299-330） |
| 7   | 离线恢复 | apps/web/e2e/room-document-collaboration.spec.ts:159-218 | 关页重开→IndexedDB 本地态与服务器态按 state vector 重水合                                 | 浏览器 IndexedDB            | 本地未保存编辑不污染恢复态（e2e 断言）                                    |

## 必答

- **状态归属**: 权威=TeamHub PostgreSQL `document_bodies` 行；Document Runtime 持 resident Y.Doc 热副本（无自有库）；浏览器 IndexedDB 为离线副本。三方以 Yjs state vector/hash 对齐。
- **上下文丢失点**: 客户端与 Runtime 之间断连（batch 未 ACK）→重连按 state vector 补齐；Runtime 崩溃→从 document_bodies 重载，未落库 batch 丢失但客户端本地仍 pending，重连重发。
- **审批点**: 无人类审批；准入=connection token（TeamHub 签发，document-connection-token HKDF 派生族）+ 权限校验。
- **失败恢复**: recovery-budget 语义（realtime-recovery-budget.ts）限定恢复工作量；admission（realtime-admission.ts）限载；preflight（realtime-preflight.ts）写前探测。
- **幂等/回滚**: batch 带 baseSeq 的 CAS——同 batch 重放被 stale 拒绝而非双写；已提交不回滚（append 语义）。
- **审计**: 保存结果状态（saved/stale/rejected）+ failure-evidence.ts 留证。
- **相关测试**: e2e 双客户端 local-pending→durable-saved + Runtime 重启离线恢复（spec:242,333 区域）；node-services document 单测；integration document_comment_live_test.go:91（真 Agent Service）。
- **反例/脆弱点**: ① **跨服务共享数据库**：Document Runtime 直接 UPDATE TeamHub 的 document_bodies——绕过 TeamHub API，schema 演进成为隐式耦合（Q5）；② 双 Runtime 同文档并发写时 CAS 全赖 baseSeq，若 token 校验允许两会话则存在活锁/拒绝风暴风险（UNVERIFIED：admission 是否单主）；③ durable ACK 依赖 onCommitted 单点广播，部分连接漏 ACK 的客户端行为未见测试（UNVERIFIED）。
