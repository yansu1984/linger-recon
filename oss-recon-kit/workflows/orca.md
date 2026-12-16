# Workflow Orca：无人值守推进一轮研究

适用：目标可拆成多个证据问题，用户希望“loop 起来、少问、尽快推进”。它不是让多个 Agent 自由聊天，而是有任务预算、租约、草稿验收和单写者合并的队列。

启动时把下面这段作为协调者指令：

```text
执行 skill orca-loop。

目标：<本轮要回答的问题/交付物>
范围：<目录、问题树或 playbook；不确定就由你先缩小范围>
预算：最多 40 个任务、120 分钟、2–3 个并行 worker；单个任务 20 分钟。
约束：遵守 research 规则；worker 只写自己的 draft；你独占 EVIDENCE_LOG、
findings、questions 和 report 的写入。普通歧义自行决策并记录，不要逐步询问。
只有凭据/授权、破坏性或对外副作用、生产隐私、费用、硬预算耗尽才暂停并告知。

先读取已有 meta/questions/findings/evidence 避免重复，再拆 4–8 个独立任务入队。
每轮完成事件后：验收/合并草稿 → 必要时带反馈 reopen → 补位 → 每 3–5 个任务
更新问题树与 findings → 继续，直到问题闭合、连续无新信息或预算耗尽。
最后运行证据校验，给出 E 编号、结论、NOT_RUN/阻塞和剩余高价值问题。
不要自动 commit/push，除非我另外明确要求。
```

## 与其他工作流的关系

- `day1/day2-3/day4plus` 决定**研究什么、用什么方法**；Orca 决定**由谁并行执行、如何合并与持续推进**。
- 每个任务仍调用对应 skill/playbook，例如可靠性任务使用 `playbooks/reliability.md` + `trace-card`，反例任务交给 `skeptic`。
- 小规模、强顺序或单上下文即可完成的研究不必启动 Orca；直接走原 workflow，避免队列开销。
- 用户说“停”时执行 `python3 scripts/orca.py stop`。已领取任务可选择等待、`reap --force` 或保留租约；`resume` 后从落盘状态继续。

## 宿主能力不足时

没有 subagent/后台 Agent 的宿主中，不要伪造“并行”：由当前协调者逐个 claim、研究、写草稿、complete、merge。队列仍提供断点恢复、预算和证据门禁；在总结中明确实际并发度为 1。
