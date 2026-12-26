# Security and privacy

> Mostly planned. Rules 1 and 2 hold in the [first version of the engine](docs/ENGINE.md), and each request to a service has its own connection. Threats and their tests are in the [threat model](docs/THREAT-MODEL.md).

## Rules

1. Each request is read once into one fixed form. What can be read in two ways is refused.
2. Headers that claim an identity are removed from a visitor's request in every spelling. Only Gateway sets them.
3. Access belongs to the route. A redirect or rewrite can never remove it, and a route without a policy cannot go live.
4. Connections are not shared between access checks and services, and are closed after anything unclear.
5. The controls need sign-in and a right for each action, also on the same computer.
6. The service runs without administrator rights, with a read-only system and only the folders it needs.
7. Every release is signed, has checksums and a list of its parts, and can be taken back.

## Privacy

- Records leave out query text, cookies and bodies, and shorten network addresses. They end by themselves.
- Measurements stay on the server. Analytics is off until someone agrees to it.
- Nothing is sent to GoreeCloud.

## Report a problem

Use [private vulnerability reporting](https://github.com/GoreeCloud/gateway/security/advisories/new). Please do not open a public issue for a security problem.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.3 |
| External document version | 1.0.0 |
| Last edited | 2026-12-26T10:27:06+00:00 |
