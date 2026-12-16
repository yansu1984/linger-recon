# 08 Findings — 尽调结论汇总 @045725d4（Day4+ 收尾，2026-12-07；2026-12-16 回写 amb120 全量 benchmark：F-2/F-3/U10，U10 归因闭合 E-074）

格式：结论｜最强证据｜最强反例/限定｜置信度。证据 ID 指 research/evidence/EVIDENCE_LOG.md（现 70 条；原 E-054/E-057/E-062 引擎调研条目已按范围修正删除；voice 输入与 mobile 接入场景已按用户指示范围外），质疑指 research/05_challenge_log.md（C1~C25）。

## 增量复核轮（@5d3a4d33，2026-12-07，E-046~E-052 / C20~C22）

上游历史被重写（新根 ff4bcd6e，旧线弃用——E-046/C20），工作树已切新线。逐条复核结果：

- **F-1/F-2 保持**：kit dev60→dev113（9 天 53 版）迁自建 CDN；README 新数字挂仓外方法论链接（改善），LoCoMo 95% 声明逐字未动（E-051）。
- **F-4 保持+细化**：ModelQueue 引入探针波次+排队位置回报，单闸/让渡链不变（E-048）。
- **F-5 保持+方向更新**：macOS per-app 窗口级授权、CUA 加固——粒度在细化，沙箱/回滚仍零（E-050）。
- **F-6 保持+容错更新**：fact sync per-window 失败隔离已修（U7 收窄），治理缺口三点原样（E-049/C22）；崩溃半写已证否——publish 事务断连=完整回滚+收敛（E-064，U7 主路径闭合）。
- **F-11 修正（部分推翻）**：node-services Postgres 集成已进 PR CI+merge queue；TeamHub 业务集成/E2E 仍本地（E-047/C21）。
- **F-13 强化**：历史从"压缩"升级为"可持续重写"——审计必须要求签名发布物/镜像快照（E-046）。
- **新增面**：chrome-extension（接管真实 Chrome profile）+ relay（移动端 E2E 中继，Mobile App 本体不在仓内）——执行信任面与合规面扩大（E-052）；voice 输入与 mobile 接入两个场景已按用户指示移出尽调范围（2026-12-08），相关证据保留、待办关闭。
- **F-12/模块化叙事降级**：重写线新根自始无跨 app import 的 eslint 拦截且无替代守卫——"禁止跨 apps/\* import"退化为约定级；历史重写伴随内容删减，两线非单调后继（E-053/C23）。
- **上游追踪第 1 轮（2026-12-16，@f314461d，E-075~E-078）**：5d3a4d33 后 376 commits 未被重写；F-2（LoCoMo 95% 未动）/F-12（守卫未回归）保持；F-13 部分升级——正式 tag 序列 + SHA256SUMS + 签名 workflows + ed25519 kit manifest 契约已出现（实际签名验证未测）；chrome-extension 出现 CDP fail-closed 收紧实例（F-5 方向内）。协议与逐轮记录见 research/11_upstream_tracking.md。

## A. 核心叙事与真实性

**F-1 "本地 Claude-class 推理"的护城河不在本仓库。**

- 结论：分层放置（expert 热度 GPU/RAM/SSD）与引擎执行整体在仓外；主仓连硬件探测/模型规划/权重下载都委托给钉死 0.1.0.dev60 的外部预编译包 `@simplexai/localmodels-*`（CloudFront+npm 分发）。仓内只有动作编排、前缀预热、并发探针与展示校验。
- 最强证据：E-040（distribution/\*.json 钉版本 + 全仓 expert/offload/placement 检索零实现命中）。
- 反例/限定：仓内有基准设施但测记忆不测推理（scripts/memory-benchmark）；docs 24GB 档有外部引擎实测（docs/local-inference.md:L106）。
- 置信度：High（VERIFIED）。

**F-2 对外声明与可证实性存在系统性张力。**

