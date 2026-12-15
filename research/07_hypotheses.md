# 07 Hypotheses — Day4+ 验证主题（按 templates/hypothesis.md）@045725d4

选取依据：day4plus.md 六主题中排除 H-Teams（team.md/Tenant 共享态已退役——apps/node-services/src/agent/AGENTS.md "Tenant workers…retired / Never restore members/team.md"，多 Agent 共享状态即 TeamHub Room 本身，无独立一致性面可查）；其余五个按尽调价值排序如下。

## H-1 (H-PolyStrata) 本地推理的核心价值声称来自仓外引擎，仓内只有集成与配额治理

- 预测（若为真应观察到）: 仓内无分层放置算法；localmodels 只做下载/加载/并发探测；性能数字无仓内基准。
- 证伪条件: 在 apps/computer 或 packages 中找到 expert 路由/分层放置实现，或仓内 tok/s 基准测试。
- 搜索路径: apps/computer/local-daemon/internal/localmodels/\*; prefix_warmup.go; docs/local-inference.md; third_party/。
- 证据 / 反例 / 实验: 已有 E-023（estimate 标注、引擎不在仓内）；ModelQueue 并发闸见 agent/AGENTS.md local_models_concurrency_probe 节。**Day4+ 已验证：E-040（kit 本体也是外部预编译包，钉 0.1.0.dev60；仓内无 expert 放置代码，反例搜索记录在 C16）。**
- 结论: **VERIFIED（仓内侧）**——预测成立：仓内无分层放置算法，localmodels 集成面只做动作编排/前缀预热/并发探针/展示校验；性能数字除 24GB 档（外部引擎实测）外均为估算或社区锚定，仓内无可复跑推理基准（唯一入库基准是记忆 benchmark）。原"引擎仓实证真代码库（E-062）"加强项已随范围修正删除——引擎本体质量回到"范围外未核"。
- 产品含义 / 竞品对比: 与 llama.cpp/vLLM 生态对比时，本次可证的护城河仅到主仓集成层；引擎仓库（PolyStrata/Strata 独立 repo）的质量与许可为尽调遗留项（Q18 范围外）。

## H-2 (H-Exec) 本地执行的权限模型是"审批卡片+Runtime 豁免+allowlist 三态"，回滚与沙箱弱

- 预测: 外部写走 typedcard 审批（已证 E-018）；但本地 shell/浏览器执行无 OS 级沙箱，靠 allowlist/confirm 与用户信任；Pi 类 Runtime 免审。
- 证伪条件: 发现 seccomp/namespace/Job Object 级的工具执行隔离（Job Object 仅用于 kill-on-close 进程管理，非隔离）。
- 搜索路径: apps/computer/local-daemon/internal/permission/allowlist.go（C3 已见三态）; localtools/cua_windows_policy.go; native_cdp.go; typedcard 决策链。
- 证据 / 反例 / 实验: C3 WEAKENED"审批是唯一闸门"；E-018 三层幂等。**Day4+ 已验证：E-041（协作式审批、fail-closed、20s 超时、manifest 缺失全审）、E-042（无回滚/无 OS 沙箱，Job Object 仅 kill-on-close；反例搜索见 C17）。**
- 结论: **VERIFIED**——三态 allowlist 与 Runtime 豁免成立；判定层设计成熟（Unavailable、shell 小子集解析、证据卡片），但真实边界=Runtime 配合+用户机器信任，无 OS 隔离、无执行回滚。
- 产品含义 / 竞品对比: "本地优先"叙事下，真实安全边界=用户自己的机器信任；对 Claude Desktop/Grok Bot 的差异不在沙箱强弱而在 Room 审批可视化。

## H-3 (H-Memory) Agent Memory 是"发布文档+只读投影"，事实质量治理（去重/冲突/撤销）薄弱

- 预测: memory 内容来自单次 published document read（Context 激活时），无独立事实存储；纠错=改文档重发布；无冲突检测/时效衰减。
- 证伪条件: apps/node-services/src/memory 中存在事实级 dedup/conflict/TTL 机制。
- 搜索路径: src/memory/\*（teamhub-content.ts 已见经 TeamHub 内容层）; llm-wiki 角色; runtime-model-call.ts（背景调用）; /data/agent 卷 markdown（C6）。
- 证据 / 反例 / 实验: agent/AGENTS.md "Agent Memory files and the recall summary come from one published document read"（实读于规则文本）。**Day4+ 已验证：主预测被推翻（E-043，服务端是 Postgres memory_index+Session Facts+scheduler 流水线，markdown 仅投影）；治理缺口改判到 TTL 不执行/无语义矛盾检测/apply 无审计（E-044）；质疑记录 C18。**
- 结论: **REFUTED（原预测）→ 修正**：文档形态+数据库索引+LLM 流水线的中间态；纠错=模型重写整份 revision（粗粒度），Tracking Items 有 retract 阶段但无事实级 TTL/矛盾检测；检索纯关键词无向量。与 Letta 式结构化记忆的差异是"投影可读可审计"，代价是治理粒度粗。
- 产品含义 / 竞品对比: 与"记忆系统"类竞品（Letta/MemGPT 式结构化记忆）相比是文档级方案——简单可审计，但错误事实污染面大、纠正靠人。

## H-4 (H-Proactive) 主动/提醒链路走 River 作业+规则重写，误学习的回滚机制是主要风险

