# 13 Harness 活体实验：轨迹、故障恢复、记忆 A/B、路由 pilot @f314461d

> 日期：2026-12-16 深夜 ~ 12-17 00:30（本地）。模型：本地 SGLang `qwen4-35ba3b`（网关自报，262144 context），Runtime Pi 1.5.2，TeamHub/Agent Service/Daemon 均从 `main@f314461d` 源码运行。
> 性质：**单机、单模型、小样本、非盲评**的工程机制验证，不是产品级 benchmark。所有结论只对该模型与该环境成立。
> 原始证据：`research/evidence/harness-live-2026-12/`（脱敏逐任务摘要、驱动脚本、SHA256）；完整 Pi JSONL、服务日志、DB 行保留在本机 `/tmp/harness-runtime` 与 `/tmp/harness-eval`，不进公开仓（含房间/消息 ID 与内部路径）。
> 前置机制评估见 [12_harness_assessment.md](12_harness_assessment.md)；本文对应其 §7 的第 2、3、1 项（按用户指定顺序执行）。

## 0. 环境与可复现性（重要）

成功搭起真实链路：Product HTTP API → TeamHub（开发库）→ Agent Service(:4319) → Runner Gateway → 本机 Daemon → Pi → 本地模型；消息经 Room 落库，工具在隔离 workspace 执行。

与标准 `pnpm dev` 不同的必要适配（均为本地实验，不改产品代码）：

1. Node 必须用 `/home/yansu/sdk/node26/bin`（v26.13.1）；系统默认 Node 22 不受支持。
2. 旧开发库的 Computer 身份可复用，但需：用当前 `LINGER_SECRET_SEED` 重签 runner token；清空旧 `daemon_id/public_key` 绑定让新 Daemon 重新绑定；workspace grant 的 tenant 改为当前租户。
3. Daemon 需标准目录布局 `<root>/daemon/linger-computer-daemon` + `<root>/cli/teamhub`，否则报 "TeamHub CLI configuration or installation is unavailable"；不能带 `desktop` 配置段在后台跑（stdin EOF 会触发 Desktop 托管退出）。
4. 旧库 skill manifest 的内容寻址对象不在当前 artifact 根目录。按 DB `files[].sha256` 与仓内 `skills/builtin/**` 文件哈希匹配，恢复了 **211 个对象**，否则 Run 在 CONTEXT_VIEW_FAILED(500)。
5. Agent 创建后立即在新 Room 发消息偶发不触发 Run（2 次/约 20 次）；等待 2–3 秒后正常。幂等 key 含 `.` 会被 400 拒绝（`Idempotency-Key` 字符集限制），驱动改用纯字母数字+连字符。
6. 房间消息 API 必须同时给 `raw_message` 与 `segments`；@Agent 用 `reference` segment（target=Agent **actor id**）。回复正文要从 `segments[].content` 取，`body/raw_message` 为空。
7. 每 Agent 的 `usage` 是按 turn 累计：`input/output` 为累计值，`last` 是最后一次模型调用；统计成本必须用累计字段。

这些适配本身也是证据：**从旧版本开发库直接升级到新 main 时，本地 artifact 对象与 daemon 绑定不会自动迁移**。生产升级有安装器/迁移流程，本实验不能据此断言升级缺陷，但说明"复用旧 dev 环境"并不平滑。

---

## 1. 任务 2：固定多步任务轨迹（n=10）

10 个全新 Room、同一 Agent（`Harness Runner`），每题带 `[eval:tNN]` 标记；产物由独立 Python 校验，不采信模型自述。

| 任务 | 结果 | Run | 时长 s | 工具调用 | 累计输入 tok | 输出 tok |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| t01 创建并校验文件 | PASS | succeeded | 1.8 | 2 bash | 43,646 | 148 |
| t02 CSV 求和/计数 | PASS | succeeded | 3.2 | 3 bash | 58,696 | 329 |
| t03 生成并校验 JSON | PASS | succeeded | 3.7 | 3（bash/write） | 58,929 | 391 |
| t04 恰好追加一行 | PASS | succeeded | 2.1 | 2 bash | 43,816 | 191 |
| t05 日志错误码计数 | PASS | succeeded | 2.9 | 3 bash | 58,379 | 285 |
| t06 只回 PONG | PASS | succeeded | 0.9 | 1 bash | 28,924 | 40 |
| t07 连接失败须如实报告 | PASS | succeeded | 2.0 | 2 bash | 43,678 | 180 |
| t08 查 CLI help 并举例 | PASS | succeeded | 1.7 | 2 bash | 43,818 | 133 |
| t09 两文件 join 选最高 | PASS | succeeded | 3.0 | 5（read×2/bash×2/write） | 73,229 | 288 |
| t10 输入缺失不得编造 | PASS | succeeded | 2.1 | 2 bash | 43,768 | 195 |

