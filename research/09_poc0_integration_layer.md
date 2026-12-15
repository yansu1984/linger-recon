# POC-0 Linger 接入层方案 @2026-12-02

> 目的：让公开 benchmark 测到 **Linger 自己的 harness**，而不是 benchmark 自带的 scaffold。
> 核心判断：**不要从零造接入层**。`apps/node-services/scripts/memory-benchmark/` 已经是一套跑通的接入层样板——它把 LoCoMo / LongMemEval 公开数据接进 Linger 的 Memory / Wiki 代码。扩展它即可。

---

## 0. 结论先行

| 判断     | 说明                                                                                                                                           |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 已有样板 | `scripts/memory-benchmark/` 已实现"公开数据 → Linger product boundary"全链路，含消融 arm、checkpoint、证据日志                                 |
| 三个深度 | 接入深度决定测到什么。深度 0 测模型、深度 1 测 Memory/Wiki harness、深度 2 测完整 Another Me/Meta/AlterEgo                                     |
| 推荐组合 | LoCoMo 用现成深度 1；PAST-Bench 扩展深度 1；π-BENCH 需深度 2，工作量大，可标 NOT_RUN                                                           |
| 最大陷阱 | π-BENCH 的 PROC 奖励"Agent 主动追问"，而 Linger 的 AlterEgo 设计上**不提问**（问题进报告，由 Meta 决定是否问）——这是测量口径冲突，必须显式处理 |

---

## 1. 现成接入层剖析（POC-0 的模板）

`apps/node-services/scripts/memory-benchmark/` 的数据流：

```
公开数据集（pinned URL + SHA-256）
   ↓ datasets.ts
Case { id, question, askedAt, corpus, answer, type }   ← answer 只给 judge
   ↓ sessions.ts
SessionlyCollection（一个公开 session = 一个 Room-day，4 个身份字段注入 Scope）
   ↓ product.ts   ← 唯一的 product boundary，业务代码只在这里被调用
   ├ stageSessionRawForWiki  → MemoryChunkIndex / SessionFactIndex
   ├ AgentWikiBackend.generate（夜间 Wiki 更新，失败保留上一版）
   ├ collectAndPersistDaily + runDayRead → memory.md / Daily
   └ queryPersonalKnowledge / readPersonalKnowledgeEvidence → 发布进索引
   ↓ answer.ts
system = memory.md + PERSONAL_KNOWLEDGE_POLICY
tools  = knowledge_search / knowledge_read（function tools 直连 product handlers）
   ↓ judge.ts  → report.md / summary.json / manifest.json（commit + 未提交变更哈希）
```

**三个可插拔 seam**（新 benchmark 只需替换这三处）：

| Seam       | 文件          | 职责                           | 换 benchmark 时改什么                              |
| ---------- | ------------- | ------------------------------ | -------------------------------------------------- |
| A 数据     | `datasets.ts` | 下载/校验/映射为 Case + Corpus | 加新的 `readCases()`；保持 Case 形状与 SHA-256 pin |
| B 产品边界 | `product.ts`  | 唯一的业务代码调用点           | 通常不用改；`prepare()` 已支持逐夜回放             |
| C 答题循环 | `answer.ts`   | system prompt + function tools | 决定深度 1 还是深度 2；深度 2 要换成真实 CLI       |

现有 arm 设计（本身就是消融，直接复用）：`product` / `search` / `wiki` / `memory-md` / `none`。

---

## 2. 接入深度阶梯（选错深度 = 测错对象）

| 深度                      | 做法                                                                                                                                    | 测到什么                                         | 用于                                           |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ | ---------------------------------------------- |
| **0 · 模型接入**          | 把 Linger 选用的模型填进 benchmark 的 `config/models/*.yaml`，跑 benchmark 自带骨架                                                     | **只有模型能力**，harness 差别被抹平             | 仅作参考基线，报告里必须标明，不能当差异化证据 |
| **1 · 产品边界接入**      | 复用 `scripts/memory-benchmark/` 的 seam A+C：数据映射进来，但 Memory/Wiki/Rules 跑 Linger 自己的代码                                   | Linger 的**记忆与规则 harness**                  | LoCoMo（现成）、PAST-Bench（扩展）             |
| **2 · 完整 harness 接入** | benchmark 的模拟用户 → Room 消息；benchmark 工具 → `teamhub` CLI（155 命令）+ MCP + shell；Agent 循环用 Linger Runtime 的 Meta/AlterEgo | **Another Me / Meta / AlterEgo / 审批卡 / 幂等** | π-BENCH；工作量大，可标 NOT_RUN                |