- 预测: proactive/reminder 由 TeamHub River 作业驱动（无轮询 goroutine，system_map 冷路径），规则可被模型重写且有人工可见审计。
- 证伪条件: 发现绕过 River 的常驻轮询；或规则重写无历史版本。
- 搜索路径: apps/teamhub/internal/proactive, internal/reminder/listener_jobs.go（E 系列已见）; internal/jobs River 注册面; docs/governance。
- 证据 / 反例 / 实验: system_map 冷路径节（6h Feishu reconcile、voice 60s reconcile 例外——voice 输入场景已按用户指示范围外，不再跟进）。**Day4+ 已验证：E-045（River 全链路+版本保留无恢复入口+提示词级防打扰；反例搜索见 C19）。**
- 结论: **VERIFIED（主预测）**——River 驱动成立、规则可被模型重写且有 append-only 版本+change_note；修正：回滚风险≠无历史，而是无恢复工具+收敛靠次夜覆盖（MaxSpecific=20 封顶）；防打扰硬闸仅 quiet_wake 3 分钟合并，额度/静默时段靠模型判断。
- 产品含义 / 竞品对比: 主动性是留存卖点；"误学习→骚扰"的收敛性与可回滚性决定口碑，尽调应问规则重写的评估集。

## H-5 (H-Sched) 本地模型调度以 ModelQueue 并发闸+前后台让渡为核心，降级策略按 Computer 版本分档

- 预测: 单一 ModelQueue 持有 endpoint 并发（initial/max 自适应，见 local_models_concurrency_probe 节）；background model_invoke 让位前台 Run；suspend/resume 语义（operation_background_wait）。
- 证伪条件: 存在第二个调度器或后台任务可抢占前台并发上限而无让渡逻辑。
- 搜索路径: apps/node-services/src/agent/runner-gateway/model-queue.ts; runner-model-invocation.ts; runtime-model-call.ts; daemon 侧 concurrency_probe.go。
- 证据 / 反例 / 实验: agent/AGENTS.md 多处实读（ModelQueue trusts concurrency、resume 可暂时超限）；E-028 relay 并发闸为另一层。**Day4+ 已验证：E-038（单闸+让渡链，27 测试全过 RUN 记录在案）、E-039（探针学习式并发，daemon 验证上限 2）；反例搜索见 C15。**
- 结论: **VERIFIED（机制面）**——预测全部成立：单 ModelQueue、interactive 占末位、先 swap 背景 call 再抢低优 Run、probe 仅静默背景期。降级分档仅 concurrency-probe 快照按 0.64.0 版本闸，其余回 API 1→8 档。效果面全链路压测未闭合（本机实有 RTX PRO 5000，探针单测真机通过 E-056；完整复现需引擎+数 GB 权重：双 Run+wiki 背景 call 压 endpoint 观察 model_queue.probe_stopped/interactive_waiting 日志）。
- 产品含义 / 竞品对比: 单机多 Agent+背景任务的 GPU 争用是本地推理体验的胜负手；此假设验证结果直接回答 Q2（真实体验差距）。

## Day4+ 执行顺序建议

H-5 → H-1（同域，benchmarker 可一并设计）→ H-2 → H-3 → H-4；每条按 hypothesis-bench skill 走"实验/NOT_RUN→skeptic→更新 EVIDENCE_LOG"。

## H-6 (H-LoCoMo) LoCoMo 95% 级成绩来自记忆架构 —— 初步证伪方向 @2026-12-02

- 预测（若 Linger 声称属实）: 关掉记忆层后准确率应显著下降；`product` 应明显优于 `search`/`none`。
- 实测（本 checkout `045725d4`，深度 1，locomo-validate7，1 round）: `none` 14.3%（1/7）｜`search` **100%**（7/7），且 0 nights、0 Wiki、0 Dailies。
- 结论: **REFUTED（归因方向，子集层面）** @2026-12-07 执行轮——sub12×3 轮：search 97.2%（无记忆层）vs none 5.6%，命中 95% 量级；含完整记忆架构的 product 臂此前实测仅 42.9~71.4%。**"95% 成绩来自记忆架构"不成立**，成绩主体可由原始检索复现。product 臂正式消融仍 NOT_RUN（nightly wiki 在本机吞吐下 11h~5 天，E-060 阻塞链）；amb120 全量未跑。注意 E-059：执行日 gateway 模型名透传本地 Qwen，当日 "gpt" 判分标注无效（12-02 smoke 不受影响）。
- 未跑: `product`/`wiki`/`memory-md` 三臂（nightly 准备两次被环境中断）；amb120 × 3 rounds；独立判分模型。
- 证据: `research/07_bench/2026-12-02-poc0-locomo-validate7.md`（原始 report/summary/manifest + 性能内存：wall 7:13、峰值 RSS ≈168 MB）；环境记录 `2026-12-02-poc0-setup.md`。
- **2026-12-15 全量修正（E-072/E-073）**: amb120 全量 search×3 轮均值 80.8%（76.7/80.0/85.8），sub12 的 97.2% 不可外推；product 全量单轮在 nightly 准备阶段中止、无答案/summary，故"分数主体与记忆层无关"只能作为子集结论，全量记忆边际增益仍未知。后续若继续，需独立判分、可完成的 product 对照或明确标注为不可比实验。
- 产品含义 / 竞品对比: 若 amb120 上 `product ≈ search` 且均饱和，则"记忆能力"应从委托方差距清单划掉，差异化另寻（协作 / 主动性）。
