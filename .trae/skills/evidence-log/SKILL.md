---
name: evidence-log
description: 维护证据日志（始终启用）：记录、校验、归档证据条目。
---

# evidence-log

## 规则

- 新判断 → 在 research/evidence/EVIDENCE_LOG.md 追加条目（templates/evidence_entry.md）。
- ID 递增 E-001…；Evidence 推荐 `path:Lstart-Lend@commit7`，也兼容 `path@commit7:Lstart-Lend`。无扩展名文件（`Makefile`、`Dockerfile`、`LICENSE`）同样受校验。
- 提交 report 前运行 `python3 scripts/verify_evidence.py`：检查文件存在、行号范围、必填字段；`--repo <被研究仓库>` 与 `research/00_meta.md` 的 `source_repo:` 支持 split 工作区按 `@commit` 回查。新条目建议加 `--require-commit` 强制固定锚点。
- 状态机：UNVERIFIED → PARTIAL → VERIFIED；被反例推翻 → REFUTED（保留，不删除）。
