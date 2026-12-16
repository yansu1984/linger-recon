# U10 — product 全量臂 Wiki 失败逐类归因 @2026-12-16

> 对象：E-073 记录的 86 个 night 中 69 个 Wiki 失败夜（38 provenance / 30 网关 / 1 invalid JSON）。
> 方法：三层 ground truth 交叉——4 份 checkpoint 的逐夜终态（night 口径）× product-wiki-log.jsonl 的事件账本（尝试口径）× 源仓 `@5d3a4d33` 的校验/恢复/提示词源码（机制口径）。
> 结论分级沿用 `VERIFIED / PARTIAL / UNVERIFIED`；本文件不修改任何原始产物。

## 1. 事件账本（尝试口径，非 night 口径）

`llm_wiki_generation_failed` 共 144 条，全部发生在运行日 2026-12-08：

| 类别 | 事件数 | 终态 night 数 | 说明 |
| --- | --- | --- | --- |
| Gateway unreachable / fetch failed | 59 | 30 | 每夜 attempts=2，两次均失败 |
| missing_source_coverage（候选被拒） | 81 | 38 | 81 个 run_id 各恰 1 条 rejected；38 失败夜×2 尝试=76，另 5 条落在最终成功的夜（4 个 ok 夜 attempts=2） |
| Gateway returned invalid JSON | 4 | 1 | 3 个夜重试后恢复，1 个夜终态失败 |

`wiki_candidate_rejected` 81 条中共 **728 个 issue，100% 为 missing_source_coverage**，无其他 code。每候选缺失引用数：min 3 / 中位 9 / max 20（日志 `slice(0,20)` 截断，真实值可能更高）。

**关键观测：`missing_new_source` 在全部日志中出现 0 次。**

## 2. 机制口径：missing_source_coverage 到底在校验什么

源码链（均 @5d3a4d33）：

1. `requiredSourceUrls` = **基线（已发布）Wiki 页面上现存的全部 teamhub 消息 URL**，仅剔除本次请求级 `changes.removed`（[agent-wiki-backend.ts:L1361-L1363](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/agent-wiki-backend.ts)，URL 由 [wiki-candidate-tree.ts:L196-L210](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/wiki-candidate-tree.ts) 从基线页扫描）。
2. 校验 = 对非 index 页拼接语料做**逐字面子串 `includes`**，任一 URL 缺失即记 issue（[wiki-candidate-validation.ts:L328-L339](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/wiki-candidate-validation.ts)）。
3. 该 issue **无 `page` 字段** → 永远不会进入 inherited→warnings 降级（[wiki-candidate-validation.ts:L153-L166](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/wiki-candidate-validation.ts) 要求 `issue.page !== undefined`）→ 被页面恢复机制显式跳过（[wiki-candidate-recovery.ts:L7-L23](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/wiki-candidate-recovery.ts)，`isWikiQualityWarning`）→ `assertValidWikiCandidate` 对非空 issues 直接抛错（[wiki-candidate-validation.ts:L1013-L1020](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/wiki-candidate-validation.ts)）→ 整夜失败，仅一次重试。
4. 提示词侧已给模型双向约束：重写节的引用必须在重写文本中存活，删除引用须声明该节 `removed_refs`（[prompts/llm-wiki/README.md:L88-L92]）；写入时有纠正回路点名丢失的引用并要求补回或声明（[wiki-page-template.ts:L1177、L1190-L1193](file:///home/yansu/workspace/github/linger/apps/node-services/src/llm-wiki/wiki-page-template.ts)）。

**因此本次 728 个缺失 URL 全部是"重写页面时丢失的旧引用"（保存性失败），零个是"新消息未被覆盖"（覆盖性失败）。** `missing_source_coverage` 这个名字在本运行语境下易误导——它不是新证据覆盖率检查（那是 `missing_new_source`，0 次出现）。

## 3. 逐类归因

### 3.1 网关失败 30 夜（43.5%，18.0h wiki 耗时）——环境，VERIFIED

- 59 条 fetch failed 事件全部集中在运行日 2026-12-08 单日，且同期 day_read 86/86 成功、部分夜最终 ok——与":30000 本地网关当日不稳定"一致（项目记忆硬约束：网关存在透传问题）。
- 边界（沿用 E-073 反证 b）：日志无法区分 harness/undici 超时、sglang 排队还是连接中断，不能断言服务端崩溃；但"集中于单日、与 night 内容无关"支持环境归因而非模型归因。

### 3.2 provenance 失败 38 夜（55.1%，8.8h）——模型能力为主，产品严格性放大，PARTIAL

- **模型能力方向**：提示词与纠正回路都显式要求保留旧引用（§2 第 4 条），qwen3.8-27b 在重写页面时仍中位丢失 9 个旧引用/候选。页面随夜累积、引用密度上升，27B 模型的逐字拷贝遵循是已知的弱项。
- **产品严格性放大**：丢 1 个引用即整夜终态失败；恢复机制对无 `page` 的 issue 结构性不可用；重试仅 1 次；确定性回插缺失引用（recovery 注释明确"Never infer sources"）被产品原则排除。
- **静态观察（UNVERIFIED，未证触发）**：模型自行声明的 `removed_refs` 不会把 URL 移出 `requiredSourceUrls`（后者只剔除请求级 `changes.removed`），即"合法删除"逃生门可能通不过自家校验。本次候选字节未存档，无法证明这是否是 38 夜中的实际路径。
- **分布线索（UNVERIFIED）**：provenance 失败集中在 b9b7f839（18/27 夜）与 0d63ed46（10/19 夜），网关失败集中在 3213a1d3（11/19 夜）——与"基线页面越大越容易丢引用"的假设方向一致，但 4 个 history 不构成相关证明。

### 3.3 invalid JSON 1 夜（1.4%）——通道模糊，UNVERIFIED

- 错误走 "Gateway returned invalid JSON" 通道（4 事件、3 夜重试恢复），无法区分模型输出畸形与网关截断；量小，不影响总体归因。

## 4. 对"是否重跑 product 对照"的回答

- 只修环境（网关稳定）的天花板：17 ok + 30 gw 可恢复 ≈ 47/86 夜（54.6%）仍有 38 夜 provenance 失败——**同模型下重跑 product 全量不可行**，除非 provenance 类同步解决。
- 可行路径（按 E-073 Implication 收敛，本文件给出量化依据）：① 换更强模型（保存性失败归模型）；② 放宽/修复字面校验的实验分支（严格性归产品，且 §2 第 3 条的"warning 名实不符"是现成的改造点）；③ 二者其一 + 按 history 分片断点续跑。
- 对 F-3 的含义不变且更牢：**product 全量在 qwen3.8-27b 下的失败 55% 来自模型、43% 来自环境、0% 来自新证据覆盖**——不能反推"产品记忆架构在强模型下也不行"，同样不能把本次失败当产品准确率。

## 5. 残余不确定性

1. 候选字节未存档：无法逐页 diff 缺失 URL 是"模型没写"还是"渲染形式变化"（E-073 反证 a 的 URL 渲染分支未被完全排除，但 `[[source:<raw_ref>]]` → 渲染器输出原 URL 的链路使该分支概率低）。
2. 86 夜只是 4 个有 checkpoint 的 history，非全量 272 夜的随机样本。
3. 网关失败的服务端根因（超时/排队/断连）仍不可区分。