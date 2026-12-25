# Integrations

Every entry is planned. None is connected or tested.

| System | Use | If it is away |
| --- | --- | --- |
| GoreeCloud UI | Look and behavior of the console and error pages | Not applicable |
| GoreeCloud Mesh | Shares which services exist and how healthy they are | Gateway goes on |
| GoreeCloud Identity | Sign-in to the console and at the door | Protected routes close |
| Open Sync | Console preferences only, never keys or rules | Local preferences stay |
| Wardveil | Security events, and decisions such as a block | Gateway keeps its own limits |
| GoreeShield | Retention, consent and what may be recorded | The strictest setting applies |

Also planned: GoreeCloud Containers, Docker and Podman for running and discovery, Vault for secrets, Backup, Notify for alerts, ACME issuers, DNS providers, Prometheus and OpenTelemetry formats, a command line, an API, webhooks and stateless MCP.

Each connection needs a written contract, its own limited rights, a test of refusal, and a stated behavior when the other side is away. Every installation uses its own accounts and addresses.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T10:36:47+00:00 |
