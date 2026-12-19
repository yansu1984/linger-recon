# 14 反思：Lauren Tan pstack 的方法与范式如何增强 oss-recon-kit

> 日期：2026-12-19。对象：Lauren Tan 的 pstack/Cursor plugins 技能包；本机核对上游 `cursor/plugins` 的 `pstack/` 目录，commit `37a77f767cd0a409a746e00bff005f6a9166d218`（2026-12-18），其 `pstack/LICENSE` 为 MIT，Copyright (c) 2026 Lauren Tan。pi.dev 包页另指向较早固定版本 `93b00b89ef425a9c1bac0d0b317dfc49c930ac99`。本文只吸收方法，不复制其技能命名空间或代码交付流程。

## 1. 结论

**可以增强，但不应把 pstack 整体搬进 oss-recon-kit。**

pstack 的中心是“编码 Agent 自主交付软件”：明确退出条件、并行 worker、同题竞赛、对抗审查、长任务决策轨迹、性能数字审计、把重复错误机械化，以及 PR/CI/验证 skill。oss-recon-kit 的中心则是“对大型 OSS 项目做可复核研究尽调”：来源分级、固定 commit、证据条目、反例、脱敏、报告和可复现脚本。两者共享 Agent harness 范式，但产物、风险和验收方式不同。

本轮已把其中最有迁移价值的部分落入 kit v0.4.0（commit `deffcac`）：

1. **显式出口谓词 + gate**：`orca init --exit-criteria ... --min-evidence N`，收尾用 `orca gate --verify` 检查队列、合并、失败/阻塞、证据数和校验器。
2. **决策轨迹 TSV**：`orca decide` 写 `research/orca/decisions.tsv`，记录关键取舍的 what/why/evidence/result。
3. **研究版 Panel**：`orca panel --mode arena|review` 创建同题独立 arm 或对抗审查 arm，配合 `workflows/panel.md`。
4. **测量审计清单**：`templates/measurement_checklist.md`，把分母、单位、累计/末轮口径、重复、环境、缓存归因和“工作是否真的发生”前置。
5. **草稿 lint 与复盘机械化**：强制标准证据字段、合法 Status、高置信 secret 检查；复盘模板新增“重复错误机械化”表。

这些不是照搬 pstack 命令，而是把它的原则翻译成证据研究队列的状态机和模板。

## 2. pstack 真正值得学的范式

### 2.1 先定义可检查的 Done，再自主 loop

`poteto-mode/playbooks/autonomous-run.md` 的第一句话是 “You own the exit condition. Define done, then drive to it without stopping.” 它要求退出条件在第一轮前就是可检查谓词：测试转绿、修复复现、所有 PR 合并、像素差为零； plateau 不是停止理由，也不能降低标准宣布胜利。

对照我们的 Orca：v0.3 已有任务队列、FIFO 事件和合并门禁，但“本轮何时算完”主要写在自然语言 goal 和协调者判断里，缺少机器可检查的最低出口。E-080~E-084 的首轮 loop 能自然结束，部分原因是只有 4 个预设任务；如果是开放研究，协调者可能为了“继续 loop”制造低价值任务，或在证据尚未合并时提前收尾。

增强：`exit_criteria` 保存研究版 Done Definition；`gate` 检查所有任务结束、草稿合并、失败/阻塞被显式接受、最低 E 编号数量满足，并可运行证据校验器。研究判断仍由人/协调者负责，脚本不把“队列空”错误等同于“问题已回答”。

### 2.2 长任务需要决策轨迹，而不只是状态事件

pstack 的 `show-me-your-work` 要求一个 TSV，每行一个决策：`ts/phase/decision/why/evidence/result`；证据是指针而不是一段散文。它明确说记录决策点和检查点，不记录每个动作；默认本地保存，只有审查者需要信任结果时才提交。

我们的 `events.jsonl` 记录任务领取、完成、合并等**状态转移**，但不记录“为什么采纳这个解释、为什么驳回 review、为什么停止某分支”。这在单轮 4 个任务时还能靠最终报告恢复，长期 loop 后会丢失关键权衡。

增强：`decisions.tsv` 与 `orca decide`，并由 `.gitignore` 默认排除整个 `research/orca/`。只有脱敏后的证据条目、汇总和必要脚本进入 `research/evidence/`。这保留了 pstack 的审计思想，也避免把含本机路径、房间 ID 或实验上下文的原始决策日志公开。

