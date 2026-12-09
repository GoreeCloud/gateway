# GoreeCloud Gateway — Roadmap

**Document control:** Founder-perspective planned baseline | December 8, 2026 (America/Chicago) | Owner: GoreeCloud | Status: planned, evidence-dependent | UTF-8 Markdown.
I will execute the following dependency-ordered milestones. Dates and completion percentages require evidence; all milestones are open.
| ID | Phase | Exit criteria |
|---|---|---|
| GW-M01 | Foundation | Threat model, protocol/dependency review with exact revisions, configuration schema, protected PR/CI workflow and reproducible fixtures. |
| GW-M02 | Core and console | HTTP routing, static serving, automatic HTTPS, CLI/API, native React console, guided first-run setup; synthetic end-to-end tests. |
| GW-M03 | Discovery and resilience | Container reconciliation, health-aware balancing, SafeApply, Route Doctor; invalid config rejected and rollback verified. |
| GW-M04 | Secure connectivity | Outbound connectors, WireGuard, NAT/relay, remote sites; disconnect, revocation, DNS-change and recovery tests. |
| GW-M05 | Zero trust | Identity, per-resource access, WAF and access simulation; isolation, replay, policy expiry and audit tests. |
| GW-M06 | Distributed operation | Cluster ownership, failover, live topology; partition, quorum and recovery exercises. |
| GW-M07 | Ecosystem and clients | All six MIPS assessments, MCP, optional AI, migration, Android/Linux and justified extensions; real integration and device acceptance. |
| GW-M08 | Qualification | Equivalent-workload benchmarks, security/privacy review, visual/accessibility audit, upgrade and restore tests, independently evidenced Stable and Anchor gates. |
Self-hosted and web are joint first priority; Android follows, desktop order Linux, Windows, macOS; TV/wearables only with justified use. I will not cut over existing proxy, DNS, VPN or live workloads without separate operational readiness and authorization.
