---
name: sensing-report
description: 汇总证据生成 sensing report：判断、机制、证据、风险、观察指标。
---

# sensing-report

## 步骤

1. 先运行 `python3 scripts/verify_evidence.py`，修复失效引用；split 工作区加 `--repo <path>`。
2. 仅基于 VERIFIED/PARTIAL 条目写作，按 templates/sensing_report.md 结构。
3. 每个 Executive judgment 含：判断、关键证据 id、置信度、最强反例、会推翻它的观察。
4. 禁止：模块清单式架构复述、无证据的形容词（“强大”“先进”）。
5. 单列：官方宣称 vs 代码现实 对照表；Leading indicators；建议的下一步实验。
   产出 research/08_sensing_report.md
