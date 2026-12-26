# GoreeCloud Gateway

**One front door. Every rule proven.**

A self-hosted web gateway and reverse proxy. It encrypts connections, decides who may pass, sends each request to the right service, and explains what went wrong when something fails.

It is free and open source. There are no ads, trackers or paid features, and AI is optional and off.

> **In development.** The [first version of the engine](docs/ENGINE.md) runs with made-up sites. It is not ready for real ones, and there is no release yet.

## What will set it apart

| | |
| --- | --- |
| **One Reading** | Each request is read once, and every rule uses that same reading. A request that can be read in two ways is refused |
| **SafeApply** | A change is checked and tried before it is live, and undone by itself if health gets worse |
| **Twin Run** | Two gateways answer the same test requests, and every difference is explained |
| **Route Doctor** | Shows in plain words where a request stopped and what to do |
| **Access Simulator** | Shows who can reach what before a rule is live |
| **Exposure Ledger** | A lasting record of everything that is public. Nothing is public by default |

## How it will be built

| Part | Technology |
| --- | --- |
| Engine, control part and command line | [Codi](https://github.com/GoreeCloud/codi) |
| Encryption | OpenSSL. Gateway never brings its own cryptography |
| Web console | React and TypeScript with [GoreeCloud UI](https://github.com/GoreeCloud/gc-ui) |
| First platform | Linux on x86-64 and 64-bit ARM |

Gateway is an alternative of its own to Caddy, Nginx and Traefik, and not a control panel for one of them. The engine comes first. It has to prove, rule by rule, that it answers as the gateway it replaces.

## Find your way around

- [Roadmap](docs/ROADMAP.md)
- [Planned features](docs/PLANNED%20FEATURES.md) and [implemented features](docs/IMPLEMENTED%20FEATURES.md)
- [The engine](docs/ENGINE.md) and [architecture](docs/ARCHITECTURE.md)
- [Threat model](docs/THREAT-MODEL.md)
- [Integrations](docs/INTEGRATIONS.md)
- [Competitive objectives](docs/COMPETITIVE-OBJECTIVES.md)
- [Security and privacy](SECURITY.md)
- [Changelogs](docs/CHANGELOGS.md)

## Running your own

Your Gateway will use your own servers, names, keys and accounts. No GoreeCloud address, account or key is a default, and it sends nothing to GoreeCloud.

## License

[AGPL-3.0-only](LICENSE). If you change Gateway and offer it over a network, you share your changes. No outside code is included yet.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.4 |
| External document version | 1.0.0 |
| Last edited | 2026-12-26T10:27:06+00:00 |
