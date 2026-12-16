---
name: recon-router
description: 高阶入口：按研究任务类型路由到合适的 workflow、skill 组合与 playbook。首次接触仓库或任务目标不明时先走这里。
---

# recon-router

## 何时使用

- 只知道"要研究这个仓库"，还没有明确切入点；
- 已有明确问题，需要决定用哪些 skill、按什么顺序做；
- Day1 侦察完成后，需要把 00_questions.md 的问题分派到任务型 playbook。

## 路由规则

1. 记录任务目标与约束（时间盒、只读/可运行、关注面）到 research/00_meta.md。用户要求 loop、自主推进、减少确认，或已有多个相互独立的待查问题时，直接路由到 `orca-loop` + `workflows/orca.md`，不要逐项请示是否继续。
2. 尚无系统地图 → 先执行 skill `repo-recon`（Day1 基础包），再路由。
3. 把研究问题映射到任务类型（一个问题可属多类，按证据搜索路径最短者排序）：

| 任务类型 | 信号词 | playbook / 主 skill |
| --- | --- | --- |
| 权限与安全边界 | 认证、密钥、审批、沙箱、外部副作用 | playbooks/security.md + trace-card + skeptic |
| 可靠性与状态一致性 | 失败恢复、并发、覆盖、回滚、幂等 | playbooks/reliability.md + trace-card + hypothesis-bench |
| 性能与资源 | 热路径、配额、吞吐、延迟、降级 | playbooks/performance.md + hotspot-scan + hypothesis-bench |
| 集成与契约 | 对外 API、协议兼容、生成代码、版本迁移 | playbooks/contracts.md + dep-graph + code-graph-query |
| 采用与运维风险 | 安装、升级、混合版本、单机持久化 | playbooks/adoption.md + repo-recon 安装步骤 + hypothesis-bench |

4. 不确定类型时按 Day 工作流兜底：Day1 `workflows/day1.md` → Day2-3 `workflows/day2-3.md` → Day4+ `workflows/day4plus.md`。
5. 每个 playbook 的执行记录统一进 EVIDENCE_LOG；实验遵守 project_rules.md 第 10 条的沙箱要求。

## 产出

research/00_meta.md 追加"任务路由"小节：任务类型、选定的 playbook/skill、理由、预期证伪条件。