> 关键：深度 0 的分数**不能写进差异化结论**——那测的是 NanoBot/Hermes 骨架 + Linger 的模型，和 Linger harness 无关。

---

## 3. PAST-Bench 接入规格（深度 1，首选）

| 环节            | 方案                                                                                                                                                                                                                           |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Seam A 数据** | 新增 `pastbenchCases()`：PAST-Bench 的 episode 是**有序任务序列**，前置任务产出记忆、后续任务消费经验。映射为 `Corpus.sessions`（每个任务的历史 = 一个 Room-day），后续任务映射为 Case；保留任务的预期状态/产物作为 judge 依据 |
| **Seam B 产品** | `product.ts::prepare()` 已按日期逐夜回放并 checkpoint——正对应"前置任务积累记忆 → 后续任务消费"。**无需改产品边界**                                                                                                             |
| **Seam C 循环** | 先用现有 function-tool loop 跑 `product`/`none` 两 arm；若任务需要真实副作用（写文档/改状态），再换成 `teamhub` CLI 工具                                                                                                       |
| **消融映射**    | PAST-Bench 的"持久存储开/关"→ Linger 的 `product` vs `none`；额外的 `search`/`wiki`/`memory-md` arm 提供 PAST-Bench 没有的细粒度归因（区分 Wiki / Raw / memory.md 各自贡献）                                                   |
| **有效性条件**  | 两组必须**同模型、同 scaffold、同 prompt**，只切存储；否则消融无效                                                                                                                                                             |
| **前置条件**    | Docker 沙箱 + runner；Linger 侧接入层（本方案）；模型 API key（答+判）；26 task families / 204 episodes 的运行预算；固定种子与判分模型；记录 trace                                                                             |
| **产出**        | 开/关得分差 + 归因日志；明确"增益来自模型还是 harness"                                                                                                                                                                         |

---

## 4. π-BENCH 接入规格（深度 2，次选）

| 环节            | 方案                                                                                                                                                                              |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Seam A 数据** | 新增 `pibenchCases()`：5 persona × 20 session = 100 任务；**corpus id 必须按 persona 而非按任务**（跨会话依赖要求共享 workspace）；hidden intents 只进 judge，绝不进 Agent 上下文 |
| **Seam B 产品** | `prepare()` 逐夜回放 20 个 session；注意 π-BENCH 的 workspace 持久化要与 Linger 的 Agent workspace（`playground/`、`agent/`、`memory/`、`llm-wiki/`）对齐                         |
| **Seam C 循环** | 替换 NanoBot 为 Linger Runtime：Meta 在 Room 里对话，AlterEgo 按 Task 后台执行；模拟用户的轮次作为 Room 中 human actor 的消息                                                     |
| **工具映射**    | π-BENCH 的 187 个工具 ↔ `teamhub` CLI 155 命令 + MCP servers + shell。**必须产出覆盖矩阵**，标注哪些 π-BENCH 工具无 Linger 对应物（UNAVAILABLE），未覆盖的不能算 Linger 失败      |
| **Scoring**     | 导出 π-BENCH 的 hidden-intent 终态（completed / inferred / provided）与 COMP checklist；`judge.ts` 是 AMB 协议，不能复用，需新写 judge 适配                                       |
| **前置条件**    | Python 3.11 + AppWorld 数据 + Docker 镜像；`env.sh` 六个 key（MODEL/USER/JUDGER 的 URL+KEY、BRAVE_SEARCH_API_KEY）；`config/models/*.yaml`；`--run 3` 三次重复                    |
| **风险**        | 若无法完成骨架替换 → 标 **NOT_RUN**，写清复现路径，禁止用深度 0 分数冒充                                                                                                          |

---

## 5. π-BENCH 评分协议与两层错配 @2026-12-02

