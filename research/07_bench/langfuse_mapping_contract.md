# Langfuse 接入：映射契约与决策记录（2026-12-03）

## 一、决策：事后 parse，不注入 SDK

**结论**：采用「benchmark 跑完 → parse 结构化 JSON → 生成 Langfuse 事件」路径；
不往 Linger harness 或 agent 模块注入 Langfuse SDK。

理由三条，逐条可辩护：

1. **归因纪律**：注入 SDK 会改变被测对象。读数将变成
   `Linger harness × SDK 开销 × 构念定义` 的联合产物，无法干净归因给 Linger。
   这与 `10_attribution_error_primer.md` 里的「归因错」是同一类错误。
2. **内存数据纯净**：POC 要求测的是 agent 相关进程的内存。SDK 自身占内存、
   发网络、开 buffer，会直接污染被测指标——一边注入观测器一边测被观测者内存，
   逻辑上自相矛盾。
3. **可重放、可审计**：parse 是确定性的；同一批原始数据换视角只需改脚本重跑。
   实时上报是一次性的，schema 一改就得重跑 19 夜准备（约 2 小时）。

**前提纠正**：产物不是「无组织的 log」。`answer JSON` 已是结构化对象：
`case_id / arm / round / type / question / gold / record / judgment`，
`record` 内含 `tool_calls[]`（每次检索的 query + output + seconds）、`usage`、
`seconds`、`rounds`；`summary.json` 内含各 arm 的 `rounds/mean/min/max/by_type`。
parse 是字段映射，不是信息重建。

## 二、映射契约

| Benchmark 概念      | Langfuse 对象                                                   | 字段来源                                            |
| ------------------- | --------------------------------------------------------------- | --------------------------------------------------- |
| 一份 answer JSON    | 一条 `trace-create`                                             | 顶层 + `record`                                     |
| 答题 LLM 调用       | 一条 `observation-create` (GENERATION)                          | `record.requested_model / usage / answer / seconds` |
| 每次工具调用        | 一条 `observation-create` (SPAN)，父为 generation               | `record.tool_calls[]`                               |
| judge 判定          | 一条 `score-create` (BOOLEAN, name=`correct`)                   | `judgment.correct / reason / judge_model`           |
| 独立 judge 交叉判定 | **第二条** `score-create` (BOOLEAN, name=`correct_independent`) | `independent_judge.py` 输出；不覆盖原 score         |

**分组维度（dashboard 能否出洞察的关键）**：
`arm` / `eval_round`（评测轮次 R1/R2/R3）/ `type`（题目类型）/ `requested_model` /
`judge_model` / `unanswerable` 同时写入 `metadata` 与 `tags`。
没有 tags，dashboard 只是日志查看器；有了 tags，才能按 arm 分组看消融倒挂、
按 eval_round 分组看 judge 波动、按 model 分组看跨模型对照。

**ID 策略**：`uuid5(namespace, run|case|arm|round|role)`，确定性。
实测幂等：同参数两次运行输出 SHA-256 完全一致
（`25e175cb...`）。

## 三、证据纪律（必须随数据带走）

五条纪律的完整版（规则 / 为什么 / 违反后果 / 执行检查 / 报告措辞）、
速查表，以及带前置条件与验收标准的待办清单，
统一维护在 **`2026-12-03-evidence-discipline-and-next-steps.md`**。
本文档只保留映射契约，不重复维护这两块，避免两处不一致。

## 四、脚本用法

```bash
cd /home/yansu/workspace/github/linger/research/07_bench

# 只统计，不写文件
python3 parse_benchmark_to_langfuse.py --check

# 指定 run + 带 judge 理由，输出 NDJSON
python3 parse_benchmark_to_langfuse.py \
  --runs product-3rounds \
  --include-judge-detail \
  --out /tmp/langfuse-product-3rounds.ndjson
```

**实测验证**（2026-12-03）：

- 全 runs：84 answers → 353 events，0 skipped
  （product-3rounds 42 / product-fresh 14 / product-reuse 14 / skip1 14）
- product-3rounds：42 answers → 182 events
  （trace 42 + observation 98 + score 42），文件 185 KB
- 幂等：两次输出 SHA-256 一致

## 五、下一步（未做）

见 `2026-12-03-evidence-discipline-and-next-steps.md` 第二部分待办清单
（A Langfuse 落地 / B 独立 judge / C 报告与口径统一 / D 正式证伪）。
