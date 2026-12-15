# Hotspots (last 180d)

| file                                                                    | commits | loc   | authors | score  |
| ----------------------------------------------------------------------- | ------- | ----- | ------- | ------ |
| apps/web/src/i18n/locales/zh-CN.json                                    | 65      | 3763  | 10      | 7974.6 |
| contracts/generated/typescript/src/generated/teamhub-public/types.ts    | 27      | 15660 | 9       | 6419.7 |
| apps/computer/local-daemon/README.md                                    | 70      | 1422  | 10      | 5279.3 |
| apps/desktop/src/main/local-server.ts                                   | 36      | 6532  | 8       | 5237.2 |
| contracts/generated/go/teamhubpublic/openapi.gen.go                     | 24      | 13015 | 9       | 5202.2 |
| apps/desktop/src/main/local-server.test.ts                              | 28      | 9889  | 6       | 4455.1 |
| apps/desktop/AGENTS.md                                                  | 52      | 892   | 11      | 3261.4 |
| contracts/generated/typescript/src/generated/teamhub-internal/types.ts  | 26      | 5963  | 6       | 3212.4 |
| contracts/generated/go/teamhubinternal/openapi.gen.go                   | 24      | 5725  | 6       | 2905.5 |
| packages/local-installation/src/native-source-flow.test.ts              | 20      | 6874  | 6       | 2653.1 |
| contracts/generated/typescript/src/generated/runner-gateway/schema.ts   | 21      | 6123  | 6       | 2629.2 |
| contracts/runner-gateway/envelope.schema.json                           | 21      | 6039  | 6       | 2611.1 |
| packages/local-installation/src/native-source.ts                        | 24      | 2775  | 8       | 2275.7 |
| apps/web/src/features/local-models/local-models-page.test.tsx           | 17      | 5967  | 6       | 2101.1 |
| packages/local-installation/AGENTS.md                                   | 41      | 677   | 9       | 2026.9 |
| contracts/generated/typescript/src/generated/runner-gateway/types.ts    | 21      | 2323  | 6       | 1619.4 |
| apps/teamhub-cli/src/**snapshots**/cli.help-snapshot.test.ts.snap       | 12      | 5224  | 7       | 1474.5 |
| apps/computer/local-daemon/cmd/linger-computer-daemon/main.go           | 23      | 1264  | 8       | 1471.9 |
| packages/local-installation/src/localmodels-tool.test.ts                | 17      | 3294  | 5       | 1463.5 |
| apps/desktop/src/shell/setup.html                                       | 11      | 5987  | 6       | 1361.8 |
| packages/local-installation/src/localmodels-tool.ts                     | 20      | 1917  | 5       | 1313.5 |
| apps/web/src/app/globals.css                                            | 12      | 5580  | 4       | 1254.9 |
| apps/teamhub/AGENTS.md                                                  | 28      | 458   | 9       | 1138.5 |
| apps/node-services/src/agent/runner-gateway/runner-connections.ts       | 20      | 1261  | 6       | 1136.3 |
| contracts/openapi/components/agent-runtime-state.yaml                   | 17      | 2011  | 4       | 1067.3 |
| apps/computer/local-daemon/cmd/linger-computer-daemon/main_test.go      | 13      | 2204  | 7       | 1037.5 |
| contracts/generated/typescript/src/generated/teamhub-agent-api/types.ts | 9       | 5760  | 5       | 1024.6 |
| apps/web/src/features/local-models/local-models-page.tsx                | 15      | 2012  | 5       | 1009.2 |
| apps/web/AGENTS.md                                                      | 26      | 413   | 9       | 1003.9 |
| pnpm-lock.yaml                                                          | 6       | 15744 | 3       | 978.7  |
| apps/desktop/src/main/local-server-resume.test.ts                       | 13      | 1733  | 7       | 920.0  |
| apps/computer/local-daemon/internal/daemon/daemon.go                    | 23      | 533   | 7       | 902.7  |
| packages/local-installation/src/local-models.test.ts                    | 12      | 2857  | 4       | 898.0  |
| apps/computer/local-daemon/internal/daemon/connection.go                | 20      | 872   | 5       | 885.9  |
| apps/computer/local-daemon/internal/provider/runtime_monitor_test.go    | 13      | 1550  | 7       | 870.1  |
| scripts/install/install.ps1                                             | 13      | 2069  | 4       | 827.8  |
| docs/desktop-release.md                                                 | 19      | 662   | 6       | 782.2  |
| packages/local-installation/src/local-models.ts                         | 14      | 1583  | 4       | 779.8  |
| apps/computer/tests/computer-tools.test.ts                              | 12      | 2126  | 4       | 774.6  |
| contracts/generated/go/runnergateway/wire.gen.go                        | 9       | 3170  | 5       | 760.1  |

