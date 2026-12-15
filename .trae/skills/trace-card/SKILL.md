---
name: trace-card
description: 沿用户旅程做端到端调用链追踪，输出 trace card（最常见/最复杂/最危险各一条）。
---

# trace-card

## 步骤

1. 从 01_system_map.md 选 3 条旅程：最常见、最复杂/最贵、最危险（涉及权限、外部副作用）。
2. 每条先找入口（UI/CLI/API/事件），逐跳追踪，每一跳记录 path:line、输入输出、状态写入、错误处理。
3. 使用 templates/trace_card.md，必须回答：状态归属、上下文丢失点、审批点、失败恢复、幂等/回滚、审计。
4. 找对应测试（unit/e2e）；能运行则运行并贴命令与输出摘要。
5. 每跳写入 EVIDENCE_LOG；最后写“反例/脆弱点”。
6. 大旅程拆给 subagent：一个 subagent 只负责一段调用链。
   产出 `research/04_traces/trace_<name>.md`。
