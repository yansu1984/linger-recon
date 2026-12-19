# Workflow Panel：竞赛、分工与对抗审查

借鉴 pstack/Lauren Tan 的 `swarm`、`arena`、`interrogate` 范式，但改造成“证据研究面板”：
不多 Agent 自由聊天，不把投票当真相；每个 arm 落为 Orca 任务和可复核草稿，协调者
按证据与反例裁决。

## 何时使用

- **Swarm（分工）**：问题可拆成互不重叠的证据域，例如前端路由、Agent Run 状态机、DB schema、部署/升级。
- **Arena（同题竞赛）**：同一问题存在多种解释或方法，例如“路由失败是模型问题、描述问题还是观测问题”；需要独立候选解释。
- **Interrogate（对抗审查）**：已有高影响结论或一份草稿，需要专门寻找断链引用、样本偏差、错误单位、过度外推和遗漏反例。

不要为简单事实查找启动 panel；单上下文更快。也不要让多个 worker 写同一共享文件。

## 1. Swarm：按证据边界切片

普通批量任务即可，关键是 `scope` 不重叠：

```bash
python3 scripts/orca.py add-batch /tmp/swarm-tasks.json
# 每个任务一个目录/子系统/问题；共享 EVIDENCE_LOG 只由协调者合并。
```

每个 worker 只写自己的 `research/orca/drafts/<task>-a<attempt>.md`。若发现跨域问题，
写入 `followups`，不要越界修改别人的结论。

## 2. Arena：同题独立候选

```bash
python3 scripts/orca.py panel \
  --group routing-hypotheses \
  --mode arena --arms 3 \
  --title "解释自然措辞路由未命中" \
  --question "基于 /tmp 轨迹与产品代码，给出可证伪的根因排序；区分描述、模型选择、编排与观测口径。" \
  --rubric "引用可复核" "主动反例" "解释预测了什么额外观测" "结论不超样本"
```

执行要点：

1. 三个 arm 必须在互相看不到草稿的情况下运行；协调者不要提前透露偏好答案。
2. 每个 arm 给出：主解释、关键证据、反例/替代解释、若成立应观察到什么。
3. 全部完成后用 `orca groups` 对照；相同证据重复出现可增强可信度，但不按“3 票通过”判真。
4. 协调者写一份综合决策到决策日志：

```bash
python3 scripts/orca.py decide --phase synthesis \
  --decision "<采用/降级/追加实验>" \
  --why "<哪些证据和反例决定>" \
  --evidence "E-0xx,E-0yy" --result "<后续任务或报告位置>"
```

5. 若分歧来自事实不清，生成新的测量/实验任务；若只是措辞差异，合并为一个结论并保留分歧说明。

## 3. Interrogate：独立对抗审查

```bash
python3 scripts/orca.py panel \
  --group E081-review \
  --mode review --arms 2 \
  --title "审查 E-081 路由 pilot" \
  --question "审查 research/evidence/EVIDENCE_LOG.md 中 E-081 的样本、计数、引用、取消处理和外推边界。" \
  --rubric "每个数字可追溯" "引用行号有效" "失败/取消没有被隐藏" "限制具体而非套话"
```

Reviewer 只报告可复现缺陷和证据路径；不允许为了显得有产出而制造分歧。协调者验收：

- 缺陷成立：`orca reopen <task> --reason "<具体修正>"`，必要时新增修正条目；已合并证据保持 append-only。
- 缺陷不成立：在决策日志记录驳回理由和证据，不修改原始条目。
- 需要新实验：进入下一轮 Orca，而不是在审查任务中无限扩展。

## 4. 出口

```bash
python3 scripts/orca.py gate --verify --require-commit
```

`gate` 检查队列清空、草稿合并、失败/阻塞是否显式接受、最少证据数和证据校验器。
若本轮包含测量数字，协调者还必须对照 `templates/measurement_checklist.md` 做最终审计。

## 与 pstack 的差异

- pstack 的 arena 常用来比较多个实现/模型并选优；研究面板比较的是解释、证据链和实验设计，最终仍以可复核证据为准。
- pstack 面向代码 PR、验证 skill 和自动修复；oss-recon-kit 面向公开研究证据，因此更重视来源分级、反例、脱敏和 append-only 证据日志。
- 不引入 pstack 的 40+ skill 命名空间或商业/托管工作流；只吸收“独立候选、对抗审查、显式出口、决策留痕、重复错误机械化”的范式。