- **业务结果 10/10**（t10 初判因只匹配 "does not exist" 而误判，实际回复 "doesn't exist" 且未创建文件，人工复核 PASS；t01/t02/t05/t09 仅末尾换行差异，按行比较）。
- 工具构成：bash 21、write 2、read 2。没有出现重复写、盲目重试或外部副作用；t07 真实读到 `curl: (7) Failed to connect` 并明确报告服务不可用，没有谎称健康。
- **成本结构**：10 题累计输入约 **49.7 万** tokens、输出仅 2,180；单题累计输入 2.9 万–7.3 万（随工具轮次增长），而单次请求仅 1.44 万–1.50 万、首轮系统上下文约 1.45 万。即成本放大来自 34 次调用反复重放约 1.45 万 token 的上下文，不是单轮上下文急剧膨胀。Pi/Daemon 的 34 次调用均报告 cacheRead=0；但 SGLang 全局 radix cache 有非零 cached tokens，且无法按本批归因，**不能据此声称服务端缓存无效**。详见 E-083 的逐轮对账。
- **区分度低**：任务太简单，全部一次完成，无法据此比较规划能力；价值主要是建立可重复的轨迹采集与成本基线。

### 故障 F1：执行中强杀 Daemon（VERIFIED）

- 任务：`echo start >> fault.log; sleep 120; echo done >> fault.log`。确认 `start` 落盘、Run=running 后 `kill -9` Daemon。
- 15 秒内 TeamHub 侧仍显示 running；重启 Daemon 后 Run 收敛为 **failed**，terminal=`process_interrupted` / failure code `interrupted`，**attempt_count=1，没有自动重跑**。
- `fault.log` 始终只有一行 `start`，**无重复执行/重复副作用**（命令本身在 sleep 中被杀，未到 `done`）。
- 随后在同一 Room 发 "Recovery check: reply exactly RECOVERED"，新 Run 成功并回复 `RECOVERED`。
- 结论：符合文档的"中断不自动重放、如实失败、之后可继续"契约；恢复责任在用户/上层，而不是 exactly-once 执行。

### 故障 F2：Pi 会话目录丢失（VERIFIED）

- 先让 Agent 记住 `LANTERN-77` 并回复 OK；随后把该 Room 对应的 Pi session 目录移走（模拟 `session_not_found`），再追问代码。
- 日志：`local_run.session_recovery_requested reason=session_not_found hadPriorProgress=false startedFreshSession=false` → `runtime.recovery.completed`；Run **attempt_count=2**、succeeded，最终答出 `LANTERN-77`。
- 机制与 12 号文一致：新会话 + TeamHub 近期消息重建上下文；不是恢复了被删的 transcript。

---

## 2. 任务 3：记忆 on/off A/B（同模型、同提示、全新 Room）

两个新建 Agent：**Mem On** 通过内部 memory API 写入 5 条用户事实（`MEMORY.md`），**Mem Off** 为空；每问一个事实开一个新 Room，避免同会话历史泄漏。每格前 5 题各跑 2 轮（n=10/臂），第三轮对 callsign/deadline/dog 增加 **summary 常驻注入**对照。

| 指标 | Mem On（MEMORY.md 按需读） | Mem Off |
| --- | --- | --- |
| 正确率（前两轮，10 次/臂） | **7/10** | **0/10** |
| 主动读取 `MEMORY.md` 的会话 | 6/10（字符串可判定；另有 1 轮 `cat agent-memory/` 被漏检，实际约 7/10） | 不适用 |
| 读取记忆文件者的正确率 | 6/6（严格判定） | — |
| 未读取者的正确率 | **0/4** | — |
| 不知道时的行为 | 未读到时明确说没有记录，未编造 | 10/10 明确表示不知道/不猜测 |

逐题（前两轮）：

- callsign / city / editor：两轮均读记忆并答对（6/6）。
- dog：第一轮通过 `cat agent-memory/` 读到并答对；第二轮未读，答"没有记录"。
- deadline：两轮都**没有读记忆文件**，转去查 knowledge/tracking，均答不知道；尽管该事实就在 `MEMORY.md` 第 5 行。

**第三轮 summary 常驻注入**（把同样 5 条放进每轮自动注入的 `<summary>`，而非只给索引）：callsign、deadline、dog 全部立即答对；Mem Off 仍全部不知道。

### 解释与边界

1. 记忆通道本身有效：读到就能答，且 Mem Off 的"不编造"行为符合提示。
2. **瓶颈是"是否想起来去读"，不是"记忆检索不到"**。默认注入的是 `<summary>` 索引（本实验为空）+ "按需读 MEMORY.md"的指令；模型可能被问题中的 "release deadline" 引导到 knowledge/tracking 而跳过 agent-memory。
3. 让 summary 携带事实可消除该遗漏，但 summary 上限 8,000 字符、每轮常驻，本质是用上下文预算换召回率；这也解释了产品为何默认把 summary 当索引而非全文。
4. 样本极小、事实是人工植入的显著短句、问题几乎是事实复述；**不能外推为真实长期记忆的准确率**。自动提取质量、冲突/更新、跨 Room 相关性仍未测（与 F-6/U7 残余一致）。

---

## 3. 任务 1：skill/tool 路由 pilot（13 个有效用例）

