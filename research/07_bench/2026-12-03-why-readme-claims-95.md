# 反思：为什么 Linger README 宣称 LoCoMo 95%

日期：2026-12-03　性质：证据考古 + 归因反思（非对 95% 的正式证伪，D3 仍挂起）

## 一句话结论

95% 不是一次"测量后被写进 README"，而是一次"传播决策"：数字只存在于营销图层（webp 图 + alt text），不在证据层；它来自公开报告的拼盘，作者自己知道配置不可比，却把唯一的不可比声明连同竞品抬分一起 revert 掉了。它大概率不是造假，但**不可验证、不可归因、不可复现**——这三点是委托方从零起步可以建立差异化的地方。

## 证据链（全部 git 可复核）

| 时间             | commit                               | 动作                                                                                                                                       |
| ---------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-11-21       | `2f03b64f`                           | README 首次引入（历史压缩，首条即 fix 而非 init）。图表 alt：`Linger 95%, Zep 94.7%, Mem0 92.5%, EverMemOS 92.3%, ... OpenAI Memory 52.9%` |
| 2026-11-23       | `a92f583a`                           | 把 EverOS 从 92.3% 改成"并列第一 95%"；用"drop decimals instead of rounding"让 95.78% 与 95% 视觉并列；加注释                              |
| 同上             | `83942d9b` / `3018d4b2` / `21e00e6d` | 补来源链接 → 链接失效 → 改纯文本引用                                                                                                       |
| 2026-11-23 21:49 | `4607bbe0`                           | **revert 全部四个 commit**，图表、alt、注释回到 95% 单列第一的原状                                                                         |

被 revert 掉的注释原文（决定性证据）：

> "The chart drops decimals instead of rounding. EverOS (EverMemOS): 95.78% is its latest result, which Elliot Chen of EverMind posted on X in November 2026; the EverOS website publishes 94.74%. **The other scores come from public reports and were not rerun under one setup, so test configurations differ.**"

注意 revert message 的措辞：`undo the EverOS tie on the LoCoMo chart` —— 撤回的理由是**竞品名次的呈现方式**，不是"方法论错误"或"我们没复现"。

## 五层反思

### 1. 数字在营销图层，不在证据层

- 95% 的唯一载体是 `assets/feature-locomo.webp` 的 alt text，所在章节是 "Wiki and memory: It remembers your business"——产品卖点段落。
- 图表链接指向 `docs/wiki-and-memory.md`，但翻遍该文件（113 行）**没有任何 LoCoMo / 95% / benchmark 的方法、配置或出处**。链接指向空洞。
- 反差：同一 README 的本地推理速度表有详细 lab 口径说明、tier 定义、免责声明。作者知道怎么写测量口径，在 95% 上选择不写。
- 工作树 README 已被 recon kit 覆盖（本地修改），原始声明须看 `git show HEAD:README.md`——这本身也是一条证据纪律提醒：引用声明要回到版本库，不是本地工作副本。

### 2. 它是"公开报告拼盘"，作者自己知道不可比

- 上面那段被 revert 的注释就是作者的自认：其他分数来自公开报告、**未在统一 setup 下重跑**、配置不同。
- 关键动作序列：把这段披露写进去 → 修链接 → 改纯文本 → 一小时后全部 revert。**撤掉的是披露，不是数字。** 现状是一个自认不可比的对比图，去掉了不可比声明，保留了自家第一的位置。
- 同类数字在行业里确实都在天花板带（Hologres 96.82%、MemoryLake 94.03%、Zep 94.7%、Mem0 92.5%），95% 是"看起来合理"的头部数字，不是离群值。

### 3. 竞品是被"盯着"的，争议点是名次不是方法

- 一天五个 commit 全在处理同一张图：发现竞品 EverOS 被低估（92.3% 是旧值，最新 95.78%）→ 主动抬到并列第一 → 用"截断小数"技巧做视觉并列 → 反复修引用 → 撤回。
- 这说明作者有在维护图表的"准确性"和"领先叙事"，但整个拉扯的焦点是 tie 还是不 tie，**没有任何一个 commit 讨论配置、模型或判分口径**。方法论从未进入议题。

### 4. 我们的 POC-0 恰恰回答了"这个数字站不站得住"

- 同 checkout `045725d4`：validate7 上 `none` 14.3%、`search` **100%**（无记忆层、无 Wiki、纯检索即满分）。
- product 臂 3 轮：71.4 / 42.9 / 57.1，均值 57.1%——**单轮波动 28.5 个百分点**，一轮 1 题 = 14.3%。
- 独立 judge 只移动 4.8 个百分点（57.1%→61.9%），40/42 一致 → 波动主要在答题/推理层，不在判分层。
- README 自己的 A/B 纪律是"每 arm 至少 3 轮、差异要落在 baseline min–max 之外"；对外展示的 95% 没有任何轮数、模型、judge 元数据。
- 所以问题不是"95% 做不到"——某个配置下单轮做到完全可能。问题是**做不到稳定复现、做不到归因到记忆架构**。

### 5. 归因错：把分数挂在记忆卖点下

- 图表挂在 Wiki/memory 章节下，暗示"记忆架构带来 95%"。但 `search` 臂零记忆层就满分，说明这组题的分数不来自记忆层。
- 与 π-BENCH 的控制变量方向正好相反：π-BENCH 固定 scaffold 比模型；这里本该固定模型比 harness（我们的做法），但 README 的对比是**跨 scaffold × 跨模型 × 跨配置 × 跨来源**的拼盘。这是教科书式的归因错。

## 反方立场（避免过度解读）

- **不能断言 95% 是造假。** 仓库有 pinned 数据集（SHA-256 校验）、完整 harness（5 arm、checkpoint、多轮、逐题证据），团队确实在做 benchmark。
- 95% 可能来自另一个 checkout、另一个答题模型、或 amb120 某轮的好结果；也可能来自公开文献的数字。我们无法排除这些可能。
- 但"无法排除"正是问题：对外声明不挂任何配置元数据，第三方无法验证。证据等级是 **UNVERIFIED**，不是 FALSE。
- revert 把唯一的方法披露也删了，使"无法验证"从偶发变成常态。

## 对 sensing report 的意义

1. 这是 E-014（文档宣传与可证实性张力）最具体的案例，可直接引用。
2. 差异化清单上应写：**不是"我们记忆比它强"，而是"我们的分数可复现、可归因、有独立 judge、有逐题证据"**——这是委托方从零起步能建立、Bixby/Siri 旧范式没有的能力。
3. 加固"Memory 格已饱和"判断：95% 级天花板数字不构成差异化，差异化在 proactive / tool use / computer use / collaboration 等未饱和格。
4. 报告措辞纪律：写"本 checkout `045725d4` + gpt-5.6-luna 答题，product 臂 3 轮均值 57.1%"，不写"Linger 在 LoCoMo 上 57.1%"；引用 95% 时必须加"README 宣称，未挂配置元数据"。

## 证据等级

- VERIFIED：图表位置与 alt text、五个 commit 的动作序列、revert 注释原文、docs 无出处、我们的 POC-0 数据。
- INFERRED：95% 来自单次好配置结果或公开文献拼盘；作者动机是维护领先叙事。
- UNVERIFIED：95% 的原始 run 配置；是否在某个我们未测的配置下真实成立。