### 2.3 Swarm 之外，还需要 Arena 和 Interrogate

pstack 区分三种并行形态：

- **Partition/Swarm**：把互不重叠的切片分给 N 个 worker，最后汇总；
- **Arena/Race**：多个候选做同一任务，预先声明 first pass、rank all 或 best-of，独立输出到各自位置，再按 rubric 逐项评分、选择 base、吸收失败候选的优点；
- **Interrogate**：对抗审查者只保留能被运行或证据证明的缺陷。

我们的 Orca v0.3 主要支持 Partition：任务拆分、依赖、worker 草稿、单写者合并。它能避免共享文件冲突，却缺少“同一高风险问题的独立候选解释”和“专门找反例的 reviewer”。这正是 E-081 后需要的能力：自然路由未命中 PPT 可能是描述问题、模型选择、编排委派、取消时机或观测口径；只让一个 worker 给主结论，容易过早锁定单一叙事。

增强：`workflows/panel.md` 和 `orca panel`。Arena arm 互不可见，按预先 rubric 自评；协调者比较证据链而不是数票数。Interrogate arm 只报告可复现缺陷；成立则 `reopen` 或新增修正证据，不直接改写已合并条目。

### 2.4 数字必须先审计，再驱动结论

pstack `benchmark-checklist` 对性能数字提问：测量脚本到底计时/计数了什么、限制是否合理、是否报错、是否可重复、相关性、工作是否真的在计时区域内发生；最终数字要带单位、运行次数、范围和限制器，无法说出限制器或未检查错误/有效性时判为 inconclusive。

这恰好命中我们 E-080/E-083 的真实教训：

- 一开始把 `results-enriched.json` 里的 usage 当成每题累计输入，后来核对原始 `agent_local_runs.usage` 才确认 496,883 是 34 次模型调用的累计输入，单轮 `last.input` 约 1.45 万；
- Pi/Daemon 上报 `cacheRead=0`，但 SGLang 全局 radix cache 有非零活动；没有逐请求归因或无其他流量的前后差分，就不能断言“缓存无效”。

因此新增 `measurement_checklist.md`，把这些坑变成固定审计项：分母、分子、失败/取消/超时处理、累计 vs 末轮、重复次数、环境、缓存归因、独立产物校验和“工作是否真的发生”。

### 2.5 重复错误要机械化，而不是写“下次注意”

pstack `correct` 的方法很严格：同一错误出现两次就归类；优先改架构，其次让坏状态无法表达，再加错误信息能指导修复的 lint，再写测试，文档最后；每个新检查都要在真实历史错误上证明会失败。

我们在首轮 Orca 合并中手工规范化过 worker 草稿：加粗字段名、Status 使用非标准 `DONE_WITH_SCOPED_LIMITS`、`/tmp` 引用未归档等。它们都被协调者人工修掉了，但同类格式问题还会再出现。

增强：`lint_draft` 在 `complete` 前检查：

- 九个标准字段必须是 `- Field:` 且有非空内容；
- 不允许 `**Field:**` 变体；
- Status 必须以 `VERIFIED/PARTIAL/UNVERIFIED/NOT_RUN/REFUTED` 开头；
- 高置信私钥、Bearer/Cookie、`LINGER_SECRET_SEED=...` 模式直接拒绝。

同时在 `templates/retro.md` 增加“重复错误机械化”表，要求第二次出现的错误变成 lint、校验器、模板、自测或 gate。v0.4 集成测试覆盖了这些拒绝路径、panel 分组、decision 日志、gate 和幂等合并。

## 3. 不适合直接迁移的部分

