# 11 Upstream Tracking — 上游演化订阅式追踪

> Lane 决策（2026-12-16，用户选定）：以"订阅式追踪"替代一次性尽调，持续盯上游 `origin`（simplexai-labs/linger）的演化，与 08_findings 的 F-1~F-13 做增量对照。本文档为单写者追加型：每轮在"轮次记录"下追加一节，不修改历史节。

## 追踪协议（每轮固定动作）

锚点机制：以 `origin/main` 的 commit 为锚（如 `@f314461d`）；上一轮锚点记在每轮标题中。本地 `origin` remote 指向公开上游，`fork` remote 为 yansu1984/linger（仅存档，不作追踪源）。

每轮检查清单（全部只读，在 linger 仓执行）：

1. **重写检测**：`git fetch origin --prune` → `git merge-base --is-ancestor <上轮锚> origin/main`。非祖先 = 历史又被重写（C7/E-046 模式复发），立即升级为高优先信号。
2. **演化量化**：`git rev-list --count <上轮锚>..origin/main`、日期范围、`git shortlog -sn`（作者面）、`git diff --stat`（体量）。
3. **声明面 diff**：`git diff <上轮锚>..origin/main -- README.md` + `git show origin/main:README.md | grep` 关键声明（LoCoMo 95% alt、12GB/estimate 档位、localmodels 钉版）。F-2 对照点。
4. **revert/回滚信号**：`git log --grep="Revert" <上轮锚>..origin/main`，逐条判断波及面（营销声明 vs 表面素材）。
5. **发布与供应链**：新 tag（`git tag --sort=-creatordate`）、`.github/workflows/` 新增（签名/发布/CLA）、`SHA256SUMS`/签名机制变化。F-13 对照点。
6. **F-1~F-13 定向增量**：按当轮信号选面 grep（如安全面看 chrome-extension/computer，记忆面看 llm-wiki/memory，治理面看 eslint/gate）。
7. **新面登记**：新 app、新 workflow、eslint 配置引用但不存在的目录等，登记进本文"新面登记"节，作为下轮或问题树（00_questions）的候选。

产出纪律：每轮至少一条 EVIDENCE_LOG 追加（`@<新锚>`）；命中 F 级结论变化时回写 08_findings（追加式）；00_meta 追加 re-pin 节。

---

## 轮次记录

### 第 1 轮（2026-12-16）：锚 5d3a4d33 → f314461d（E-075~E-078）

**重写检测：通过。** `5d3a4d33` 是 `origin/main@f314461d` 的祖先——E-046 之后上游首次以非重写方式前进（自 C7 以来第二次"干净"演进窗口）。本地工作树仍停在 6a5bb7c4（upstream-1207，含 5d3a4d33 之后的 1 个本地记忆测试提交），追踪一律以 `origin/main` ref 为准，未切工作树。

**演化量化（E-075）：**

- 376 个新提交，2026-12-08 → 2026-12-16（9 天），平均 ~42 commit/天。
- 作者面 ≥12 人：jeffrey(92)、muterC(51)、Ethan(42)、LeoXing(42)、DolphineMiner(25)、yunhe(25) 等；出现外部贡献者（cheyonleeka、baijl9924）。
- 体量：2146 文件变更，+298,724 / −54,097 行；computer/local-daemon 与 web 为最大变更区。

**声明面（E-077）：F-2 保持。**

- LoCoMo 95% alt text 逐字未动（README.md:L130@f314461d），无新方法论披露；对比图 11 家产品数字未变。
- README 实质增量仅两处：linux.do 社区 badge、Windows 免 WSL/托盘退出说明。
- hero 视频 churn：外部贡献者 59bbb544 换 launch 视频 → 维护者 jeffrey 次日 a59e3b36 revert 恢复旧视频。revert 模式延续（第 3 例），但本次波及面为表面素材，非营销数字——与 E-014（营销对比 revert）性质不同。

**发布与供应链（E-076）：F-13 对照点显著推进。**

