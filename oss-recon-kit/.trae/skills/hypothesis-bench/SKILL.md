---
name: hypothesis-bench
description: Day4+：提出可证伪假设，查证据、找反例、做 benchmark 或最小实验。
---

# hypothesis-bench

## 步骤

1. 用 templates/hypothesis.md 写 5 个高杠杆假设（见 workflows/day4plus.md 的主题清单）。
2. 每个假设：预测（若为真应看到什么）、证伪条件、证据搜索路径。
3. 查代码/测试/配置/issue/PR；至少一个反例搜索；记录 EVIDENCE_LOG。
4. 能实验就实验：写最小脚本到 research/07_bench/，记录环境（硬件、版本、commit、命令、原始输出、重复次数）。
   不能实验（缺 GPU 等）：标注 NOT_RUN 并说明如何复现，禁止编造数据。
5. 结论分级：VERIFIED / PARTIAL / UNVERIFIED / REFUTED，写入 research/07_hypotheses.md。
6. 每个假设给出“产品含义”和“竞品对比点”。
