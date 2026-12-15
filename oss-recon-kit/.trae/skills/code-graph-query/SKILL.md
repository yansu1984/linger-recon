---
name: code-graph-query
description: Day2-3：使用 Codebase Memory MCP（代码知识图谱）做可查询的调用链与影响面分析。
---

# code-graph-query

## 前置

按 mcp/mcp.json.example 配置并在 Trae 的 MCP 面板启用；先对仓库建立索引。若 MCP 不可用，退化为 rg + dep-graph 结果。

## 步骤

1. 对 research/00_questions.md 的技术问题，逐条用图谱查询：定义、被谁调用、调用了谁、路由→handler→存储。
2. 每次查询把“问题/查询/结果摘要/用 rg 或打开文件复核的结论”记录到 research/06_graph_queries.md。
3. 图谱结果只是线索：任何进入 EVIDENCE_LOG 的结论必须用源码行号复核。
4. 产出：关键符号索引（research/06_symbol_index.md）与 3 张影响面表（改 X 会影响哪些模块/测试）。