- 结论：README LoCoMo 95% 只存在于营销图层（webp alt text），配置元数据为零，且唯一的方法论披露 commit 被 revert（保留数字、撤掉"配置不可比"声明）；本地推理多数档位自标 (estimate)；architecture.md 称 Daemon 事件账本为 SQLite，实为内存 MemoryLedger。
- 最强证据：E-014 + bench 考古（research/07_bench/2026-12-03-why-readme-claims-95.md，五个 commit 动作序列 git 可复核）；E-029/C9（文档失信点二）；C8（文档失信点一）。
- 反例/限定：不能断言 95% 造假——同类数字在行业天花板带，纯检索即可复现该量级（sub12 search 97.2%、amb120 全量 search 80.8%，E-061/E-072；分数不来自记忆层，归因错而非数值假）；证据等级是 UNVERIFIED 不是 FALSE。
- 置信度：High。

**F-3 记忆能力不构成可宣称的差异化。**

- 结论：validate7 smoke 上 `none` 14.3%、`search` 100%、`product` 3 轮均值 57.1%（单轮波动 28.5pp）；独立 judge 仅移动 4.8pp → 波动在答题层。amb120 全量 search×3 轮均值 **80.8%**（76.7/80.0/85.8，0 errors，E-072）——无 Wiki/Dailies/memory.md 的原始历史检索在全量上即达 80%+，足以否定"记忆架构是高分必要条件"的强归因；sub12 的 97.2%（E-061）显著高估全量，不可外推。但 product 全量臂在 nightly 准备阶段中止、未产生评分（Wiki 17 成/69 败，E-073），**记忆层边际贡献仍未测量**，"以分数论记忆"的叙事依旧不可归因。
- 最强证据：H-6 + E-072/E-073 + research/07_bench/ 各 POC 与全量记录（原始 report/summary/manifest 留存）。
- 反例/限定：全量 product 对照缺失，不能声称"边际贡献为零"；product 臂 69 个 Wiki 失败的归因已闭合（E-074）：55% provenance=模型丢旧引用为主+产品全有全无校验放大、43% 网关=环境、0% 新证据覆盖（`missing_new_source` 零出现）——仅修网关的重跑天花板 47/86 夜，同模型 product 全量不可行。
- 置信度：High（归因方向"高分主体不在记忆层"已全量 VERIFIED）；记忆层边际贡献子结论仍 PARTIAL。

## B. 架构机制（Day4+ 新验证）

**F-4 模型并发是"单闸+探针学习"，前台体验有硬保证、背景任务可被饥饿。**

- 结论：每 Gateway 唯一 ModelQueue 按 endpoint 准入；interactive（≤11）占满硬限并可 swap 背景 call→抢占低优 Run；上限经"静默背景探针"自适应（1→8，daemon 验证上限 2），learned limit 跨 idle 保留。27/27 单测通过。
- 最强证据：E-038（RUN 记录在案）+ E-039。
- 反例/限定：效果面（真实 GPU 争用 tok/s）NOT_RUN（无 GPU）；wiki/memory 背景 call（10min 超时）可被无限 swap。
- 置信度：High（机制 VERIFIED）。

**F-5 执行安全是协作式判定纪律，不是内核隔离。**

- 结论：审批链 fail-closed（失败即 Unavailable、manifest 缺失全审、shell 只解析小子集否则转审），但强制依赖 Runtime 接 PermissionRequest hook——Pi 类无 hook 即无审批；生产代码零 OS 沙箱命中（unshare 仅测试脚本，Job Object 仅 kill-on-close）；无任何执行回滚/快照路径。
- 最强证据：E-041 + E-042（含反例搜索记录）。
- 反例/限定：Windows CUA 有"仅后台输入"的用户保护策略（是体验保护非沙箱）；Document 有版本历史但只覆盖 Room Document。
- 置信度：High（VERIFIED）。

**F-6 Memory 服务端是 Postgres 索引流水线，Day1 的"纯文档投影"预测被推翻。**

- 结论：`memory_index`（sources/chunks/session facts/tracking_items/scheduler_state）+ durable scheduler 实存，markdown 只是投影，"PostgreSQL is the query authority"；检索纯关键词（tsvector+CJK bigram），明文无向量无 rerank。治理缺口换轴：stale_after 只校验不执行（无消费方过滤）、无事实间语义矛盾检测、apply 无审计日志、纠错=模型重写整份 revision（Tracking Items 除外，有 retract 阶段）。
- 最强证据：E-043（推翻项）+ E-044（缺口三点）。
- 反例/限定：dedup 存在但仅检索期相邻合并；UserMemoryConflictError 是文件级乐观并发非语义冲突。
- 置信度：High（REFUTED→修正 VERIFIED；C18 记录原预测为何错）。