1. **代码交付自动循环不是研究 loop。** pstack 的大量技能围绕 worktree、PR、CI、代码审查、自动修复、云端 worker 和多模型 vendor 交叉审查。OSS 尽调的主产物是证据和报告，不应让 Agent 自动修改被研究仓库、开 PR 或执行有外部影响的操作。
2. **技能数量和上下文成本。** pstack 上游 `pstack/skills/` 下有大量细粒度技能；全部装入会稀释 `recon-router` 和证据纪律。kit 应保持少量高复用原语，具体方法放在 workflow/playbook/template。
3. **多模型竞赛不能被单模型模拟。** Arena 用多个候选可以降低单次提示和轨迹随机性，但若所有 arm 都是同一个本地 qwen 模型，共同的模型偏见不会被投票消除。Panel 报告必须标注“同模型多 arm”而非“多模型交叉验证”。
4. **“Never block on the human”有边界。** 对可逆的本地研究操作应自主推进；但凭据、授权、隐私、生产数据、破坏性操作、对外发送、费用和硬预算仍需暂停。我们保留了 Orca 的授权边界，没有照搬无停顿自主。
5. **决策日志默认不公开。** pstack 允许在审查者需要时提交 TSV；我们的实验状态可能含内部路径、Room/Actor/Computer ID 和本机服务细节，因此 `research/orca/` 整体本地忽略，公开前只复制脱敏证据资产。
6. **不能把效率范式当成有效性证明。** v0.4 的自测证明队列、lint 和 gate 工作；Panel 是否提高结论质量，还需要下一轮真实 A/B 或至少同一争议问题的人工对照，不能因为引入 Arena 就声称研究更准确。

## 4. 与 oss-recon-kit 现有体系的映射

| pstack 范式 | oss-recon-kit v0.4 落地 | 仍缺 |
| --- | --- | --- |
| autonomous-run：退出谓词 + 事件唤醒 + 不停在 plateau | `orca init --exit-criteria/--min-evidence`、FIFO `wait`、`gate` | 开放问题的语义完成判断仍需协调者/人工 |
| show-me-your-work：TSV 决策轨迹 | `decisions.tsv` + `orca decide` | 收尾时对照 transcript 审计日志真实性 |
| swarm：分区并行 worker | Orca task/claim/draft/merge（v0.3 已有） | 跨任务证据去重仍靠协调者 |
| arena：同题候选 + rubric + 选择/嫁接 | `orca panel --mode arena`、`workflows/panel.md`、groups | 真实研究 arm 质量实验；跨模型 reviewer |
| interrogate：对抗审查 | `orca panel --mode review` + reopen/修正条目 | 与 skeptic agent 和证据校验器更紧的集成 |
| benchmark-checklist：数字审计 | `templates/measurement_checklist.md` | 自动化 token/缓存统计提取器 |
| correct：重复错误机械化 | `lint_draft`、secret lint、retro 表、v2 自测 | 用历史 E-080~E-084 草稿做回归语料 |
| prove-it-works / verification skill | `verify_evidence.py`、merge 前校验、`gate --verify` | 每个目标项目的一键活体验证 recipe |

## 5. 下一轮建议（按性价比）

1. **拿一个真实争议结论做 Panel 试点**：建议选“自然措辞路由未命中的主因”，3 个同模型 Arena arm + 1 个 review arm；比较它们是否找到 E-081 之外的新反例，而不是为了用 Panel 而开 panel。
2. **给决策日志做事后审计**：本轮 Orca 状态在 `research/orca/`，可在收尾时检查每个关键决策是否有 E/task/文件指针；无效行用追加修正行处理，不删除历史。
3. **把测量清单接进 token 统计脚本**：从 Pi JSONL/DB usage 自动输出分母、调用数、累计 input/output、last input、cache 字段缺失情况和原始文件 hash，减少手工口径错误。
4. **建立历史错误回归语料**：把加粗字段、非法 Status、`/tmp` 未归档引用、累计/末轮 token 混淆各保存一个最小坏例，证明 lint/checklist 能抓到。
5. **若未来接入第二个模型或云端模型**，再做真正的跨 vendor Interrogate；当前只称同模型独立审查。

## 6. 一手来源与二手材料

已直接核对：

- 上游仓库目录：<https://github.com/cursor/plugins/tree/main/pstack>
- `poteto-mode/SKILL.md`：<https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/poteto-mode/SKILL.md>
- `autonomous-run.md`：<https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/poteto-mode/playbooks/autonomous-run.md>
- `swarm/SKILL.md`、`arena/SKILL.md`、`interrogate/SKILL.md`、`correct/SKILL.md`、`benchmark-checklist/SKILL.md`、`show-me-your-work/SKILL.md`（同 commit 路径下）。

用于发现和交叉理解、但不作为唯一证据的二手材料：pi.dev 的 `poteto-pi` 包页、Barnaby Robson《On pstack》、CloudSail《Pstack Workflows》。这些文章中的具体数字和评价未进入本文结论，除非能在上游原文或我们自己的实验中复核。
