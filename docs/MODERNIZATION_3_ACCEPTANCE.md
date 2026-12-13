# TermuxBridge 3.0 modernization — acceptance contract

The owner-approved 30×5 scope is tracked below. This is a staged engineering program, not a declaration that all work is complete. A package is verified only after the applicable implementation, regression and independent real-client checks pass. Preserve existing tool contracts, the stable deployment channel, addon ownership, Android permission boundaries, and the single queue. Do not replay an unknown mutation.

## Foundation candidate (v1.2.40)

- Additive diagnostic toolkit: `toolkit_discover`, `toolkit_run`, `toolkit_batch`. Explicit read-only allowlist; validate the full batch before dispatch; at most 8 operations and 64 KB per result. Registration is not availability. The catalog hash is independent of listing order.
- Required opaque 32–64 hex `idempotency_key` for the additive `queue_submit_idempotent` tool. The original `queue_submit` schema is unchanged. Exact request replay returns the original task ID and recorded state; conflicting reuse fails. It does not claim exactly-once execution of arbitrary scripts. An interrupted script still requires review.
- Bound command completion even when a descendant retains stdout or stdout closes before the leader exits; mark incomplete output explicitly; never signal an unverified reused process group.
- Concurrent background jobs use private unique pending log files. Status verifies PID birth identity. Chunk reads honor the advertised default of no full-file hash. Search handles shared-storage paths and avoids symlink entries.
- Failed addon registration cannot publish a partial virtual scheme. Preserve the legacy `isolated` field (circuit-breaker state), and explicitly distinguish it from actual process isolation.
- Existing runtime compatibility and release bundle retained. The v1.2.39 release was correctly refused by the deployed updater because it altered the legacy queue schema. v1.2.40 restores it and uses an additive tool. No permissions expanded or production restart required for candidate testing.

## Scope matrix

Every ID below remains open until its complete acceptance is independently evidenced. The foundation candidate contributes to 01.01–01.04, 03.02–03.05, 04.01–04.03, 06.01/06.04, 16.04, 23.01/23.04/23.05 and 28.01; contributions are not blanket completion.

| Group | Five original acceptance packages (01–05 in order) |
|---|---|
| 01 Capability Intelligence | capability registry; registration/authorization/runtime/effect distinction; native routing; invalidation-aware cache; diagnostic reason and recovery |
| 02 MCP | verify protocol/SDK; compatible next protocol; session-independent execution; stable tool schemas/cache; supported Tasks and Apps |
| 03 Code Mode | catalog token baseline; compact discovery; consistent results; typed batch; minimal expandable responses |
| 04 Transactions | IDs/idempotency; preconditions; UNKNOWN reconciliation; fencing/leases; evidence |
| 05 Authorization | separate roles; policy across methods; secret protection; injection handling; revocation/replay/client isolation |
| 06 Addons | dependency/lifecycle audit; worker isolation; resource limits; circuit breaker; independent update/test |
| 07 Transport | network handover; failure classification; reconnect without replay; backoff/jitter/deadlines; backpressure |
| 08 Release | provenance/integrity; schema compatibility; in-flight updates; interrupted/full-disk recovery; rollback/retention |
| 09 Energy | idle baseline; fewer wakeups; profiles; compatible batch scheduling; wake-lock lifetime |
| 10 Thermal | available sensors; worker adaptation; thermal throttle; authorized offload; efficiency benchmark |
| 11 Scheduler | upstream check; registration/effect/heartbeat; missed jobs; Doze/boot/low battery; single scheduler |
| 12 Android layer | allowed APIs; intents; document/media picker; events/results; companion evaluation |
| 13 App inventory | names/IDs/versions; categories/state; intents; allowed storage info; incremental changes |
| 14 Permissions | SAF registry; scope/lifetime; revoked grants; probe vs denial; graceful degradation |
| 15 Artifacts | identifiers; streaming; resumable transfers; source/target hashes; actual client file delivery |
| 16 Storage | file/content URI abstraction; incremental index; sizes/duplicates; stale index/symlink/races; cache/free space |
| 17 Photo Intelligence | source availability; MediaStore changes; RU/LV/EN retrieval; separate originals; stale-only reprocessing |
| 18 Media Catalog | unified media discovery; document text; duplicate classes; content/metadata search; stable references |
| 19 Compute routing | cost comparison; minimal authorized data; existing server queues; integrity; offline fallback |
| 20 Search | federated indexes; source provenance; multilingual ranking; deduplication; real artifact delivery |
| 21 Technology | baseline; hotspots; comparable alternatives; measured replacement; safe legacy retirement |
| 22 Events | watchers; debounce; checkpoints; reconciliation; reduce polling |
| 23 Jobs | unify lifecycle; dependencies; priority; cancellation/children; resume/reconcile |
| 24 Recovery | root causes; bounded procedures; avoid loops; regression learning; independent verification |
| 25 Dashboard | adaptive UI; operation journals; permission status; existing UI actions; mobile E2E |
| 26 Bridges | discovery format; evidence/errors; update principles; device routing; existing work registry |
| 27 Adapters | scope separation; official APIs; resilient browser fallback; authorization; composed verified operations |
| 28 Testing | tool contracts; real Android; fault injection; multiple clients/protocols; stability |
| 29 Supply chain | dependencies/licenses; SBOM; reproducibility; vulnerabilities; clean install/update |
| 30 Continuity | original criteria; error/regression records; comparable benchmarks; post-deploy independent E2E; canonical closure |

