# Trace: Room 消息 → Agent 回复 | 类型: 最常见（热路径） @045725d4

入口: apps/teamhub/internal/app/routes_public.go:111

| #   | 步骤               | 位置 path:line                                                                                            | 输入→输出                                                                   | 状态写入                                       | 错误处理                             |
| --- | ------------------ | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ---------------------------------------------- | ------------------------------------ |
| 1   | 人发 Room 消息     | apps/teamhub/internal/app/routes_public.go:108-112                                                        | POST /v0/rooms/:roomId/messages (session cookie)                            | —                                              | 401/403 session 中间件               |
| 2   | createMessage 处理 | apps/teamhub/internal/app/handlers_collaboration.go:187-253                                               | 校验幂等键→解码→归一化→collaboration.CreateMessage                          | idempotency record                             | 错误映射+提交计时                    |
| 3   | 核心创建流程       | apps/teamhub/internal/collaboration/messages.go:33-176                                                    | 锁→解析 mentions→缺失 Agent 原子准入→锁 runtime contexts→校验 skills→持久化 | messages 行、room_members、runtime_contexts 锁 | 失败回滚（准入原子性）               |
| 4   | 发布+提交          | apps/teamhub/internal/collaboration/messages.go:210-234; internal/messagecreation/core.go:146-158         | append `message.created`→emit room events                                   | 事件日志                                       | 事务内                               |
| 5   | 唤醒 Agent Service | apps/node-services/src/agent/agent-features/inbox-source/teamhub-agent-wake-stream.ts:165-238             | GET /v0/agent-runtime/wakes 流→run.queued/run.steered/reconcile             | —                                              | 断流→requestReconcile 重放           |
| 6   | 本地派发           | inbox-source/run-wake-dispatcher.ts:43-114; feature.ts:32-60                                              | wake→bounded context claim→takeUpQueuedInput                                | 本地 run 状态                                  | 缺 context 时补领                    |
| 7   | 执行器认领         | apps/node-services/src/agent/executor/context-executor.ts:639-653; context-runtime-state.ts:498-539       | claim run from persisted runtime state→拉取近期消息/inbox                   | runtime state                                  | 慢路径兜底                           |
| 8   | 下发到用户电脑     | apps/node-services/src/agent/runner-gateway/runner-operations.ts:331-364                                  | WS 帧 operation.prepare + operation.start → daemon                          | operation 记录                                 | 租约/取消（见 E-008 relay 测试）     |
| 9   | Agent 回复入库     | apps/teamhub/internal/agentsendmessage/atomic.go:110-159; app/contract_server_agent_send_message.go:31-57 | CLI→/api/agent/ send message（strictAgentBearer）                           | messages 行                                    | 幂等/credential/forbidden 错误码映射 |
| 10  | 回复送达判定       | apps/node-services/src/agent/executor/reply-delivery.ts:5-68,92-111                                       | 统计 message 写成功/失败→判定 undelivered                                   | reply activity 计数                            | 失败计数触发重投                     |

## 必答

- **状态归属**: 消息/成员/runtime context/事件日志全在 TeamHub PostgreSQL；Agent Service 只持执行态（runtime state 经 teamhub-runtime-state-client 持久回 TeamHub）；Daemon 有本地 SQLite 账本（先存后发）。
- **上下文丢失点**: wake 流是提示通道——断连靠 reconcile 重放补齐（消息本体在 PG，不丢）；operation 在途时 node-services 崩溃→daemon 账本与 TeamHub runtime state 对账恢复。
- **审批点**: 普通回复无审批；危险工具走 tool-approval feature（agent-features/tool-approval/）。
- **失败恢复**: 准入原子回滚（mention_test.go:277,341）；River 作业；daemon 事件账本重放；回复重投判定。
- **幂等/回滚**: 消息创建带幂等键（handlers_collaboration.go:187-253）；runner operation 带 ID；Agent 发消息 API 幂等错误码。
- **审计**: message.created 事件 + 结构化日志（runner.operation.failed 等，见 E-008 输出）。
- **相关测试**: apps/teamhub/tests/integration/mention_test.go:18,277,341; agent_cli_collaboration_test.go:20,53; tests/agent/（1830 例通过）。
- **反例/脆弱点**: ① wake 流退化依赖 Agent Service 主动 reconcile，提示丢失窗口=回复延迟（非丢失）；② reply-delivery 的"未送达"判定基于计数启发式，边界（部分段成功）易误判；③ 用户消息→provider_ready 被根 AGENTS.md 明令禁止新增同步网络往返——该路径的性能预算是硬约束，任何新 hop 需 PR 说明。
