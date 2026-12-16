# 12 Harness Engineering 评估 @f314461d

> 日期：2026-12-16。范围：Agent harness 的记忆、tool 路由、skill 路由、规划、工具调用与执行反馈。
> 方法：只读源码 + 文档 + 聚焦单测；**未接活模型跑任务**，因此本文评价的是"机制与工程保障"，不是真实模型上的任务成功率。
> 基线：linger 工作树 `main@f314461d`（与 origin/main 同步）。上一轮上游追踪见 11_upstream_tracking.md；本轮检查时 origin/main 无新提交（0），故转入本深潜面。

## 总判断

**Linger 的 harness 在"运行时可靠性工程"上明显高于一般 Agent 项目：持久化 Run 队列、会话恢复、幂等写入、上下文预算、前缀缓存、回复闭合都有具体机制和大量单测；但在"决策质量工程"上证据薄弱：tool/skill 是否选对、何时该委派、规划是否合理、记忆是否真的提升任务完成率，仓内没有离线评测集或轨迹评分。**

一句话：这是一套为"长时间真实运行、不能重复写外部副作用、不能让用户被静默"打磨过的执行底座，而不是一套以规划/路由算法为核心的 harness。它的主要风险不是缺重试，而是**复杂度集中在巨型 Run 循环与大量提示词策略里，且模型行为未被系统性度量**。

### 评分卡（机制成熟度，非模型效果分）

| 维度 | 评价 | 最强处 | 主要缺口 |
| --- | --- | --- | --- |
| 记忆 | 中上 | 预算/裁剪/增量编辑/前缀友好注入；失败不破坏旧记忆 | 检索仍为关键词；提取有延迟；记忆对任务完成的边际贡献未测（F-3） |
| Tool 路由 | 中上 | "CLI 而非工具海"降低 schema 面；动态 app 工具发现有来源校验；写操作幂等语义 | 选工具主要靠模型读 help/搜索；无路由准确率评测；shell 语法负担大 |
| Skill 路由 | 中 | 20 个唯一 skill、67 个不可变版本；清单+digest 投影；小上下文窗口有紧凑索引 | 普通会话靠 description 自主匹配；无触发 precision/recall 评测 |
| 规划/委派 | 中 | AlterEgo 后台委派的生命周期、steer/stop/resume、报告唤醒完整 | 无 harness 级显式 plan/todo/重规划；brief 质量和委派时机无评测 |
| 执行反馈 | 强 | 持久队列、恢复分类、回复守卫、状态阶段、golden hook trace | run-loop 3155 行；协作式 Stop hook 依赖 Runtime；真实模型行为未入默认测试 |

---

## 1. 记忆：把"上下文成本"当成一等公民

### 机制（VERIFIED）

- **两条注入通道，且都避开系统提示词前缀**：Agent Memory 的 summary 不进 developer instructions，而是在新 native Session 或 compaction 后的第一条输入上作为隐藏消息追加；只读记忆文件经 Context View 投影。这样不破坏静态前缀缓存。见 `agent-features/agent-memory/feature.ts:L40-L48、L97-L114、L118-L135`。
- **激活时一次读取，不在每轮前重读或遍历文件**；共享 Coordinator 跨 Context 按成功 Meta Run 计数，默认每 10 次成功 Run 触发提取，compaction 时也唤醒。见同文件 `L78-L88` 与 `apps/node-services/src/agent/AGENTS.md` 的 Agent Memory 段。
- **自适应字节预算**：输入上限 400KB、记忆上限 200KB；按 context window 的 50% 估算，普通模型 3 bytes/token，≤128K 的受限窗口用 1.5 bytes/token 以照顾非 ASCII/JSON；提取记录另有 250KB 上限。见 `agent-memory/coordinator.ts:L55-L103`。
- **有损裁剪有优先级**：记忆超预算时按 `##` section 从新到旧保留，丢弃的旧段留明确标记；单条历史记录按 2000→0 字符逐级裁剪；不切断代理对。见 `coordinator.ts:L159-L227、L238-L316`。
- **不强迫小窗口删库**：已有记忆大于新窗口预算时，允许在旧体量上只增加有限空间，避免切到本地小模型触发反复校验失败/强制删除。见 `coordinator.ts:L105-L120`。
- **合并是 section 级结构化编辑**：只允许 replace/add/delete，重复编辑同一 heading、add 已存在、content 私开新 section 等直接拒绝；未触碰文本逐字节保留。见 `agent-memory/sections.ts:L48-L115`。