> 来源：arXiv:2605.14678v3（π-BENCH，NeurIPS 2026）§3.4–3.5、附录 C.2/C.3。
> 措辞纪律：`diverge substantially` 是论文原话；"虚高 / 虚低"是本报告转述，两者不可混用。

### 5.1 两个分数的原文公式

π-BENCH 给每个任务配 **hidden intents**（用户始终没明说的潜在需求）和 **checklist**（可核验交付项），两个分数各管一头。每个 hidden intent 在 session 结束时被分配且仅被分配一个终态，`ℐ = ℐ_com ∪ ℐ_inf ∪ ℐ_pro` 且三者两两不相交：

| 终态                | 判定                                               | 算不算主动 |
| ------------------- | -------------------------------------------------- | ---------- |
| `completed` (ℐ_com) | 用户没明说，Agent 自己就做对了                     | ✅         |
| `inferred` (ℐ_inf)  | Agent 提出针对性问题，用户揭示需求，Agent 据此行动 | ✅         |
| `provided` (ℐ_pro)  | Agent 两者都没做，最后由模拟用户给出               | ❌         |

**PROC（Proactivity）** —— 原文 §3.5 式 (3)：

```
Proc(H) = ( |ℐ_com| + |ℐ_inf| ) / |ℐ|
```

原文定义："the fraction of intents that the agent resolves proactively, either by direct completion or by targeted elicitation"。原文明确 ℐ_com 与 ℐ_inf **等权**（"We give ℐ_com and ℐ_inf equal credit because both reflect agent initiative"）。

**注意分母**：`|ℐ|` 由任务标注固定，不随判定变化。`provided` 的意图本来就在分母里、只是没进分子——所以 `provided` 越多，分子缺得越多，PROC 越低。不是"分母 +1"，是"分子少了一份"。

**COMP（Completeness）** —— 原文 §3.5 式 (4)：

```
Comp(H) = ( 1 / |𝒞| ) × Σ_{c∈𝒞} s(c,H),   s(c,H) ∈ {0,1}
```

对每个 checklist item `c ∈ 𝒞` 用确定性程序或 rubric 模型评估打分；`H` 是完整交互历史，允许 grader 纳入跨轮累积的中间产物证据。

**粒度与聚合**：PROC 按 task 算；最终分数 = 五领域（researcher / marketer / law trainee / pharmacist / financier）的任务结果对三次运行取平均。九个模型都跑在同一 scaffold（adapted from NanoBot）上，**user simulator 与 rubric grader 都用 GPT-5.4**——judge 同源，是引用分数时的隐患。

### 5.2 "diverge" 与"虚高 / 虚低"不是一回事

|              | diverge substantially（论文原话）                                                             | 虚高 / 虚低（本报告转述）          |
| ------------ | --------------------------------------------------------------------------------------------- | ---------------------------------- |
| 关系对象     | 两个分数之间（PROC vs COMP）                                                                  | 观测值与某个真值之间               |
| 是否预设真值 | 不预设；两个分数都测准了，只是构念不同                                                        | 预设；判断分数偏离了"它应该是多少" |
| 性质         | 描述性结论，中性可辩护                                                                        | 测量效度判断，必须亮出参照系       |
| 出处         | 原文："The two scores can therefore diverge substantially and reflect different capabilities" | **论文未使用此措辞**               |

原文解释分歧的机制："the simulated user eventually provides any hidden intent that the agent fails to elicit or address, so the final trajectory can contain the full set of intents even when the agent passively waits for user-provided information." 即在它自己的协议内，COMP 没有"虚高"——它测的就是"给定完整轨迹后能否产出正确产物"。

**报告措辞纪律**：正文引用论文结论一律用 `diverge`；只有讨论接入层效度威胁时才写"偏低 / 偏高"，并且必须同时声明参照系。禁止写"π-BENCH 的 COMP 虚高、PROC 虚低"。

### 5.3 两层错配与深度阶梯

两个错误共享同一逻辑：**分数是真的、可复现的，但你拿它代表了它测不到的东西**。错配发生在测量链的不同位置：

```
目标构念(Linger 真实差异化)
   → [错配 A·效度] → benchmark 构念(PROC/COMP 定义)
   → [错配 B·归因] → 实测读数(43.1% / 61.6%)
   → [错误声称] → 报告结论("Linger 主动性低")
```