## Evidence gate

Start from the deployed stable generation and preserve any newer stable-only fixes when reconciling main. Test on a disposable Linux workspace and a private Android candidate before production rollout; do not copy credentials or user data into fixtures. Validate existing MCP Apps and addon contracts. Use the existing release workflow and transactional updater; check the resulting generation, authenticated local service and tunnel separately, then invoke real tools from each supported client. A successful command, CI run or remote catalog alone is not full end-to-end acceptance.

Background work must honor Android quotas and power restrictions. A disabled or missing grant remains a documented limitation, not permission to bypass it. New protocol features require conformance and actual host support, not merely a version string. No automatic external data transfer or destructive operation may be inferred from this contract.

## Production checkpoint — 2026-12-13

- Stable v1.2.40 deployed via the existing transactional updater, generation `0eb1425a3e7dd6bd4961f048e4e1ac58d9249d64`, phase COMMITTED. Five managed processes reported healthy; zero unmanaged tunnels. GitHub CI and release passed. The previous v1.2.39 was rejected before switching because of a legacy schema change; the correction was additive, without weakening the compatibility gate.
- 159 Linux regression tests, 21 Android candidate tests, all passing. PRs #62–#64 delivered the foundation; PR #65 reconciled stable into main, preserving Pages. Live authenticated MCP returned 160 tools and all eight diagnostic operations succeeded in one batch. A repeated idempotent health submission returned the same task ID, terminal DONE, exit code zero, attempts one. This proves local invocation, not native ChatGPT discovery of the new tools.
- Native connector discovery remains unverified for the four new tools. The current client exposed 155 tools; local discovery exposed 160. Neither equal counts nor successful local calls establish native client E2E.
- Short latency sample: 10 authenticated backend health requests, median 16.13 ms, maximum 32.74 ms; prior sample 17.13/38.43 ms. Not a controlled performance or energy comparison. Heavy gallery libraries are mapped into the running MCP process; process isolation and memory optimization remain open.
- Photo Intelligence production 0.6.20 is ahead of its public stable source (0.6.9). Local adaptive-idle candidate 0.6.21 passed 23 targeted tests; deployment and source reconciliation remain open. No source downgrade, no permission expansion, no publication of user data.
- Overall acceptance: PARTIAL, all 150 original packages retained. No package is declared complete solely on the strength of this checkpoint. Continue independent client E2E, source reconciliation, and the remaining acceptance criteria. Work Ledger umbrella #0910 remains open.

## Owner acceptance revision — 2026-12-13 (performance-first)

The owner's latest scoped instruction supersedes resource-saving and process-isolation objectives. Retain the original 150-package scope for traceability, but do not require a separate process per addon, RAM-reduction targets, battery-saving targets, charging-only scheduling, or any minimum battery percentage. These are owner-retired acceptance requirements, not implemented or VERIFIED features. Prioritize speed, accuracy, reliable execution, and complete functional outcomes. No arbitrary resource-saving quota shall be introduced to delay useful mobile processing. Keep actual hardware/OS safety, authentication, user grants, integrity, transaction deadlines and recovery protections; these serve reliability rather than energy savings. Do not turn missing permission or user opt-out into authority to bypass it.