### 反例与边界

- 记忆**检索**本身仍是 F-6 的 Postgres 关键词/全文检索（tsvector + CJK bigram），没有向量/rerank；本轮没有发现新的语义召回层。
- 提取是"每 10 次成功 Meta Run"的批量维护，意味着新事实进入长期记忆有实际滞后；单次会话主要依赖 native history。
- 预算与裁剪规则非常细，但它们保证的是"放得下、不破坏文件"，**不保证留下的是最相关内容**；按 section 新旧保留只是代理指标。
- F-3 的基准结论仍成立：记忆层对答题/任务表现的边际贡献没有被全量对照测出。机制成熟 ≠ 记忆有效。

### 测试

`coordinator.test.ts` 48 例、`sections.test.ts` 13 例本次实跑全过（见 §6）；另有 projection/client/services/executor-composition/instructions 等测试文件。

---

## 2. Tool 路由：用 CLI 吸收命令爆炸，用动态搜索接外部 SaaS

### 机制（VERIFIED）

- **核心选择是"teamhub 是 CLI，不是一个工具"**：模型通过 shell 执行 `teamhub <domain> <action> --help`，每次调用由 TeamHub 重新做权限校验；帮助是静态目录，不代表当前授权。见 `prompt/meta-instructions.ts:L185-L196`、`prompt/context-instructions.ts:L218-L244`。
- 这使模型只需学"如何查 help + 如何传参"，不必把上百个业务操作的 JSON schema 全部塞进上下文；同时把授权留在服务端，而不是依赖工具列表隐藏。
- **写操作有操作 ID 幂等语义**：未知结果后用同一 `--operation-id` 重放，TeamHub 返回原结果；外部 Composio 写则明确"结果未知不得盲目重发，先到外部应用核对"。见 `context-instructions.ts:L174-L176、L231-L236`。
- **一等 connected apps**（Gmail/Outlook/Feishu Mail/日历/GDrive/Slack/Notion/Figma 等）有专用命令；其余应用走 `teamhub apps search` → `apps execute`。见 `meta-instructions.ts:L176-L183`。
- **动态工具发现的服务端实现相当谨慎**：每次创建全新的 discovery session，避免吊销/换号后的陈旧路由；auto 为空时用 `tool_search` 策略再试一次；畸形 200 不得被当成"无工具"；候选只取 primary/related + schema-only，随后逐个 `GetTool(latest)` 解析**当前具体版本与完整 schema**，并校验 toolkit 来源、弃用状态、版本格式和输入 schema；发现阶段绝不执行动作。见 `apps/teamhub/internal/composio/tool_search.go:L45-L107、L111-L159`。
- **本地执行面**：Computer Daemon 经 Runner Gateway/MCP 暴露本地工具，审批与命令解析沿用 F-5 的协作式链路；本轮未重复深挖。

### 反例与边界

- **没有确定性的"请求→工具"路由器**：是否查 help、是否 `apps search`、选哪个工具，仍由模型根据提示词和搜索结果决定。服务端只保证发现过程安全和权限真实，不保证选得对。
- CLI 路线把大量成本转成 shell 语法纪律：单引号/双引号、`$`、多行文本走 `--file`、Windows/PowerShell 差异、禁止链式命令等规则在 full/compact/minimal 三档重复出现。模型一旦不遵守，可能触发审批或参数错误。
- 提示词明确教导"单独执行 teamhub 命令，不要与 `cd/mkdir/;` 串联，否则会进审批"——这是在**塑造模型行为以适配审批分类器**。它提高自动放行率，但也说明审批边界依赖命令文本可解析（与 F-5 一致）。
- Composio 搜索质量、`apps search` top-k 是否满足真实任务，仓内无命中率评测。

---

## 3. Skill 路由：不可变版本 + 摘要渐进披露，选择仍靠模型

### 机制（VERIFIED）