## 应深读清单(≤5)

## 可忽略清单

## Top 15 注释（churn 原因分类，@045725d4，git log --follow 实查）

| #   | file                                                          | commits       | 为什么热                                                                                                   | 关联证据           | 有测试?                           |
| --- | ------------------------------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------- | ------------------ | --------------------------------- |
| 1   | apps/web/src/i18n/locales/zh-CN.json                          | 65            | 翻译目录被动跟随每个 UI feat/fix（0141ac72, 57b15eb4…）                                                    | git log --follow   | 完整性检查（check-doc-links 类）  |
| 2   | contracts/generated/ts teamhub-public/types.ts                | 27            | 生成物：随 openapi 源重生成                                                                                | 2bf6429b 等        | 契约 verify                       |
| 3   | apps/computer/local-daemon/README.md                          | 70            | 文档随 computer 域功能高频同步（Antigravity b4d164ff、ACL 0948d3d9）                                       | git log --follow   | N/A                               |
| 4   | apps/desktop/src/main/local-server.ts                         | 36 (6532 LOC) | feat+fix 混合：本地栈监督/恢复（2eb1f64d）、首装 harness（1e38e062）、Windows 修复（0e0e5716）             | git log --follow   | 是：local-server.test.ts 9889 LOC |
| 5   | contracts/generated/go teamhubpublic                          | 24            | 生成物                                                                                                     | 同上               | verify                            |
| 6   | apps/desktop/src/main/local-server.test.ts                    | 28            | 随被测文件同步                                                                                             | —                  | 本身即测试                        |
| 7   | apps/desktop/AGENTS.md                                        | 52            | 文档同步纪律（4182d7ed 连 CJK 清理都留痕）                                                                 | git log --follow   | N/A                               |
| 8   | contracts/generated/ts teamhub-internal                       | 26            | 生成物                                                                                                     | —                  | verify                            |
| 9   | contracts/generated/go teamhubinternal                        | 24            | 生成物                                                                                                     | —                  | verify                            |
| 10  | packages/local-installation/src/native-source-flow.test.ts    | 20            | 安装/更新流测试随 perf/fix 迭代                                                                            | a35e409f, 73921249 | 本身即测试                        |
| 11  | contracts/generated/ts runner-gateway/schema.ts               | 21            | 生成物（源=runner-gateway envelope）                                                                       | —                  | verify                            |
| 12  | contracts/runner-gateway/envelope.schema.json                 | 21            | **手写契约源**：Antigravity/Pi 会话压缩、steer 等新 runtime 能力（21a89466, d3d2c024, 1c35212b, a69f00b8） | git log --follow   | 契约测试                          |
| 13  | packages/local-installation/src/native-source.ts              | 24            | perf 主线：并行冷装、批处理停服、lease drain（73921249, 3031d5de, 4ceaaba8）                               | git log --follow   | 是                                |
| 14  | apps/web/src/features/local-models/local-models-page.test.tsx | 17 (5967 LOC) | 本地模型页是产品卖点核心，UI 高频改                                                                        | —                  | 本身即测试                        |
| 15  | packages/local-installation/AGENTS.md                         | 41            | 文档同步                                                                                                   | —                  | N/A                               |

## 结构性洞察

- 热点 Top15 中 6 个是**生成契约/翻译目录/文档**——churn 被"同步纪律"放大，真实逻辑热点被稀释。
- 剔除噪音后的真实功能热点带：① **desktop local-server（本地栈监督与恢复）**；② **runner-gateway 链路（envelope.schema.json ↔ runner-connections.ts ↔ computer daemon main.go，新 Runtime 接入 Antigravity/Pi 全在此）**；③ **local-installation 安装/更新性能**；④ **local-models UI**。
- 与 git-archaeologist（computer 1736 touches）和 test-mapper（MCP relay 失败集中）交叉印证：**Computer↔Gateway 连接层是全仓最活跃也最脆弱的区域**。

## 应深读清单（≤5）

1. apps/desktop/src/main/local-server.ts（+local-server.test.ts）— 本地服务监督/降级恢复
2. contracts/runner-gateway/envelope.schema.json + apps/node-services/src/agent/runner-gateway/runner-connections.ts — Daemon↔Gateway 协议
3. packages/local-installation/src/native-source.ts — 安装/更新/回滚
4. apps/computer/local-daemon/cmd/linger-computer-daemon/main.go — Daemon 引导与账本
5. apps/teamhub/internal/config/service_credentials.go + internal/app/app.go:1131-1210 — 信任边界

## 可忽略清单

- contracts/generated/**（读 openapi 源即可）；apps/web/src/i18n/locales/**；\*.snap；globals.css；setup.html；各 AGENTS.md/README.md（一次性通读，非逻辑热点）
