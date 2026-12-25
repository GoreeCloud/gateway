# Roadmap

A stage ends when its gate passes, never on a date or after a number of days. A Candidate has no waiting time, and there is no limit on how many there are.

| Stage | What gets built | Gate | Status |
| --- | --- | --- | --- |
| 0. Foundation | Documents, icon, threat model, audit of outside projects | The icon is approved, and every open risk has an owner | Current. The [threat model](THREAT-MODEL.md) is written |
| 1. Control first | Gateway manages an existing Caddy: drafts, checks, SafeApply, Route Doctor, Exposure Ledger, Access Simulator, command line and console | A bad change of every kind is refused or undone by itself, and services stay reachable | Not started |
| 2. Own engine | HTTP/1.1, HTTP/2, WebSockets, streaming, certificates, One Reading, limits | Twin Run shows no unexplained difference, and the attack tests pass | Not started |
| 3. First site | One low-risk site runs on the new engine | It works for real users, no difference is unexplained, and going back has been done | Not started |
| 4. Beyond parity | HTTP/3, caching, balancing, draining, container discovery, Migration Studio | Load, attack and failure tests pass for each part | Not started |
| 5. Takeover | Gateway replaces Caddy for a whole installation | A restore is rehearsed, and the way back still works | Not started |
| 6. Remote sites | Tunnels and connectors | Its own threat model, and revoking a connector closes access | Deferred |

Stage 4 does not block Stage 5: a site may move when everything it uses has passed.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T11:27:17+00:00 |