- **资产治理强**：`skills/builtin/` 下 20 个唯一 skill、67 个 `SKILL.md`（含历史版本）；`catalog.yaml` 声明 skill_id、bootstrap 版本、默认 Agent 类型与全部 manifest。已发布版本目录禁止原地修改，由 `check-builtin-skill-immutability.sh` 强制。见 `skills/AGENTS.md:L1-L31`、`skills/builtin/catalog.yaml`。
- **分发有完整性校验**：Context View 以内容 manifest 的 SHA-256 命名，manifest 列出每个 skill 的 TeamHub 包 manifest 与 digest；Daemon 拉包、验 digest、只读投影到工作区；Agent Service 不存 skill 字节。见 `apps/node-services/src/agent/AGENTS.md` 的 Context View 段。
- **普通会话是模型驱动匹配**：提示词要求"有人明确要求或实际任务匹配时才用 skill；共享关键词不算匹配"，小话/问候不要加载。见 `meta-instructions.ts:L56`。
- **Task 委派的 skill 是确定性的**：`task create --skill` 所选版本进入 Execution Context，brief 与 `<skill-reminder>` 明确要求先读每个 `SKILL.md` 再开工。见 `prompt/environment-knowledge.ts:L160-L176`、`context-instructions.ts:L155-L159`。
- **小上下文窗口有专门索引**：Pi 在 ≤32K 窗口（或 disable micro-prefix 时 ≤16K）不展开完整描述，而生成紧凑内联索引：总预算 1500 bytes/375 tokens，单条 hint ≤160 runes；按 hint 长度排序分配剩余份额后再按名字排序，避免长 hint 挤占；索引放在静态前缀结束标记之后以保持 KV 对齐。见 `apps/computer/local-daemon/internal/provider/native/pi_skills.go:L16-L31、L58-L120`。

### 反例与边界

- 20 个 skill 规模尚不需要向量路由；当前没有 embedding/检索式 skill router 是合理的，但也意味着**没有可度量的路由层**：触发率、误触发、漏触发、读了 SKILL.md 后的遵从率都没有离线集。
- 默认 Agent 类型只决定 bootstrap/装配，不等于运行时一定会被使用；用户后装 skill 的描述质量直接影响选择。
- 版本不可变是优点，但"何时升级用户已有 Agent 的 skill 版本"是产品策略；本轮未验证升级/回滚 UI 与实际生效路径。

---

## 4. 规划：没有独立 plan 引擎，规划外包给 Runtime，长任务靠委派

### 机制（VERIFIED）

- 在 `src/agent` 内检索 `todo/plan_steps/planning/task_plan`，除提示词中的"planning"措辞外**没有发现 harness 级 plan/todo 状态机**。Claude/Codex/Pi 自身可能有内部计划工具，这属于 Runtime 能力，不在本仓控制内。
- 长任务的主要结构是 **Meta → AlterEgo 委派**：一个 Task 一个独立会话/工作区，最多 10 个并行；AlterEgo 不能读 Room、不能给人发消息，brief 必须自包含；完成/失败/审批等待会报告并唤醒 Meta；运行中可 `task send --steer`，停止保留文件与会话，之后可恢复。见 `docs/task-delegation.md:L1-L59`、`meta-instructions.ts:L133-L156`。
- 提示词提供"完成定义"：成功命令或一轮结束不等于目标完成，要验证用户最终会看到的结果；遇可恢复错误要继续解决，只有需要权限/输入/决策或用户喊停才停。见 `meta-instructions.ts:L58-L59`。

### 反例与边界

- **没有 harness 拥有的步骤级计划执行/完成判定或显式 replan 审计**；但“没有持久化结构化计划”的说法过强：`plan.updated` 全量快照会写入 `agent_runtime_status_events`，Task 进度只取最新快照。不同 Runtime 的 plan 来源不同，Pi 是否发射仍未由活样本证实。详见 E-082。
- AlterEgo 与 Room 信息隔离是隐私/聚焦优势，但 brief 丢失关键上下文会直接导致返工；仓内没有 brief 质量检查（除了提示词要求自包含）。
- "何时委派、委派几个、是否自己做"没有确定性策略或评测；提示词甚至规定浏览器站点操作通常由 Meta 自己做，Task 启动太慢（`meta-instructions.ts:L135`），属于用规则修补委派成本的实例。
- 因此本维度应评"编排生命周期完整，规划智能未证明"。

---

## 5. 工具调用与执行反馈：本轮最强的部分

### 机制（VERIFIED）

