# 独立 judge 交叉判分结果（2026-12-03）

## 实验设计（控制变量）

| 变量     | 原判分                       | 交叉判分                                   |
| -------- | ---------------------------- | ------------------------------------------ |
| Rubric   | AMB `GENEROUS_LOCOMO`        | **同一 rubric，逐字相同**                  |
| 判分模型 | `openai/gpt-5.6-luna`        | `qwen3.8-27b`                              |
| 端点     | gateway `127.0.0.1:30000/v1` | `http://127.0.0.1:30000/v1`（key `dummy`） |
| 答案     | product-3rounds 全部 42 条   | 同 42 条，未重跑答题                       |

**只换判分模型，rubric 固定**——这是干净的独立 judge 实验。
早期草稿误用云 pilot 中文 rubric（缺 "be generous with your grading" 条款），
已修正并记为纪律 6。

## 实测结果

| Arm       | 题数 |    原判正确 |  独立判正确 |               一致 |
| --------- | ---: | ----------: | ----------: | -----------------: |
| `none`    |   21 |   0（0.0%） |   0（0.0%） |  **21/21（100%）** |
| `product` |   21 | 12（57.1%） | 13（61.9%） |     19/21（90.5%） |
| 合计      |   42 |          12 |          13 | **40/42（95.2%）** |

按轮次：

| Arm            | R1  | R2  | R3  |
| -------------- | --- | --- | --- |
| product 原判   | 5/7 | 3/7 | 4/7 |
| product 独立判 | 5/7 | 4/7 | 4/7 |

## 三个关键发现

1. **换 judge 模型只移动 4.8 个百分点**（product 57.1% → 61.9%）。
   这远小于之前实测的**同模型重跑波动**（42.9%–71.4%）。
   **推论：42.9–71.4% 的波动主要来自答题/推理过程，不是 judge 模型。**
   这比"judge 有偏差"更精确——把嫌疑从判分层移到了答题层。

2. **唯一分歧题 `conv-26:88`（product R2，type 4）**：原判错、独立判对。
   独立 judge 的理由是"答案触及 gold 的 creating a family 话题"——
   正是 `GENEROUS_LOCOMO` 要求的宽松判定。说明 gpt judge 在这题上偏严。

3. **唯一 invalid 题 `conv-26:39`（product R3）**：就是之前那个翻转题，
   这次 judge 返回空 content（reasoning 吃光 token，`invalid=1`）。
   **同一题在不同次运行中以不同方式不稳定**——再次实锤非确定性。

## 证据纪律

- 本结果 = **VERIFIED**（42 条全量交叉判分，0 网络错误，1 invalid 如实标注）。
- 局限：qwen3.8-27b 相对**答题模型**（gpt）独立，但也是复用 prepared state 的
  **生成模型**（commit `a35e409`）——相对记忆内容生成者不独立，属较轻的自评偏差。
- 不得写成"Linger 正确率 61.9%"；必须带口径：
  "同一 AMB rubric、独立 judge qwen3.8-27b 下 product 61.9%"。
- 41 条 `correct_independent` score 已注入 NDJSON（223 条事件 = 182 原始 + 41 新增），
  原 `correct` score 42 条未覆盖。

## 产物

- `research/07_bench/independent_judge.py` — 交叉判分 + 注入脚本。
  支持 `--from-judgments` 复用已有判分结果（判分贵、注入便宜，两者解耦）。
- `/tmp/independent-judgment.jsonl` — 42 条逐题判分明细（含 orig/indep/relation/reason）。
- `/tmp/langfuse-with-independent.ndjson` — 223 条事件，双 score。
- `2026-12-03-evidence-discipline-and-next-steps.md` — 新增纪律 6，B1/B2 状态更新。

## 待办更新

- [x] B1 独立 judge 模型确定并验证
- [x] B2 全量交叉判分（42 条）
- [x] B3 分歧分析（本报告）
- [~] B4 score 注入 Langfuse（NDJSON 层已完成，待 server 部署后推送）
