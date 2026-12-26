# Implemented features

Nothing is released. This is in the source, on Linux on x86-64, built with Codi 0.0.31 and tested with made-up sites by `tests/engine.py`.

| Feature | What works | What does not |
| --- | --- | --- |
| Checked settings | One JSON file, refused as a whole when anything is unknown, missing, doubled or unclear | No change without a restart |
| Routes by name, path and method | The longest path decides. Closed routes, also in other spellings | No rules on headers or bodies, no redirects or rewrites |
| One Reading | Unclear paths, lengths and hosts are refused. The path is written anew | HTTP/1.1 only |
| Passing on bit by bit | Files larger than memory in both directions, and news as they happen | No HTTP/2, WebSocket or compression |
| Who asks | False claims are removed in every spelling and set anew | `Host` is the service's own address |
| Encryption | TLS 1.2 and 1.3 through OpenSSL, with one certificate | Several certificates, renewal |
| `explain` | Says what would happen to an address | It does not look at the service |

An entry is added only with the exact version, the platform it was tested on, the test and its result, and what does not work yet.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-26T10:27:06+00:00 |