**F-7 主动性全链路走 River，规则重写有版本历史但没有恢复工具。**

- 结论：事件判定/监听 sweep/quiet_wake 均为 River 作业，无常驻轮询反例；dreaming 每晚依"当天反馈+20 条 Message"写新 guideline version（append-only + change_note，注释自述"stays for rollback"），但全仓无恢复旧版本的路由/CLI；防打扰硬闸仅 quiet_wake 3 分钟合并，quiet hours/当日额度是提示词级约束。
- 最强证据：E-045。
- 反例/限定：MaxSpecific=20 封顶限制了误学习爆炸半径；次夜覆盖是实际收敛机制。
- 置信度：High（VERIFIED；C19）。

## C. 工程与治理（Day1~Day3 结论，经复核仍成立）

**F-8 服务间凭证单 seed、无轮换。** E-010/C1（SUSTAINED）。企业密钥治理是明确缺口。置信度 High。

**F-9 Document Runtime 直写共享库是锁定决策且有机器守卫。** E-017/C2 + C11（database-boundary 测试白名单强制）。"契约优先"叙事需加例外条款。置信度 High。

**F-10 混版本兼容靠特性闸军备竞赛。** E-034：20+ FIRST\_\*\_COMPUTER_VERSION 闸、Daemon 严格解码未知帧即断连；维护成本随发布数线性涨，兜底仅每日 canary（测协议兼容不测业务）。置信度 High。

**F-11 重套件零 CI 兜底，回归靠开发者纪律。** E-033/C13/C4（SUSTAINED）。外部贡献者场景回归不可见。置信度 High。

**F-12 Web 前端 Room 数据层是 god-module + 隐式契约。** E-035（98 文件 fan-in）/E-036（缓存 key 魔数下标）/E-037（租户隔离测试扎实、并发合并覆盖最薄）。置信度 High。

**F-13 本 checkout 的 git 时间维度证据全部不可用。** E-021/C7（REFUTED 历史压缩说——浅克隆截断）。任何演化/活跃度结论需完整克隆重跑。置信度 High。

**F-14 Harness 的执行可靠性工程成熟，tool/skill 路由与规划的决策质量缺少评测。**

- 结论：记忆预算/裁剪与前缀友好注入、CLI 工具面 + 服务端逐次鉴权 + 写操作幂等、skill 不可变版本/digest 投影/小窗口紧凑索引、Meta→AlterEgo 委派生命周期、Run 会话恢复与回复闭合，都有具体实现和大量确定性单测（182 个 TS 用例 + Go 聚焦测试本次实跑通过）。但 `src/agent` 无 harness 级 plan/todo 状态机，tool/skill 选择主要靠模型读 help/description；仓内没有路由准确率、委派质量、规划质量或真实任务轨迹评分，默认测试不调活模型。
- 最强证据：E-079 + research/12_harness_assessment.md（逐维 file:line 与反例）。
- 活体验证（E-080，research/13_harness_live_eval.md）：10 个简单多步任务产物 10/10、平均约 2.4s/2.5 次调用；执行中 SIGKILL Daemon 后 Run 如实 failed、**不自动重跑且无重复副作用**，丢 Pi 会话后自动新建并由近期消息恢复、答对先前事实。记忆 A/B 前两轮 Mem On 7/10 vs Off 0/10，漏答全部发生在**未主动读 MEMORY.md**的会话，summary 常驻后补齐；路由 pilot 14/14 但 prompt 含"匹配就读"元指令，不能当自然触发率。另测得短任务累计输入 2.9–7.3 万 tokens/题，随工具轮次重放。
- 自然措辞复测（E-081，2026-12-17）：去掉“匹配就读”元指令后，14 例中目标 skill 直读 **6/8**、普通负例 **3/3**、CLI 域 **3/3** 但具体预期操作仅 **2/3**。PPT 两例未直读 pptx（一例澄清、一例读 slide-deck），apps 例转向 connect 而非 apps search；说明上一轮 14/14 主要证明描述可匹配，不能代表自然触发率，且需区分“合理委派编排”“澄清”和“误路由”。
- 规划/委派可观测性修正（E-082）：无 harness 步骤执行/replan 状态机，但 `plan.updated` 快照已持久化；Task generation/participant/attempt/effect/fact/callback 账本足以评分真实委派创建、交接完整性、终态/报告一致性和 Meta 唤醒闭环。brief 质量、委派时机与 replan 合理性仍需语义标注，不能由这些记录证明。
- 反例/限定："无评测"不等于"路由差"；20 个 skill 规模下模型自主匹配可能是合理设计；本结论只覆盖机制，未测活模型效果；"高于一般项目"的横向判断未做同规模竞品对照（PARTIAL）。
- 置信度：High（机制）/ Medium（效果与横向评价）。

