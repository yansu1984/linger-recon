# Workflow Day1：系统地图 + 3 条 trace + hotspot（约 8h）

粘贴给 Trae（或说“执行 workflow day1”）：

```
按顺序执行，每步产出文件后再进入下一步；遵守项目规则。
S1 [0:00-0:30] 调用 skill repo-recon 的步骤1-3（元信息、文档侦察、入口扫描）。
S2 [0:30-1:30] 安装并运行最小 demo/测试，记录到 00_meta.md。
S3 [1:30-2:30] 并行派出 subagent：cartographer / test-mapper / git-archaeologist，
   各返回摘要；你整合为 01_system_map.md 与 00_questions.md。
S4 [2:30-3:30] skill hotspot-scan，产出 03_hotspots.md。
S5 [3:30-6:00] skill trace-card：最常见/最复杂/最危险各一条。
S6 [6:00-7:00] 派 skeptic 对 S3-S5 的结论找反例。
S7 [7:00-8:00] 写一页 research/01_architecture_brief.md，并列 Next 3 deep dives。
结束前运行 python3 scripts/verify_evidence.py；新建日志可加 --require-commit，存量日志先补齐旧条目锚点。
```

验收：能不看文档画出组件与数据流；能讲清一条主请求；有 hotspot Top15；EVIDENCE_LOG ≥ 20 条。
