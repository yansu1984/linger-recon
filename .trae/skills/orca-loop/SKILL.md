---
name: orca-loop
description: 自主连续研究循环（Orca 模式）：把问题拆成有界任务，少量并行 worker 各自写草稿，协调者独占证据日志并按完成事件合并；用户要求“orca/loop/自主推进/少问/别逐步确认”或任务可拆成独立证据问题时使用。
---

# orca-loop

把“研究一点、汇报、等用户指示”改成一个有预算的闭环：

```text
plan → enqueue → claim → worker draft → completion event
     → coordinator validate/merge → replenish → synthesize → stop
```

脚本只维护状态，不调用模型。Agent 负责判断；**协调者是共享研究文件的唯一写者**。

## 1. 启动（默认不再征求逐步同意）

1. 读取 `.trae/rules/project_rules.md`、`research/00_meta.md`、`research/00_questions.md` 和已有 findings/evidence，避免重复劳动。
2. 从现有问题树生成首批 **4–8 个**相互独立的任务；只有边界清楚、证据路径不重叠时才并行。默认同时运行 **2–3 个 worker**，不是越多越好。
3. 初始化并入队：

```bash
python3 scripts/orca.py init --goal "<本轮可交付目标>" --max-tasks 40 --max-minutes 120
python3 scripts/orca.py add-batch /tmp/orca-first-batch.json
python3 scripts/orca.py list
```

批量文件格式（也可逐条 `add`）：

```json
{
  "tasks": [
    {
      "title": "一句话问题",
      "question": "要回答的具体判断；列出已知线索、搜索范围和证伪条件",
      "role": "tracer",
      "scope": ["src/path/", "tests/path/"],
      "depends_on": [],
      "priority": 10,
      "max_minutes": 20
    }
  ]
}
```

4. 每个任务只回答一个问题。`scope` 是建议起点而非通读清单；`depends_on` 只用于真正的证据依赖。后续发现的新问题可在 `complete --followups` 中入队，且消耗同一任务预算。

## 2. Worker 合同

领取后可运行 `python3 scripts/orca.py worker-prompt <task>` 生成包含 token、草稿路径、反馈和纪律的完整提示，直接交给 subagent。

给每个 subagent 的提示必须包含：完整任务 JSON、仓库/commit、`source_repo`、状态目录、claim token、draft 路径和以下纪律：

1. 只回答该任务；先读最近入口/测试/文档，不整仓通读。需要其他问题的答案时，写入 followup，不扩大当前任务。
2. **不得修改** `research/evidence/EVIDENCE_LOG.md`、findings、questions、report 或其他 worker 的草稿；只写分配给自己的 draft。
3. 草稿严格使用 `templates/evidence_entry.md` 的全部字段，标题写 `### E-DRAFT <判断> @commit7`。必须主动写 Counter-evidence；未运行的实验写 `NOT_RUN` 和原因。
4. 草稿默认会公开：不得写入 cookie、token、密码、私人代理、内网地址或无关个人信息；本机绝对路径只在复现确有必要时保留，否则泛化。
5. 超过任务时间盒就收敛为 PARTIAL/NOT_RUN，不继续“再看一眼”。长实验先确认无副作用、无生产凭据。
6. 执行：

```bash
# 长任务期间续租（默认租约 = max_minutes）
python3 scripts/orca.py heartbeat <task> --token <token>

# 成功：draft_path 中恰好一个 E-DRAFT 块
python3 scripts/orca.py complete <task> --token <token> \
  --summary "<≤200 字结论>" --followups /tmp/<task>-followups.json

# 无法完成：必须给原因；不要写虚假的 done
python3 scripts/orca.py complete <task> --token <token> \
  --status blocked --reason "<缺什么/卡在哪里>"
```

`followups` 文件是任务对象数组；没有新问题就省略。worker 不再派生 subagent。

## 3. 协调者循环（通知驱动，不轮询）

在 Trae 中优先用后台 Agent 的完成通知；不要 sleep 或反复查询进程。收到任一完成通知后执行一个增量回合：

```bash
python3 scripts/orca.py reap                 # 只回收过期租约；未过期的长任务别动
python3 scripts/orca.py merge --require-commit
python3 scripts/orca.py status
python3 scripts/orca.py list
```

然后：

1. **验收**：merge 会检查必填字段、标题和 `path:Lstart-Lend@commit` 行号。验证失败时日志不变；阅读错误后 `reopen <task> --reason "<具体修正>"`，让 worker 下一 attempt 修复。需要人工阅读草稿时只看被引用段落，不通读所有原始轨迹。
2. **去重与综合**：若新证据与已有条目重复，不新增结论；可在 findings 中合并引用。冲突证据保留双方，不删除 REFUTED 条目。
3. **补位**：有空槽且存在 ready 任务时立即启动新 worker；优先高 priority、解除依赖和能证伪当前主判断的任务。
4. **再规划**：每完成一小批（约 3–5 个任务）更新一次 `00_questions.md` / findings 的状态，并决定是否从结果生成 followup。不要为了凑满预算制造低价值任务。
5. **等待**：没有可启动任务时，可在非 Agent 宿主中使用事件阻塞等待：

```bash
python3 scripts/orca.py status                # 取 cursor
python3 scripts/orca.py wait --after <cursor> --timeout 300
```

   FIFO 有写入者时由事件唤醒，超时仅作为兜底；不要写高频轮询脚本。

6. **崩溃恢复**：协调者或 worker 中断后，原状态仍在。重新进入本技能，执行 `status`、`reap`、`merge`，继续未完成任务。已合并条目有 `orca:task` marker 和 receipt，重复 merge 不会重复编号。已合并证据只能通过新的修正条目纠正。

## 4. 自主决策边界

**不要询问**：任务拆分、优先级、搜索路径、使用哪个已有 skill、草稿是否需要返工、是否把无价值 followup 关闭、报告措辞、在多个等价方案中选择。自行选择更保守、可逆的方案，并在任务/报告中记录假设。

**立即暂停相关任务并告知用户，同时继续其他不依赖它的任务**，只有：

- 需要新的凭据、账号、授权或交互式登录；
- 将执行破坏性/不可逆操作、对外发送内容、产生费用或修改被研究仓库之外的重要状态；
- 涉及生产数据、隐私、法律或安全敏感操作；
- 目标本身矛盾，且不同解释会导致不可逆或显著不同的交付；
- 硬预算（任务数/时间/费用）耗尽，或继续必须扩大用户授权。

普通“找不到资料”“实验失败”“模型超时”不是提问理由：记录 NOT_RUN/反例，换低成本路径或停止该分支。

## 5. 停止条件与交付

满足任一条件即停止派新任务：

- `00_questions.md` 中本轮范围内的问题已有证据或明确的 NOT_RUN 原因；
- 连续两个任务没有改变任何判断，且剩余问题缺乏可执行的证伪路径；
- 达到 max_tasks / max_minutes；
- 所有剩余任务都被依赖、阻塞或授权卡住。

收尾由协调者完成：

1. `orca merge --require-commit`、`python3 scripts/verify_evidence.py --require-commit`。
2. 更新 findings/questions/report；区分 VERIFIED、PARTIAL、UNVERIFIED、NOT_RUN，写清样本与反例。
3. 输出简短总结：目标、合并的 E 编号与判断、失败/阻塞、主动做出的假设、剩余最高价值问题、预算消耗。
4. 只有用户明确要求时才 commit/push；公开仓库还要检查原始草稿、日志和报告中的凭据与隐私。
