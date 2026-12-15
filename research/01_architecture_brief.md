# Architecture Brief — Linger @045725d4（一页）

## 一句话

Linger 是"服务端只做协作与身份权威、智能与执行全部下沉到用户电脑"的 personal agent 系统：TeamHub(Go/PG) 持有 Room/消息/权限/决策，Agent 实际运行在用户机器的 Computer Daemon 里，经**单条出站 WebSocket**与云端相连，外部副作用由人类审批卡把关。

## 三个核心机制（均有 VERIFIED 证据）

1. **提示通道 + 权威存储分离**（E-016）：消息/状态只在 TeamHub PG；Agent Service 靠 `/v0/agent-runtime/wakes` 流被"提醒"，断连用 reconcile 补齐。失效条件：reconcile 逻辑出错则回复延迟（不丢）。产品含义：云端可无状态重启，Agent 断连期间 Room 照常协作。
2. **单 seed 派生全链路信任**（E-010, C1）：7 类服务令牌全部 HKDF(LINGER_SECRET_SEED, label) 派生，Go/TS 双侧同算，无轮换机制。失效条件：seed 泄露=全链路伪造（含 daemon 身份、文档连接、审批执行）。产品含义：自托管部署的密钥管理是单点，企业化需先补轮换。
3. **分级审批 + 三层幂等的外部写**（E-018, C3）：connector 写=Room 审批卡；幂等靠 action_digest 去重、行锁 replay、结果存储回放；"未知结果不重发"。但按 Runtime 分级：Pi 免审、allow/confirm/judge 三态（allowlist.go:89-95）。失效条件：Composio 成功而本地记录失败→外部已发 UI 未知。产品含义："exactly-once"是记录层语义，审计话术需精确。

## 两个有意的架构例外

- **Document Runtime 直写 TeamHub 库**（E-017, C2）：不是疏忽——契约测试 internal-document-contracts.contract.test.ts:198-212 明确断言该设计（保存路径不跨进程，换取 Yjs 提交延迟）。代价：schema 双端耦合、"契约优先"叙事有洞。
- **状态权威需限定**（C6）：TeamHub 是协作/身份状态唯一权威；执行账本（daemon SQLite）、记忆文件（markdown）、安装态（sqlite）分治在用户机器——这正是"本地优先"的产品本体，但全仓一致性语义因此是"分区容忍优先"。

## 质量画像

- 测试是真进程级的（真 PG/真 CLI/真 daemon/真 ffmpeg，E-012），但**重套件不进 CI**（C4）、热路径约束靠 PR 模板人肉（C5）、若干核心包无单测（E-011）。CI 绿 ≠ 行为绿。
- 本地推理卖点数字为估算+社区锚定（E-023），引擎本体在仓外；营销声明有发布后撤回先例（E-014）。
- 本 checkout 是浅克隆（E-021）：git 时间维度结论全部待完整克隆后重验。

## Next 3 Deep Dives

1. **runner-gateway 连接层**（envelope.schema.json ↔ runner-connections.ts ↔ daemon 账本）：全仓最活跃+时序最脆弱区（E-008/E-015）；深查租约、取消、断连重放语义与 MCP relay 失败根因。
2. **Memory/LLM-Wiki 的文件态与 TeamHub 的一致性**：markdown 文件是权威还是缓存？失效条件与重建成本；与"3+1 层记忆"叙事对齐（此前 sensing 已发现文档/代码偏差，此处用代码闭环）。
3. **完整克隆后重跑演化分析**：真实历史长度/速率/回滚模式；验证 E-013 作废后"治理 round 8 还债节奏"结论是否仍成立。

## 验收自评

- 不看文档画组件与数据流：✓（01_system_map.md + 本简报三机制）
- 讲清一条主请求：✓（trace_room_message_agent_reply.md 10 跳）
- Hotspot Top15：✓（03_hotspots.md 含注释与噪音剔除）
- EVIDENCE_LOG ≥20 条：✓（23 条，含 1 条自我推翻）