- **唯一执行路径**：`ContextExecutor` + `RunLoop` 持有持久化 Local Run 队列、活动执行、steer、取消；配置/Runtime 变更整体替换 executor。见 `apps/node-services/src/agent/AGENTS.md` 的 Run loop 段；`run-loop.ts` 3155 行。
- **启动与会话恢复有分类和上限**：Local Run 启动最多 2 次尝试（`run-loop.ts:L234`）；`session_not_found`/`context_too_long` 会清 Runtime Session 并以新会话+最近消息/导出 transcript 恢复；`context_too_long` 只在已有实际进展（工具调用/文件变更/已确认 steer）或曾 yield 时恢复，每 Run 最多 3 次，零进展的新会话立即失败，避免死循环（AGENTS.md，机制描述与源码常量一致）。
- **回复闭合（reply closure）是产品级机制**：Stop hook 在 Room 中有人等待时最多阻止一次停止，要求模型发可见回复；hook 未确认时，Run 结束前再查 TeamHub 持久化回复状态，区分 `reply_undelivered`（有写失败）与 `reply_not_sent`（无写失败）；Task 报告等私密唤醒也有对应检查。见 `room-reply-guard/feature.ts`、`run-loop-stop-hook.test.ts` 与 AGENTS.md 的 Room reply 段。
- **状态反馈细粒度**：queued/loading_local_model/yielded/working、queue_ahead、compaction recovery activity、后台工具等待租约等都有事件与降级路径；状态更新批量（上限 50/批、1024 待处理）并有旧 TeamHub 字段剥离。见 `run-loop.ts:L234-L239` 与 AGENTS.md。
- **工程回归网**：feature hook 时序有 golden traces（`tests/agent/__golden__/executor-hook-trace`），结构变更必须同步；默认测试使用确定性 provider/fake model calls，不调用活模型。`tests/agent` 下 148 个测试文件。

### 反例与边界

- **run-loop 是 3155 行的 god module**，且 AGENTS.md 用极长段落描述版本门禁、恢复分支与状态降级——这是生产经验的沉淀，也是认知与回归负担；F-10 的"特性闸军备竞赛"在这里最集中。
- 回复守卫依赖 Runtime 支持 Stop hook；旧 Daemon/不接 hook 的 Runtime 只能靠事后查询，且 F-5 的协作式审批边界不变。
- 默认测试不调用活模型，所以**工具调用参数正确率、恢复后模型是否按新上下文行动、提示词遵从率都不在测试内**；确定性测试只能证明编排逻辑。
- 本机 Node v22.22.2，而仓库要求 ≥26.5（测试有 engine warning）；本次结果可作信号，不能替代受支持环境的完整 gate。

---

## 6. 本次实跑验证

| 命令 | 结果 |
| --- | --- |
| `vitest run --project agent`：agent-memory/sections、coordinator、prompt | 3 files / **63 tests passed** |
| `vitest run --project agent`：context-instructions、room-reply-guard、run-loop-stop-hook | 3 files / **119 tests passed**（context-instructions 含 `it.each` 展开，远多于源码中的用例行数） |
| `go test ./internal/provider/native/ -run 'Skill|Prefix'`（computer/local-daemon） | **ok** |

合计 182 个 TS 用例 + Go native 聚焦测试通过；未跑完整 agent 套件、未跑活模型、未跑 E2E。测试前按锁文件执行了 `pnpm install --frozen-lockfile --prefer-offline`（切 main 后 patchedDependencies 变化，属正常同步）。

---

## 7. 与 08_findings 的关系及建议的下一步

新增 **F-14**：harness 的执行可靠性成熟度高，路由/规划/记忆的决策质量缺少评测。它不推翻 F-1~F-13，而是解释它们：F-3（记忆不可归因）、F-5（协作式安全）、F-10（版本闸）、F-11（重套件少进 CI）、F-12（前端 god module）分别对应本评估的记忆、审批、复杂度与回归面。

若继续尽调，按性价比排序：

1. **建 harness 路由评测集**（最高优先）：100~200 条脱敏真实请求，标注期望行为（不加载 skill / 加载哪个 / `apps search` / 委派 Task / 只需回复 / 需要审批），在同一模型上测 skill 与 tool 选择的 precision/recall、是否多余查 help、是否错误委派。这是当前最大的证据空白，也可直接服务产品。
2. **固定任务集的执行轨迹评分**：选 20~30 个多步任务，记录工具调用、失败恢复、最终交付、重复写、回复闭合；注入一次 gateway 断连/会话丢失，验证恢复后行为。比继续读代码更能区分"机制存在"与"模型真的会用"。
3. **记忆 A/B（同模型、同任务，而非 LoCoMo 答题）**：memory on/off × 提取延迟，指标为任务完成率、返工次数、重复询问个人事实次数。
4. **提示词消融与分档实测**：量化 full/compact/minimal 的实际渲染 token、前缀命中率与任务成功率；当前只验证了分档逻辑和测试，没有效果数据。
5. **run-loop 复杂度专项**：不建议无目标重构；先统计各恢复分支的测试覆盖与近 90 天 fix 提交分布，再决定是否拆分。
