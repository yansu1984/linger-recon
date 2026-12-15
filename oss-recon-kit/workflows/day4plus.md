# Workflow Day4+：假设验证与 benchmark

先从 `00_questions.md`、`05_dependency_findings.md` 和 03_hotspots 的交叉点生成
5 个高杠杆假设；每个假设必须能写出预测、证伪条件和证据搜索路径。下面的主题只是
示例，应按被研究仓库替换，不要照搬。

通用主题生成器：

- **核心价值**：产品声称的关键能力由哪个机制实现？输入、更新频率、失效条件是什么？
- **数据与记忆**：事实/状态如何抽取、去重、冲突处理、过期、权限隔离、纠正与删除？
- **执行与权限**：外部副作用的授权、审批分级、审计、回滚和沙箱边界在哪里？
- **协作与一致性**：多 agent/多用户共享状态如何并发控制、处理覆盖冲突与失败恢复？
- **自动化与反馈**：主动行为或策略如何从反馈学习，如何评估误学习、收敛和回滚？
- **资源与调度**：前后台任务、模型/算力配额、降级与背压策略如何实现？

示例：某 personal-agent 项目曾使用 H-Memory / H-Exec / H-Teams / H-Proactive /
H-Sched 等主题；若目标项目没有对应模块，直接删除并换成它自己的收入、分发、
协议或迁移风险假设。

```
对每个假设：skill hypothesis-bench → benchmarker 实验（或 NOT_RUN）→ skeptic 反例 →
更新 EVIDENCE_LOG → 汇总 07_hypotheses.md。
最后：skill sensing-report 生成 08_sensing_report.md。
```

竞品对比：选择与目标项目真实可比的两到三条赛道，写入 research/09_competitive.md；
每个外部数字注明出处、版本和是否独立复核。

收尾复盘（每轮研究结束必做）：按 templates/retro.md 写 research/11_retro.md
（编号按项目现有序列顺延），统计 EVIDENCE_LOG 状态分布、复盘被推翻的判断与
扇出必要性；把"下轮改进"中涉及规则/playbook/kit 本体的项落实为具体修改。