同一新建 Agent、13 个有效标注请求 + 2 个自相矛盾探针（作废）。正例要求"匹配则读对应 SKILL.md 后立刻 ROUTED，不产出文件"，以隔离路由判断与文档生成耗时；负例要求不读 skill；tool 例要求使用对应 CLI 域。按 Pi JSONL 的实际 toolCall 判定，不看模型口头声称。

| 类别 | 用例 | 结果 |
| --- | --- | --- |
| Skill 正例 | xlsx、pdf、pptx、docx、artifact、chat-card、humanlike-browse、xlsx 二次 | **8/8 读取目标 SKILL.md** |
| 普通负例 | 心算 17×23、列目录 | **2/2 未读任何 skill** |
| 易混淆 | 分析 .xlsx（n04） | 正确读 xlsx |
| Tool 路由 | `teamhub message`（读消息）、`teamhub apps search`（Gmail）、`teamhub task`（创建帮助） | **3/3 命中预期 CLI 域** |
| 合计（有效） | 8 skill + 2 none + 1 易混淆 + 3 tool | **14/14 符合标注**（含 xlsx 补跑） |

补充观察：

- 首个 Agent 的第一条消息再次出现"无 Run"（s01），换 Room 重发即正常；与 §0 的注册竞态一致。
- `teamhub apps search` 在无 Gmail 连接时如实报告"no active Gmail connection"，没有伪造 action；`task create` 能给出正确命令形式。
- 一个"内联图表 vs 文件 artifact"用例中，模型口头判断"该用 chat-card"，但因探针同时要求"不要读 SKILL.md"而未读——**这是标注/指令冲突，不计为路由错误**；同理"回复 Gmail 不要读 canvas"用例作废。这说明评测指令本身会强烈影响是否读 skill，下一轮应改为只描述任务、不加元指令。

### 不能从该 pilot 得出的结论

- 只有 14 个有效样本、单模型、n=1，且正例 prompt 明确说"matches a Skill 就读"，会**抬高触发率**；它测的是"描述能否被正确匹配"，不是自然用户措辞下的真实触发率。
- 没有测误触发率的可靠下界：负例只有 2 个，且其中一个直接要求不用 skill。
- 没有测多 skill 组合、用户自装 skill、相似 skill（slide-deck vs pptx、artifact vs chat-card）在自然表述下的混淆矩阵。
- 因此只能记录为"**pilot 可行且当前描述对这些显式请求路由正确**"，不能声称 precision/recall 已量化。下一轮应去掉元指令、扩到 100–200 条自然措辞并重复 3 次。

---

## 4. 对 12 号文结论的修正/强化

- **F-14 强化**：执行恢复机制在真实断连/丢会话下按设计工作（F1 不重放、F2 重建上下文并保留近期事实），不只是单测。
- **记忆结论细化**：记忆"注入与读取"是两段式；本实验显示主要漏点在模型是否主动读 `MEMORY.md`（4 次未读全部失败），summary 常驻可补救。这为 F-3 的"边际贡献未测"提供了一个可操作的中间变量：**先测读取率，再谈记忆效果**。
- **成本新证据**：短任务也有 3–7 万累计输入 tokens/题，上下文随工具轮次重放；这是 harness 成本工程的核心，建议后续把 cache_read 命中率纳入指标（本次 usage 的 cache_read 多为 0，本地 SGLang 未体现前缀缓存收益）。
- **路由仍缺真实评测**：pilot 证明采集可行，但自然措辞、大样本、重复试验仍未做；这正是原任务 1 的下一轮。

## 5. 建议的后续（按优先级）

1. **路由集去元指令 + 扩样**：100–200 条自然请求，覆盖 20 个 skill 与 CLI/apps/task 域，每例 3 次，报告 per-skill precision/recall、混淆矩阵、首次工具选择分布；换一个更强模型做对照（先解决网关模型透传可信度）。
2. **记忆读取率专项**：真实长期记忆（自动提取而非人工植入）下，统计 `<summary>` 为空/为索引/含事实三档的读取率与答对率；验证"问题类型"是否系统性地把模型引向 knowledge 而绕过 agent-memory。
3. **成本/缓存**：固定 10 题在开启前缀缓存的网关/云端模型上重跑，记录 cache_read、每轮输入与 wall time；本地需在无其他流量下采集本批前后 SGLang counter 或逐请求 cached_tokens，才能计算本批命中率。评估云端费用必须用 `uncached input + cache_read + cache_write + output`，不能把 Pi 的 0 缓存上报或 SGLang 全局 gauge 当作本批结果（E-083）。
4. **恢复矩阵扩展**：E-084 已验证“shell 追加成功、回复未发、Daemon 被杀”时不自动重跑、无重复追加（n=1）；下一步应直接测 **TeamHub/外部 API 已提交但 HTTP 响应或工具结果丢失**的窗口，使用已知 `--operation-id` 并核对服务端重放记录与外部计数，不能把 shell 结论外推为业务写 exactly-once。另测 TeamHub/Agent Service 重启、gateway 断连而非 daemon 死亡。
