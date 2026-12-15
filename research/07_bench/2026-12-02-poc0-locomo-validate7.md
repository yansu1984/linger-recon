# POC-0 实测：LoCoMo validate7 消融 @2026-12-02

> 状态：**PARTIAL**（7 题 smoke plan，非 amb120 完整证伪；1 round，非 3 rounds）
> 证据纪律：以下全部为本机 `045725d4` checkout 实跑数据，原始数据存
> `apps/node-services/.local/memory-benchmark/runs/skip1/`（report.md / summary.json / manifest.json / 每题 JSON）。
> 未跑的 arm 与未做的完整 plan 一律不填数字。

## 运行配置

| 项                  | 值                                                                                                      |
| ------------------- | ------------------------------------------------------------------------------------------------------- |
| Plan                | `locomo-validate7`（7 题，1 个 history / 19 sessions）                                                  |
| 数据集              | LoCoMo `locomo10.json`，SHA-256 `79fa87e9...698ff4`（pinned，已校验）                                   |
| 接入深度            | **深度 1 的产品边界**：`room_raw` / `raw_index` / `session_facts` 跑 Linger 自己的代码                  |
| 未执行的阶段        | `--skip-nightly`：0 nights、0 Wiki pages、0 Dailies（故 `product` / `wiki` / `memory-md` 三臂**未跑**） |
| 答案模型 / 判分模型 | `openai/gpt-5.6-luna`（同一模型，judge 同源，见局限）                                                   |
| Judge 协议          | `amb-8ea4c837+longmemeval-abstention-9e0b455f`（known-answer controls 通过）                            |
| 轮次                | 1 round（仓库门槛要求 ≥3 rounds 才可判回归，本报告不判回归）                                            |

## 实测结果（真实数据）

| Arm                             | 准确率            | Tool calls/answer | 秒/answer | Prompt tokens | Completion tokens |
| ------------------------------- | ----------------- | ----------------- | --------- | ------------- | ----------------- |
| `none`（无记忆 floor）          | **14.3%**（1/7）  | 0.0               | 4.2       | 502           | 1,418             |
| `search`（Linger 原始会话检索） | **100.0%**（7/7） | 1.86              | 20.5      | 143,390       | 4,569             |

按题型（1/2/3/4）：`none` = 0 / 0 / 0 / 100%；`search` = 100 / 100 / 100 / 100%。

判分与准备的模型用量：准备 6 calls（prompt 79,507 / completion 33,974），判分 17 calls（prompt 9,711 / completion 2,832），failures 均为 0。
准备耗时 366.2 秒（19 sessions 的 daytime 三阶段）。

## 性能 / 内存（本机实测）

| 指标                     | 值                                              |
| ------------------------ | ----------------------------------------------- |
| 墙钟总耗时               | **7 分 13.5 秒**（含 366 s 准备）               |
| Node 进程用户态 / 系统态 | 1.53 s / 0.16 s（绝大部分时间在等 LLM gateway） |
| Node 进程峰值 RSS        | **171,608 KB ≈ 168 MB**                         |
| 单次答题延迟             | `none` 4.2 s；`search` 20.5 s                   |

说明：内存/CPU 仅为 Node harness 本体，**不含模型推理**（模型在 `127.0.0.1:30000` gateway 远端）。CPU 占比近 0 说明瓶颈在网络/模型，不在本地计算。

## 结论（分级）

1. **VERIFIED**：`none` 只有 14.3%，证明 LoCoMo validate7 的题目与 AMB 判分不是送分题，floor 有效——证伪实验的前提成立。
2. **VERIFIED**：`search`（Linger 自己的原始会话检索，深度 1）在这 7 题上已达 **100%**，而 Wiki / day-read / memory.md 一层都没跑（0 nights）。
3. **推论（限于 7 题 smoke）**：在这组题上，"95% 级别成绩"不需要 Linger 宣称的记忆层级 contrib；纯检索已饱和。这与此前调研判断（LoCoMo 95% 已接近行业天花板、难撑差异化）方向一致，并且这次是**本仓库实跑、非公开引用**。
4. **NOT_RUN / 未证实**：`product` / `wiki` / `memory-md` 三臂因 nightly 准备未完成而未跑；不能据此断言记忆层"零贡献"或"有贡献"——只能说在这 7 题上不跑记忆层已满分，无提升空间可测。

## 局限（写进报告必须随数据一起出现）

- **样本极小**：7 题、1 history、1 round。仓库自己的门槛是 amb120 × 3 rounds，且注明 wiki arm 单轮可差 ±5 题。本结果**不可外推到 95% 声称的证伪**。
- **judge 同源**：答题与判分均为 gpt-5.6-luna，存在自评偏差；未做独立判分模型加跑。
- **plan 非声称 plan**：Linger 对外 95% 对应的是 amb120 量级，validate7 是 smoke plan。
- **中断记录**：完整 nightly（product arm）两次尝试分别因后台进程被会话回收、工具超时中断，未产生有效 checkpoint；环境细节见 `2026-12-02-poc0-setup.md`。

## 下一步（要完成真正的证伪）

1. 在可长时间运行的环境中跑 `locomo-amb120 --arms product,search,wiki,memory-md,none --rounds 3`，先完成 19-night 准备（约 25 分钟），复用 `--state`。
2. 加跑一轮独立判分模型。
3. 判据：若 `product ≈ search` 且两者均已饱和 → "记忆架构贡献"从差异化清单划掉；若 `product − search` 显著为正 → 记忆层确有增量，需重新评估。
