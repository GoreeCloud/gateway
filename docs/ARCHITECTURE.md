# Architecture

This is the intended design. Only the [first version of the engine](ENGINE.md) is built.

```text
Visitors ──► Engine ──► services
              ▲  │
  checked     │  └─ measurements without private content
  versions    │
Console, command line, API, MCP ──► Control ──► store
```

- **Engine:** receives requests and follows one checked version of the rules. It cannot change them.
- **Private keys** are held by the engine alone. The reason is in the [threat model](THREAT-MODEL.md).
- **Control:** drafts, checks, compares, applies and undoes, in a separate process with its own user. If it stops, traffic goes on.
- **Discovery reader:** a separate, read-only process that turns a container engine's list into plain facts.

## Path of a request

1. Limits for connections and time.
2. Encryption, and the name the visitor asks for.
3. One Reading: one fixed form, or refused.
4. The route.
5. Access. No answer means no.
6. Limits for rate, size and body.
7. The request is written anew from the fixed form and sent on.
8. The answer comes back in a stream.
9. A short record without private content.

## Configuration

One checked, versioned form in JSON is the truth. The console, command line and API all make the same drafts. A version never changes; applying one moves a pointer in a single step. A change names the version it was based on, so two people cannot overwrite each other. The store is one SQLite file.

## What Codi needs first

Codi 0.0.31 has encrypted connections, HTTP/1.1 that refuses ambiguous requests, streaming, SQLite and sign-in. It does not have WebSockets, HTTP/2, compression, HTTP/3, private sockets, client certificates, several certificates on one address, or certificate requests for ACME. These are built into Codi.

## Outside parts

| Part | Plan |
| --- | --- |
| Caddy, Nginx, Traefik | Not used. Twin Run compares the engine with them, and Migration Studio reads their settings |
| OpenSSL | Stays. Proven cryptography |
| HTTP/2 | To be written in Codi |
| QUIC and HTTP/3 | Open. OpenSSL's own QUIC is examined first |

## Open questions

- The exact form of the text file that people can write by hand.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.4 |
| External document version | 1.0.0 |
| Last edited | 2026-12-26T10:27:06+00:00 |