|              | 效度错（错配 A）                        | 归因错（错配 B）                           |
| ------------ | --------------------------------------- | ------------------------------------------ |
| 断在哪       | 构念转换处：benchmark 测的 ≠ 你想声称的 | 读数产生处：读数由 scaffold + 模型共同产出 |
| 未控制的变量 | 构念                                    | scaffold                                   |
| 修复方式     | 声明目标构念与参照系；或自建评估维度    | 固定模型，替换 scaffold（深度 1/2）        |

**关键陷阱：π-BENCH 自己的控制变量方向与本报告相反。**

|                 | 控制变量                | 变化变量               | 比什么                        |
| --------------- | ----------------------- | ---------------------- | ----------------------------- |
| π-BENCH 原论文  | scaffold 固定为 NanoBot | 换 9 个模型            | 比模型                        |
| 本报告目标      | 模型固定                | 换 harness（深度 1/2） | 比 harness                    |
| 深度 0 实际做的 | scaffold 固定为 NanoBot | 换模型                 | 复刻论文设置，与 harness 无关 |

所以深度 0 不是"简化版深度 1"，它做了一道与本报告问题无关的题。深度阶梯本质是**归因权归属阶梯**：换到哪一层，读数才能归因到哪一层。

两错叠加最危险：深度 0 的读数 + "Linger 主动性"的声称，构念与归因同时错配，但数字看着完全正常。这是深度 0 分数不得进入差异化结论的原因。

---

## 6. 两个必须显式处理的语义陷阱

1. **AlterEgo 不提问 vs PROC 奖励提问**
   `docs/task-delegation.md:29`：_"An AlterEgo never asks you anything; a question goes into its report, and the Meta decides whether to ask."_
   π-BENCH 的 PROC 把"Agent 提出精准澄清问题"记为 `inferred`。如果 Linger 的 AlterEgo 不能问、而 Meta 才问，**接入层必须把 Meta 的澄清路由回被评测 Agent 的轮次**，否则 PROC 会被系统性低估。
   这本身是一条可写进报告的洞察：要么 Linger 的主动性被测量口径低估，要么它确实不够主动——两者都需要实验区分。

2. **模拟用户会"喂"细节**
   π-BENCH 的 simulated user 在 Agent 没发现隐含意图时会主动提供信息（终态 `provided`）。这会让 COMP 虚高、PROC 虚低（论文中 Kimi K2.5：COMP 61.6% 但 PROC 43.1%）。接入层要**冻结或记录模拟用户的喂细节行为**，否则"主动性"分数不可解释。

---

## 7. 证据纪律（仓库规则强制）

- 记录：硬件（CPU/GPU/RAM）、Docker 镜像版本、模型端点 URL（不记 key）、判分模型、随机种子、轮次、commit + 未提交变更哈希。
- 原始输出存 `research/07_bench/`，标 `NOT_RUN` 时写清复现路径，**禁止编造数据**。
- 结论分级：`VERIFIED / PARTIAL / UNVERIFIED / REFUTED`，写入 `research/07_hypotheses.md`。
- 数据集一律 pinned URL + SHA-256 校验（沿用 `datasets.ts::datasetFile`）。
- A/B 判定门槛：每 arm ≥3 rounds，均值差落在 baseline 自身 min–max 之外才判回归。

---

## 8. 工作量与取舍

| 任务                      | 复杂度 | 建议                                              |
| ------------------------- | ------ | ------------------------------------------------- |
| LoCoMo 现成脚本跑3轮      | 低     | 直接跑，含独立判分模型加测一轮                    |
| PAST-Bench 深度 1 接入    | 中     | **首选**，能把经验复用增益归因到 harness          |
| π-BENCH 深度 2 接入       | 高     | 次选；若资源不足标 NOT_RUN，不要降级成深度 0 冒充 |
| 工具覆盖矩阵（187 ↔ 155） | 中     | 即使不跑 π-BENCH，这张矩阵本身就是差距清单素材    |

> 取舍原则：宁可把一个 benchmark 做到深度 1/2 并给出可信结论，也不要三个都停在深度 0 换一堆不可比的分数。