Applicability changes: 06.02 process isolation is not required; 09 energy-reduction objectives are superseded wherever solely intended to save energy, while real scheduling correctness and wake-lock ownership remain relevant; 10 thermal and OS safety remain reliability checks, not battery-saving targets; 11.04 must not impose charge thresholds; 21 performance benchmarks focus on useful throughput, latency, quality and failure recovery rather than RAM/battery savings. Preserve the remaining original criteria; do not mark any untested package VERIFIED.

Production evidence: Photo Intelligence 0.6.22 activated on Android, existing schema 4 unchanged. Full isolated Android regression suite 170/170 passed. All three profiles retain compatibility metadata min_battery=0, default profile unlimited, with no charge-level or charger-connection scheduler predicate. Synthetic test covers 3 profiles × 101 charge values × 2 charger states. Existing thermal safety remains. Previous release retained for transactional recovery. An old OCR scheduler delayed shutdown; the existing identity-checked orphan recovery retired it before the candidate began processing. Existing A/B addon reload completed; independent native ChatGPT addon_status reported 0.6.22 READY and gallery_health reported integrity ok and active pipeline. No source media changed. Local release source: development/owner-0.6.22-20261213, installed releases/0.6.22, staged source manifest SHA-256 b365a2f8390daa50b5be7304c69d59a5092c2b96a65c7d6ef09d71921e3f9e81. Public Photo Intelligence source reconciliation remains open; do not downgrade or publish unreviewed local content.

Native ChatGPT catalog still exposes 155 tools and none of toolkit_discover, toolkit_run, toolkit_batch, queue_submit_idempotent, despite prior authenticated live server discovery of 160 and successful real local invocation. Required supported host action: refresh the existing custom MCP connection in ChatGPT Plugins, review the new actions, and start a fresh conversation. The current conversation has no native refresh action. Do not substitute shell execution for native client E2E or bypass security/approval boundaries. See https://developers.openai.com/plugins/deploy/connect-chatgpt#refresh-metadata. Shizuku remains explicitly disabled in Photo Intelligence; its historical entries remain preserved and deferred. Overall acceptance remains PARTIAL. The 170 tests are not a count of the 150 acceptance packages.

### Charge-independent core maintenance — v1.2.41

Core maintenance had an additional 3-hour or 6-hour release-check delay depending on charge state. PR #66 removed this delay: all modes use the existing hourly cadence; force checks remain immediate. CI/release successful; v1.2.41 deployed via transactional updater, generation 9509176b783883221d257f920ef40057fa0683a2, COMMITTED. Full 159 Linux tests, 22 Android candidate tests and 203 installed-runtime policy cases passed. PR #67 synchronized main. Independent native diagnostics after update verified all five managed processes, zero unmanaged tunnels, Photo Intelligence 0.6.22 READY and effective min_battery=0. Existing native inventory and media status calls also succeeded. The optional Shizuku source remains disabled. Host refresh and individual remaining acceptance criteria are open; local receipt finalization was not confirmed after a platform security rejection. The project documentation is the durable owner-policy record, not proof of completion of all 150 packages.

### Native ChatGPT discovery and invocation checkpoint — 2026-12-13

Native ChatGPT catalog now exposes 159 tools, including all four newly added tools (toolkit_discover, toolkit_run, toolkit_batch, queue_submit_idempotent). Real native calls: toolkit_discover returned runtime 1.2.41 and eight operations; toolkit_run storage.volume OK; toolkit_batch bridge.status/addon.status/gallery.health 3/3 OK. Local MCP reported 160 tools; reconcile exact names and contracts, not only count. The first subsequent native health queue_submit_idempotent request encountered Session terminated, with no receipt; read-only queue_list likewise failed. Treat the submission as UNKNOWN, do not replay, and reconcile by the original idempotency key after supported session restoration. Exact continuation checkpoint: /root/vps/work/plugin-consolidation-20261213/HANDOFF.md. This closes native discovery evidence for the four tools and read-only invocation evidence for the three toolkit tools; queue E2E and overall applicable 150-package acceptance remain open. No owner refresh should be requested again solely on the basis of the older 155-tool snapshot.
