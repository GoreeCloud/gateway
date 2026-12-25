# Planned features

None of these exist yet. Stages are explained in the [roadmap](ROADMAP.md).

## Signature

| Feature | Stage | Done when |
| --- | --- | --- |
| One Reading | 2 | A shared set of ambiguous requests is refused, and no rule sees a different path, host or header than the service receives |
| Twin Run | 2 | A planted difference of every kind is found without using private data |
| SafeApply | 1 | Bad syntax, a dead target, a broken sign-in and a lost certificate are each refused or undone |
| Route Doctor | 1 | It names the right cause for each planted fault |
| Access Simulator | 1 | Its answer matches the engine for every test case |
| Exposure Ledger | 1 | A newly public route is impossible without an entry |
| RouteVision, a picture of a request's real path | 1 | It is drawn from real measurements and is readable without color |
| Migration Studio for Caddy, Nginx, Nginx Proxy Manager and Traefik | 4 | No line it cannot convert is dropped in silence |

## Advanced

| Feature | Stage | Done when |
| --- | --- | --- |
| HTTP/1.1, HTTP/2, WebSockets, server events, gRPC and streaming | 2 | Files larger than memory pass, and a slow reader does not harm others |
| Automatic certificates through ACME, by HTTP and DNS, with wildcards and short-lived certificates | 2 | Renewal, a refusal and an unreachable issuer are tested |
| Routes by host, path, method, header and body, redirects, rewrites, static files, compression | 2 | Each has tests for a match and for a refusal |
| Sign-in at the door, address lists, client certificates, rate and size limits | 2 | Protected routes stay closed when sign-in cannot be checked |
| HTTP/3 | 4 | Lifecycle, restart and attack tests pass, and it can be turned off alone |
| Balancing, health, draining and slow rollout | 4 | A copy is taken out without a failed request |
| Caching | 4 | A private answer is never stored or given to someone else |
| Container discovery through a narrow reader | 4 | Gateway never holds the engine's socket, and nothing found is public by itself |
| TCP and UDP services | 4 | Separate limits and tests |

## Intelligent, without AI

- Learns each service's usual answer time and errors, and warns when they change.
- Tells a visitor who left apart from a service that failed.
- Finds rules that can never match and routes nobody uses.

## AI, optional and off

Explains a fault and drafts a rule, through a GoreeCloud AI server or an OpenRouter key that the operator enters. It can never apply a change. Everything works without it.

## In every release

Searchable settings, support center, bug reports and feature requests, version and build, About with license and acknowledgments, changelog and known issues, first-run setup, import, export, backup and restore.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T10:36:47+00:00 |