## D. 未知清单（尽调质询优先级排序）

| #   | 未知项                                                                                                                    | 关联         | 为何仓内不可答                                                                                                          |
| --- | ------------------------------------------------------------------------------------------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------------- |
| U1  | LoCoMo 95% 的原始 run 配置与可复现性                                                                                      | F-2/F-3, Q12 | 数字不在证据层，revert 删掉了唯一披露                                                                                   |
| U2  | **范围外（用户指示 2026-12-08）**：kit/引擎许可审计撤出，原 E-054/E-057 已删；仓内仅证钉死仓外（E-040/E-051），许可链未核 | F-1, Q21     | —                                                                                                                       |
| U3  | 真实 GPU 下 ModelQueue 让渡的前台收益与背景饥饿程度                                                                       | F-4          | 无 GPU 环境，NOT_RUN                                                                                                    |
| U4  | Runtime 不接 hook 的豁免面清单与用户告知充分性                                                                            | F-5, Q24     | 属产品策略，代码只见机制                                                                                                |
| U5  | 会话内凭证吊销的时效（连接替换旁路的实际延迟）                                                                            | E-034        | 需活环境实验                                                                                                            |
| U6  | 不断连时乱序帧 gap 的处理行为                                                                                             | C12          | 静态未见路径                                                                                                            |
| U7  | Memory 流水线半写/中断的恢复完备性                                                                                        | F-6, Q22     | **主路径闭合**：E-064 真库注入=完整回滚+重同步收敛；残余=session-fact/user-memory 事务未逐一注入、模型链中断未测（M→L） |
| U8  | 密钥轮换是否存在仓外运维流程                                                                                              | F-8          | 运维面不在仓库                                                                                                          |
| U9  | 团队规模/融资信号（原 Q20）                                                                                               | F-13         | git 证据作废，需外部信息                                                                                                |
| U10 | ~~product 全量臂 69 个 Wiki 失败的归因配比~~ **已收敛（2026-12-16，E-074）**：30 网关=环境、38 provenance=模型保存性失败为主+产品严格性放大、1 invalid JSON=通道模糊；728 缺失全为旧引用丢失、新证据覆盖失败零出现。残余：候选字节未存档、模型/严格性权重切分 Medium | F-3, E-073/E-074 | 归因全文 research/07_bench/2026-12-16-u10-wiki-failure-attribution.md |
| U11 | **部分回答（E-080~E-084，2026-12-17）**：Daemon 强杀不重放、丢会话可重建；记忆有效但受"是否读取 MEMORY.md"制约（未读 0/4）；自然措辞路由 14 例 skill 6/8、负例 3/3、CLI 域 3/3/具体操作 2/3；委派生命周期可结构化评分，plan 快照可 diff；34 轮成本已对账；shell 写后回复前崩溃 n=1 未重放/未重复追加。仍未知：更大样本/重复试验的 precision/recall、brief/委派/replan 语义质量、真实自动记忆收益、**TeamHub/外部 API 已提交但响应丢失**的重复写风险、本批/云端缓存命中率 | F-14, F-3 | 下一轮扩样、按 E-082 指标跑真实 Task、用已知 operation-id 测业务写响应丢失；research/13 + E-081~E-084 |

## E. 对竞品差距清单的含义

- 划掉"记忆分数"轴（F-3），改为"分数可复现、可归因、有独立 judge"的过程性差异化。
- 差异化真实落点：Room 协作原语（公开 benchmark 空白，见 08_evaluation_framework.md 六维矩阵）+ 本地执行信任层的审批可视化（F-5：竞品同样无沙箱，差异在可见性）。
- 风险叙事三件套：仓外引擎供应链（U2）、协作式安全边界（U4）、文档-代码张力（F-2）。
