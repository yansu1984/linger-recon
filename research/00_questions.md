# 00 Questions — Linger 尽调问题树 @045725d4

分类：P=Product / T=Technical / R=Risk / C=Commercial；优先级 H/M/L。

## Product

1. [H] Room 作为人机协作原语，与"单 Agent 私聊"的边界在哪？@提及原子准入+失败回滚（mention_test.go:18,277）暗示 Agent 入房是事务性事件——产品上如何解释"Agent 看见历史消息"的隐私语义？
2. [H] "Claude-class brain on 12GB GPU"（README HEAD）的实测条件（64GB RAM、RTX 3060）在多大比例用户机器上成立？本地推理的真实体验 vs 云端 Claude 的差距如何量化？
3. [M] ~~e2e 只覆盖登录+Room 文档协作两条旅程；voice/桌面/Computer 无浏览器级 e2e~~ ——voice 输入部分已按用户指示范围外（2026-12-08）；桌面/Computer 无浏览器级 e2e 的问题保留：这些是核心卖点还是次级功能？发布质量靠什么兜底？
4. [M] 155 个 CLI 命令（56 TeamHub + 99 connectors）的 Agent 可学习性靠 system prompt + 5 内置 Skill——命令面膨胀的治理策略？

## Technical

5. [H] Document Runtime 直接读写 TeamHub 库的 document_bodies 行（跨服务共享数据库）——为何不把保存/加载收进 TeamHub API？双写一致性边界在哪？（E-003 遗留）
6. [H] node-services 单进程 5 角色共享 :4319，document 却独立 :4321——拆分标准是什么？一个角色的崩溃/背压如何隔离？
7. [H] runner-gateway 的 local-mcp-relay 是测试失败集中区（E-008）且时序敏感——MCP relay 的租约/授权/取消模型在真实断连下的行为？
8. [M] Computer Daemon 事件账本（SQLite，先存后发、重连重放）与 River 作业队列之间的 exactly-once/at-least-once 语义如何对齐？
9. [M] 服务间凭证全部 HKDF 派生自单一 LINGER_SECRET_SEED——轮换机制存在吗？seed 泄露的爆炸半径？
10. [M] internal/workitem、internal/platform、internal/retention 等包无 Go 单测（E-011）——行为靠 integration（需 Docker/PG）兜底，CI 又不跑重套件——回归风险由谁承担？

## Risk

11. [H] Git 历史仅 8 天（519 commits，首条即 fix）——开源前历史压缩；贡献者签名、CLA、第三方代码来源审计如何进行？（E-013）
12. [H] 唯一 revert 撤销的是 README 的 EverOS/LoCoMo 营销对比（4607bbe0）——还有哪些对外声明可能未与代码/基准对齐？
13. [H] Desktop 本地身份证明只覆盖 TeamHub 口不覆盖 web 口（自述缺口）——本地环回劫持的实际攻击面？
14. [M] Composio 持有全部 connector 应用密钥——SaaS 单点依赖与数据出境（对"本地优先"叙事的反讽）边界在哪？
15. [M] 审批卡片是外部副作用的唯一闸门——审批疲劳/自动批准路径（Pi runs without review，architecture.md:16）如何审计？

## Commercial

16. [M] "Zero token fees for local inference" 的商业模式是什么？卖硬件适配、托管、还是 connector 用量？
17. [M] 与 Grok Bot/Claude Desktop/Manus 的差异化（Room 协作原语 + 本地执行信任层）在竞品快速跟进下的护城河？
18. [L] PolyStrata/Strata 以独立 GitHub 仓库存在——主项目与推理引擎的许可/版本耦合风险？
19. [L] docs/governance 的"round 8"熵减治理节奏是否说明早期架构债仍在偿还？对二次开发者的上手成本？
20. [L] 团队 8 天 519 commits、10+ 活跃作者——融资/规模信号与 burn rate 推断？

## Day4+ 追加（假设验证产物，2026-12-07）

> 勘误：Q11/Q20 的"8 天 519 commits"前提已被 C7/E-021 推翻（浅克隆截断，非历史压缩）——保留原文仅示演进，尽调不得引用。21. [范围外（用户指示 2026-12-08）] kit 与引擎审计——原 E-054/E-057 已删，调研限定 Linger 仓内；仓内仅证钉死机制（E-040/E-051），引擎质量/许可链列为尽调遗留项。22. [已答·部分] Memory 同步流水线故障恢复语义——Postgres 半写部分已证否：publish 事务中途断连=完整回滚+重同步收敛（E-064 真库注入，3 连跑稳定）；session-fact/user-memory 两处事务静态同构未逐一注入，模型链中断/独立备份面仍未测。（E-043 派生）23. [M] proactive_guidelines 保留全部版本却无恢复路由/CLI——用户侧"退回上周规则"是产品缺口还是刻意不做？误学习的用户可见审计面（change_note）如何在 Web 呈现？（E-045）24. [M] 执行审批依赖 Runtime 接 PermissionRequest hook（协作式强制）——对不接钩子 Runtime 的豁免清单与用户告知是否充分？"本地优先"叙事下的真实威胁模型声明在哪？（E-041/C17）
