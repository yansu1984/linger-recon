# 05 Dependency Findings @045725d4 (Day2-3 D2-1)

方法注记：kit 的 `scripts/dep_graph.sh` 在本 pnpm monorepo 失效——dependency-cruiser 仅解析出 37 个模块（多为 orphan，跨包解析失败），deps.dot 为 0 字节；根目录无 go.mod 致 Go 分支跳过。**改用**：(a) `go list -f '{{.ImportPath}} {{join .Imports " "}}' ./...` 于两个 Go module 内实跑；(b) 自写静态 import 解析（git ls-files + 正则，排除 test/generated，解析相对路径与 @linger/\* 映射）。

## 1. Go 侧（TeamHub 79 包 / Daemon 32 包）

- **零循环依赖**（Tarjan SCC 无 size>1）——后端分层纪律极好。
- TeamHub 扇入 Top：`internal/store`(41) > `internal/ids`(18) > `internal/document`(16) > `internal/jobs`(15) > `internal/messagecreation`(14) > `internal/idempotency`(13)。
- Daemon 扇入 Top：`internal/platform/privatefs`(15) > `internal/provider`(7) = `internal/process`(7) = `internal/workspace`(7)。
- `internal/store` 是全仓 Go 最大扇入（sqlc 生成层？待 D3-1 trace 确认）——DB schema 变更的爆炸半径中心。

## 2. TS 侧（apps+packages，非 test/非 generated）

- **跨 app 源码互 import：0 违规**。所有 app 仅依赖 `packages/*` 与 `@linger/wire-contracts/*`（生成的契约客户端）。
- 边界由 eslint `no-restricted-imports` 强制（eslint.config.mjs:L86-L149，两处规则块），message 明确 "Import shared code from packages/\* or @linger/wire-contracts, not another app"。
- **有意的规则例外**：node-services 的 import 黑名单不含 `@linger/teamhub-cli`/`@linger/voice-runtime`（eslint.config.mjs:L120-L149 注释"process dependencies, not source reuse"）；实际仅 1 处 `import.meta.resolve("@linger/voice-runtime/worker")`（voice/service.ts:L242）——是 spawn 子进程用的模块定位，非源码复用。**DOC-CODE MISMATCH（轻微）**：apps/AGENTS.md 说"绝不互 import"，eslint 实际留了口子且代码已用。
- 契约消费热度：node-services→wire-contracts 边最多（runner-gateway types 37 + teamhub-internal client 17 + …）；web 仅消费 teamhub-public types（15）——**web 不碰内部契约，边界干净**。
- 文件级扇入 Top：**`apps/web/src/features/rooms/room-queries.ts`（57 入边，833 行）**——web 的 TanStack Query 数据层枢纽，前端最大 god-module；其后 chat.messages.ts(27)、actor-avatar.tsx(27)。
- **9 个文件级循环全部在 apps/web**（后端零循环）：最大 SCC=18（rooms/chat/use-composer-_ hooks 群）、13（rooms/cards/decision-_-view 群）、5（features/teamhub client 群，部分为 `import type` 软循环）。均为 UI 特性内聚群，非跨层违规；但 composer 18-file 群是重构候选。

## 3. 与 01_system_map.md 对比

| 声称                                                             | 实测                                                        | 结论                                                                                                      |
| ---------------------------------------------------------------- | ----------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| "Do not import source across apps/\* boundaries"（根 AGENTS.md） | 0 违规 + eslint error 级强制                                | **一致**（且比文档更强：机器强制）                                                                        |
| "跨进程数据经 generated contracts"                               | 所有跨包边都走 @linger/wire-contracts                       | **一致**                                                                                                  |
| TeamHub 唯一权威                                                 | internal/store 扇入 41 居首，无旁路 DB 包                   | **一致**（document 角色的直写是 SQL 级例外，见 E-017，包图上体现为 node-services→TeamHub 库而非 Go 包边） |
| node-services 单进程多角色                                       | 角色间无 import 边（AGENTS.md 禁互 import，host seam 传递） | 一致（D2-3 复核 seam）                                                                                    |
| 未声称                                                           | web 存在 9 个循环群 + room-queries god module               | **新增风险条目**（前端演进摩擦点）                                                                        |

产出脚本注：deps.json/deps.dot 作废；本报告数据源为 /tmp 脚本输出，命令已记录于 E-024。