- tag 面成型：desktop-v0.1.7 → v0.2.4、app-v0.2.5、channel-stable、native-deps（12-11 前后集中发布 0.2.x）。
- README 已要求下载校验 `SHA256SUMS.txt`；新增 workflows：`app-release.yml`、`desktop-release.yml`、`sign-macos-native-archives.yml`、`v2-signed-test-pack.yml`、`contributors.yml`（README 头像自动化，非 CLA）。
- localmodels manifest fixture（contracts/fixtures/localmodels-manifest-vectors.json@f314461d）出现 `keyId: test-ed25519-*`、`sourceCommit`、逐 kit `sha256`/`manifestSha256`、release notes 自述 "Added independent kit verification support"——F-1 的仓外钉死包供应链正在长出签名/校验契约（机制在仓内可见；实际签名验证行为未测，PARTIAL 面）。
- desktop-v0.2.2 tag 即 "bump localmodels pin to 0.1.0.dev113"，与 F-1 的 dev60→dev113 追踪线吻合。

**定向增量信号（E-078）：**

- **F-5 相关（正向）**：65c676b1 给 chrome-extension 加 fail-closed `Target.*` CDP allowlist + flattened auto-attach 收敛（含 127 行新测试）——执行信任面在收紧，与 E-050 的"粒度细化"方向一致。
- **F-12 保持**：eslint.config.mjs@f314461d 仍无跨 `apps/*` import 守卫；但 `typedFiles` 已列入 `mobile`、`chrome-extension`——而 `apps/mobile` 目录**不在仓内**（`git ls-tree origin/main apps/` 无 mobile）。配置引用超前于仓库内容，提示 mobile 本体在别处或尚未开源。
- **新面（登记）**：web-access 匿名/登录浏览器链（CH2/CH3、humanlike-browse 1.5.x）、local-first web search 回退链（teamhub-cli 18c520c6）、GPT-Live voice 云通话（86850ad7 等 7 连击）、SSE room.resync 上限（188d0205）、桌面统一 release updater（4f5fd043）。

**对 F-1~F-13 的净结论：**

| 结论 | 状态 |
| --- | --- |
| F-1 仓外引擎护城河 | 保持；供应链契约在长出签名/校验（E-076），但执行仍在仓外 |
| F-2 声明-证据张力 | 保持（LoCoMo 95% 未动、无新方法论） |
| F-5 协作式安全 | 方向不变，chrome-extension 侧出现 fail-closed 收紧实例 |
| F-12 模块化叙事 | 保持（守卫未回归；新增"配置引用不存在的 apps/mobile"观察） |
| F-13 历史/发布可审计 | **部分升级**：正式 tag + SHA256SUMS + 签名 workflows 已出现；"必须要求签名发布物"的质询从"缺失"转为"已建机制、验证未测" |
| 其余（F-3/4/6~11） | 本轮未触及定向面，状态不变 |

**下轮候选深潜面**：web-access 浏览器链的信任/合规面（新执行面）、app-release/desktop-release 签名链路实测、contributors/外部贡献者 PR 的 revert 治理模式。

### 第 2 轮（2026-12-16，同日复查）：锚 f314461d → f314461d（无上游增量）

- 重写检测通过（f314461d 仍是 origin/main 祖先）；`f314461d..origin/main` = **0 commits**，无新 tag。同日不重复统计声明面/revert。
- 经用户指定，本轮转入 **harness engineering 深潜**（记忆、tool/skill 路由、规划、工具调用与执行反馈），结论见 research/12_harness_assessment.md 与 E-079；08_findings 新增 F-14/U11。
- 下轮若上游仍无增量，优先从 12 号文 §7 的"路由评测集/多步任务轨迹"方向继续，或回到第 1 轮登记的 web-access/发布签名面。

### 第 3 轮（2026-12-17）：活体 harness 实验（非上游增量）

- 检查时 origin/main 仍为 f314461d，无新提交；按用户指定执行 12 号文 §7 的第 2、3、1 项。
- 产出 research/13_harness_live_eval.md、E-080 与 `research/evidence/harness-live-2026-12/`（脱敏轨迹+可复现驱动）；F-14/U11 已回写。
- 上游锚点不变；下轮先 fetch 检测新提交，再决定继续路由扩样还是回到 web-access/签名面。
