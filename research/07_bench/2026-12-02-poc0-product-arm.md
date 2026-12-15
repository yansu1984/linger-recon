# POC-0 product 臂结果 @2026-12-02

## 状态：VERIFIED（product 臂跑通）；证伪结论为 STRONG SIGNAL（样本量受限，见「局限」）

## 一、运行配置（可复现）

| 项                | 值                                                                                                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Checkout          | `045725d4199947d61261d3175979dc0edd869087`（当前工作 checkout）                                                                                                             |
| Plan              | `locomo-validate7`（7 题，1 history，19 夜）                                                                                                                                |
| Prepared state    | **复用** `/home/yansu/workspace/cline/linger/apps/node-services/.local/memory-benchmark/runs/locomo7-local/state`                                                           |
| State prepared by | commit `a35e409f29a22fb8aa319fd0d82280ff48632001`，模型 `qwen3.8-27b`，19 夜全部完成（12 夜 Wiki 失败被跳过，0 day-read 失败），3 Wiki pages，19 Dailies，准备耗时 3362.8 s |
| 答题 / 判分模型   | `openai/gpt-5.6-luna`（两者同源）                                                                                                                                           |
| 复用依据          | `run.ts` identity 校验只比对 `database` 与 `stages`，两者一致；`--state` 显式指定，报告头部如实标注 `History prepared by: a35e409f29a2`                                     |
| 数据库            | `mb-pg2` 容器，`127.0.0.1:54420/memory_benchmark`，133 张 TeamHub 表                                                                                                        |
| 输出目录          | `apps/node-services/.local/memory-benchmark/runs/product-{reuse,fresh,3rounds}/`                                                                                            |

## 二、结果（3 rounds，产品臂完整跑通）

| Arm                       | R1    | R2    | R3    | 均值      | 范围           | Errors | 工具调用/答 | 秒/答 |
| ------------------------- | ----- | ----- | ----- | --------- | -------------- | ------ | ----------- | ----- |
| `none`（无记忆 floor）    | 0.0%  | 0.0%  | 0.0%  | **0.0%**  | 0–0            | 0      | 0.0         | 4.4   |
| `product`（完整记忆架构） | 71.4% | 42.9% | 57.1% | **57.1%** | **42.9–71.4%** | 0      | 2.7         | 11.3  |

按题型（3 轮合并）：type1 = 66.7%，type2 = **0.0%**，type3 = 100%，type4 = 66.7%。

## 三、跨配置对照（这是真正的洞察）

| #   | 配置                                 | 答题/判分模型 | nightly 记忆层               | product 成绩                    |
| --- | ------------------------------------ | ------------- | ---------------------------- | ------------------------------- |
| 1   | 原 `locomo7-local`（另一 checkout）  | qwen3.8-27b   | 是（19 夜，12 夜 wiki 失败） | **100%**                        |
| 2   | `product-reuse`（本 checkout）       | gpt-5.6-luna  | 是（同一份 state）           | 71.4%                           |
| 3   | `product-fresh`（本 checkout，重算） | gpt-5.6-luna  | 是（同一份 state）           | 57.1%                           |
| 4   | `product-3rounds` R1/R2/R3           | gpt-5.6-luna  | 是（同一份 state）           | 71.4% / 42.9% / 57.1%           |
| 5   | `skip1`（同 checkout，无 nightly）   | gpt-5.6-luna  | **否**（`--skip-nightly`）   | `search` **100%**，`none` 14.3% |

## 四、结论分级

- **VERIFIED**：product 臂在本 checkout 上完整跑通，0 errors，3 rounds 数据齐全，可核验（`report.md` / `summary.json` / 42 份逐题 JSON）。
- **VERIFIED**：同一份 prepared state、同一答题+判分模型下，成绩在 **42.9%–71.4%** 间波动。逐题比对定位到翻转题 `conv-26:39`（type 1，reuse 判对 / fresh 判错），差异来自 **LLM-as-judge 非确定性**（judge reason 显示容差判断："mentions Sweden… even though it hedges"）。
- **STRONG SIGNAL（不可当作定论）**：在 `locomo-validate7` 这组题上，"95% 级别成绩" **不稳健**——它随答题模型（100% vs 57%）和判分随机性大幅移动。结合 #5（无记忆层 `search` 就 100%），支持早先判断：**LoCoMo 分数主要由答题模型/检索/判分口径驱动，难以归因到记忆架构本身，撑不起差异化叙事**。
- **NOT ESTABLISHED**：不能说"Linger 的 product 就是 57%"或"记忆层零贡献"——7 题样本、单一 history、模型和 judge 同源、且 state 由另一 commit 准备。这些是局限，不是结论。

## 五、局限（写进报告时必须随数据呈现）

1. **样本量**：7 题、1 history、3 rounds；仓库门槛是 `locomo-amb120 × 3 rounds`（120 题 × 多 history）。单轮 1 题 = 14.3%，波动一个题就跨 14 个点。
2. **state 跨 commit 复用**：prepared 历史由 `a35e409f` + `qwen3.8-27b` 生成，答题在 `045725d4` + `gpt-5.6-luna` 完成。这是"复用已准备历史"（README 明示允许的 `--state` 用法），但准备与答题的模型不同，报告需标注。
3. **judge 同源**：答题与判分同为 `gpt-5.6-luna`，存在自评偏差；且 judge 非确定性已被实测证实（conv-26:39 翻转）。
4. **12/19 夜 Wiki 失败**：prepared state 中 12 夜 Wiki 生成失败被跳过（保留旧版本）——这是 `locomo7-local` 当时的运行状况，product 臂跑在这份"带伤"的记忆状态上。
5. **`none` 从 14.3%（skip1）变 0.0%（本轮）**：同为无记忆 floor 却不同，进一步说明判分口径/题目呈现对数字影响很大。
6. **未完成 amb120 正式证伪**：本轮是 validate7（smoke plan）。要给出对 95% 声称的正式证伪，仍需 amb120 × 3 rounds + 独立 judge 模型。

## 六、性能与内存（本轮实测）

| 指标                | 3-round 运行            | 1-round fresh 运行      |
| ------------------- | ----------------------- | ----------------------- |
| 墙钟                | 2:25.66                 | 0:53.75                 |
| Node 峰值 RSS       | 142,036 KB ≈ **139 MB** | 136,808 KB ≈ **134 MB** |
| 用户态 / 系统态 CPU | 0.75 s / 0.06 s         | 0.50 s / 0.05 s         |
| CPU 占比            | ~0%                     | 1%                      |

说明：模型在 `127.0.0.1:30000` 远端 gateway，RSS 仅反映 harness 本体，不含模型推理内存；瓶颈在网络往返，不在本地算力。

## 七、下一步

1. 若要把洞察做实：跑 `locomo-amb120 × 3 rounds`，并**固定独立 judge 模型**（与答题模型不同），这是报告里唯一能对 95% 声称下正式结论的实验。
2. 把本轮"跨模型 100%→57%、judge 翻转题 conv-26:39"写进报告正文，作为"记忆分数不可归因"的直接证据。
3. 若资源不允许 amb120：至少在 validate7 上跑 `--judge-model` 换成不同模型的一轮，量化 judge 口径影响。
