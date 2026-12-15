---
name: dep-graph
description: Day2-3：生成精确依赖图与循环依赖报告（JS/TS、Python、Go 自动探测）。
---

# dep-graph

## 步骤

1. `bash scripts/dep_graph.sh` 自动探测语言并调用：
   JS/TS→dependency-cruiser；Python→pydeps；Go→`go list -deps`/`go mod graph`。
2. 输出到 research/05_graphs/（.dot/.svg/.json）。
3. 分析：扇入最高模块（核心/风险）、循环依赖、跨边界违规（如 UI 直接依赖存储）、孤立模块。
4. 将图中的“真实依赖”与 01_system_map.md 的“声称架构”对比，差异写入 EVIDENCE_LOG（类型 DOC-CODE MISMATCH）。
5. 输出 research/05_dependency_findings.md。
