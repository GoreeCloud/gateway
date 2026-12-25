# Threat model

This covers the design in [Architecture](ARCHITECTURE.md). No control here is built. Each test has to pass before Gateway can be a Candidate.

It draws on the published security notices of Caddy, Traefik, Pingora and nghttp2, read by title, severity and version on December 25, 2026. A notice is read in full before its test is written. Few of these faults are broken encryption. Most come from two parts reading one request differently, from an access check that goes missing without a word, and from a connection that is shared when it should not be.

## Borders

| Border | Rule |
| --- | --- |
| Internet to engine | Nothing is trusted. Limits come before reading |
| Engine to a service | The service may be hostile. Its answer cannot change rules or reach other visitors |
| Engine to sign-in | No answer means no |
| People and programs to control | Sign-in and a right for each action, also on the same computer |
| Control to engine | One checked version, checked again |
| Container engine to the discovery reader | Labels are text and never rules |
| Certificate issuer and DNS provider | Only for names that Gateway already has |
| Store and backup | Keys are apart and encrypted |

## Threats and tests

| Test | Threat | Seen elsewhere | Passes when |
| --- | --- | --- | --- |
| T01 | A path is read in two ways | [Caddy 78xx](https://github.com/caddyserver/caddy/security/advisories/GHSA-78xx-29qj-496p), [Caddy g7pc](https://github.com/caddyserver/caddy/security/advisories/GHSA-g7pc-pc7g-h8jh), [Traefik cp28](https://github.com/traefik/traefik/security/advisories/GHSA-cp28-5662-543f), [Traefik f52w](https://github.com/traefik/traefik/security/advisories/GHSA-f52w-8j3h-j724) | No spelling reaches a closed place, before or after a rewrite |
| T02 | A host is read in two ways | [Caddy r766](https://github.com/caddyserver/caddy/security/advisories/GHSA-r766-rf9f-588h), [Caddy x76f](https://github.com/caddyserver/caddy/security/advisories/GHSA-x76f-jf84-rqj8), [Pingora mgg9](https://github.com/cloudflare/pingora/security/advisories/GHSA-mgg9-6xw2-jfgp) | Every odd or double host is refused |
| T03 | A header in another spelling claims an identity | [Caddy 7r4p](https://github.com/caddyserver/caddy/security/advisories/GHSA-7r4p-vjf4-gxv4), [Caddy mwj6](https://github.com/caddyserver/caddy/security/advisories/GHSA-mwj6-mfrc-8vvq), [Traefik rf44](https://github.com/traefik/traefik/security/advisories/GHSA-rf44-j88r-hh8c), [Traefik v67p](https://github.com/traefik/traefik/security/advisories/GHSA-v67p-phpq-fc8x) | A service never sees a visitor's own claim |
| T04 | A connection to a service is shared by two people | [Traefik 3ccp](https://github.com/traefik/traefik/security/advisories/GHSA-3ccp-42pg-hgv6), [Traefik hrpp](https://github.com/traefik/traefik/security/advisories/GHSA-hrpp-p4fc-wwf8), [Caddy 6365](https://github.com/caddyserver/caddy/security/advisories/GHSA-6365-7ppr-5r92) | No answer reaches the wrong visitor in a long mixed run |
| T05 | The end of a request is read in two ways | [Pingora hj7x](https://github.com/cloudflare/pingora/security/advisories/GHSA-hj7x-879w-vrp7), [Pingora xq2h](https://github.com/cloudflare/pingora/security/advisories/GHSA-xq2h-p299-vjwv), [Traefik w4v4](https://github.com/traefik/traefik/security/advisories/GHSA-w4v4-9rw7-5326) | Known sets pass against several different services |
| T06 | Headers meant for one connection travel on | [Caddy 8qx7](https://github.com/caddyserver/caddy/security/advisories/GHSA-8qx7-j2v2-x6q5), [Pingora vx4q](https://github.com/cloudflare/pingora/security/advisories/GHSA-vx4q-2c55-cvmg) | None arrives on the other side |
| T07 | Client certificates are silently not asked for | [Caddy hffm](https://github.com/caddyserver/caddy/security/advisories/GHSA-hffm-g8v7-wrv7), [Traefik m3gr](https://github.com/traefik/traefik/security/advisories/GHSA-m3gr-xf9r-m4pm), [Traefik h422](https://github.com/traefik/traefik/security/advisories/GHSA-h422-c34x-hh7w) | A missing, damaged or conflicting setting closes the site |
| T08 | The name in the encryption and in the request differ | [Traefik fh26](https://github.com/traefik/traefik/security/advisories/GHSA-fh26-gfpp-7xxx), [Traefik 5r4w](https://github.com/traefik/traefik/security/advisories/GHSA-5r4w-85f3-pw66) | A mismatch is refused in every HTTP version |
| T09 | A time limit is missing in one protocol | [Caddy vcm3](https://github.com/caddyserver/caddy/security/advisories/GHSA-vcm3-56cf-hwwg), [Traefik 7ghq](https://github.com/traefik/traefik/security/advisories/GHSA-7ghq-v6jf-g56c), [Traefik 7vpc](https://github.com/traefik/traefik/security/advisories/GHSA-7vpc-68c2-vjw4) | Each limit is tested in each protocol |
| T10 | Little input costs much memory or work | [Traefik x5pf](https://github.com/traefik/traefik/security/advisories/GHSA-x5pf-cqh3-2gv8), [Pingora 7gpj](https://github.com/cloudflare/pingora/security/advisories/GHSA-7gpj-mj4q-x62x), [nghttp2 vx74](https://github.com/nghttp2/nghttp2/security/advisories/GHSA-vx74-f528-fxqg) | Memory stays under its limit during known attacks |
| T11 | The controls are reached without sign-in | [Caddy 879p](https://github.com/caddyserver/caddy/security/advisories/GHSA-879p-475x-rqh2), [Caddy x5w9](https://github.com/caddyserver/caddy/security/advisories/GHSA-x5w9-xh9r-mvfc) | Unsigned, foreign and underprivileged calls are refused |
| T12 | A redirect or extra rule leaves out the access check | [Traefik cjr6](https://github.com/traefik/traefik/security/advisories/GHSA-cjr6-pf59-jq29) | Each redirect and made rule is tested without signing in |
| T13 | A visitor's text is worked through as a placeholder | [Caddy m2w3](https://github.com/caddyserver/caddy/security/advisories/GHSA-m2w3-8f23-hxxf), [Caddy wwhq](https://github.com/caddyserver/caddy/security/advisories/GHSA-wwhq-w58m-w29c) | Placeholders in every field arrive unchanged |
| T14 | Secrets appear in logs or reports | [Traefik 42x2](https://github.com/traefik/traefik/security/advisories/GHSA-42x2-976f-ph52) | Planted secrets are found in no output |
| T15 | Files are served that nobody meant to publish | [Caddy jf74](https://github.com/caddyserver/caddy/security/advisories/GHSA-jf74-f69g-hcj9) | Every way out of the folder is refused |
| T16 | An extension reaches too far | [Traefik mr26](https://github.com/traefik/traefik/security/advisories/GHSA-mr26-95m4-7g93) | There is no way to load one into the engine |
| T17 | The visitor's address is made up | [Traefik 3q9r](https://github.com/traefik/traefik/security/advisories/GHSA-3q9r-p662-5j8m) | A made-up address changes no decision |
| T18 | A target leads to a private place, or changes after the check | Known class | Refused unless allowed. The checked address is the one used |
| T19 | The operator's own change opens or breaks something | Known class | Every planted bad change is refused or undone |
| T20 | Found containers publish themselves | Known class | No label opens anything |
| T21 | A part is swapped or outdated | Known class | A changed part stops the build |
| T22 | An issuer or DNS key is misused | Known class | A request for a foreign name is refused |

## Decisions

1. **Private keys stay in the engine for now.** Keeping them in another process needs a self-made part in the middle of OpenSSL, which is the greater risk today. No other process holds them. This is looked at again when Codi can call C.
2. **HTTP/2 is written in Codi,** a memory-safe language, with a budget for memory and work.
3. **HTTP/3 comes later** and is off by default at first. It is not needed for a Candidate.
4. **Rules that look into a body** read up to a fixed size. What is larger is refused.

## Risks that remain

- A very large flood needs help from the network provider.
- A new flaw in OpenSSL is repaired by updating the system.
- Codi is young, and its own security review comes first.
- Whoever has full rights on the server is out of reach for Gateway.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T11:27:17+00:00 |
