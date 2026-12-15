# Trace: Agent 对外发邮件（审批卡片 + exactly-once） | 类型: 最危险（外部副作用） @045725d4

入口: apps/teamhub-cli（gmail 发送命令）→ TeamHub Agent API

| #   | 步骤             | 位置 path:line                                                                              | 输入→输出                                                                                                    | 状态写入                   | 错误处理                                 |
| --- | ---------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | -------------------------- | ---------------------------------------- |
| 1   | Agent 绑定工具   | apps/teamhub/internal/app/contract_server_agent_connector.go:254-273                        | agentCommandBearer 验 token→BindTools→返回 tool_slug/input_schema                                            | —                          | 401/forbidden                            |
| 2   | 发起写=建审批卡  | contract_server_agent_connector.go:150-189                                                  | 确定 Room→request hash→typedCards.CreateDecision                                                             | decision card（Room 消息） | 重复请求→replay                          |
| 3   | 决策模型         | apps/teamhub/internal/typedcard/decision_connector_write.go:15-63                           | 保存完整待写内容（app/account/tool/input）+ action_digest                                                    | connector_write 决策行     | 校验失败拒建                             |
| 4   | 去重/重放        | decision_connector_write.go:65-89                                                           | 按 action_digest+room+agentActor+task 找未决同卡→Replay=true                                                 | —                          | 避免重复发卡                             |
| 5   | 幂等创建         | typedcard/decisions.go:211-365                                                              | CreateDecision：lockCreateReplayByRoomAgent 行锁→存在即 replay，否则建卡+idempotency record                  | decisions 行、idempotency  | 并发安全（锁）                           |
| 6   | 人审批           | typedcard/decisions.go:483-627                                                              | DecideDecision(owner approve/deny, ExpectedVersion≥1 乐观锁)→approved 的 connector_write 入 decision.run job | decision 状态              | 版本冲突拒绝                             |
| 7   | 执行             | decisions.go:483-627（RunDecision）+ internal/composio/client.go:20                         | job→executor→Composio 真调用→记录结果                                                                        | run 结果行                 | 重试返回已存结果；**未知结果上报不重发** |
| 8   | 邮件画布幂等参照 | internal/mailcanvas/service.go:136-198; contracts/openapi/components/mail-canvas.yaml:25-38 | Send：RequestID(16-120)+SourceDigest(SHA-256) 校验→已存 delivery 直接返回；status=sent→ErrAlreadySent        | delivery 状态              | 不可重开状态冲突                         |

## 必答

- **状态归属**: 决策、operation 结果、投递状态全在 TeamHub PG；Composio 持应用密钥（外部信任外包）。
- **上下文丢失点**: RunDecision 与 Composio 成功之间崩溃→结果未知；策略是"报告未知，不再发"（宁可漏发不双发）。
- **审批点**: Room 内人类审批卡；decision owner 回答；ExpectedVersion 乐观锁防竞态；审批后由 River job 执行。
- **失败恢复**: decision.run job 重试幂等（已存结果直接返回）。
- **幂等/exactly-once**: 三层——建卡 action_digest 去重、lockCreateReplayByRoomAgent 行锁、执行结果存储回放；mailcanvas 同构（RequestID+SourceDigest）。
- **审计**: 审批卡即 Room 消息（人类可见留痕）+ 决策/投递状态行。
- **相关测试**: integration 层 decision/task 相关（test-mapper 清单：task_delegation_test.go:123-283 等）；mailcanvas 无单测（E-011），靠 integration。
- **反例/脆弱点**: ① docs/architecture.md:16 明示 **"Pi runs without review"**——特定 Runtime 类型绕过工具审批，"审批是唯一闸门"不成立；② exactly-once 实为"至少一次执行+至多一次记录"，Composio 侧成功但本地记录失败时依赖"未知不重发"止损，外部世界可能已发而 UI 显示未知；③ 审批疲劳：卡片堆积后人类机械批准，无节流/摘要机制的证据（已搜索 approval/fatigue、batch approve 关键词，未发现）。
