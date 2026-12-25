# Competitive objectives

Researched on December 25, 2026. Nothing is built, so nothing here says that Gateway is better.

## Faults to learn from

| Seen in 2026 | Source | What Gateway must pass |
| --- | --- | --- |
| One visitor could receive another's answer through a shared connection | [Traefik 3ccp](https://github.com/traefik/traefik/security/advisories/GHSA-3ccp-42pg-hgv6) | No answer crosses from one visitor to another |
| Header names in another spelling got past the identity check | [Traefik rf44](https://github.com/traefik/traefik/security/advisories/GHSA-rf44-j88r-hh8c), [Caddy f59h](https://github.com/caddyserver/caddy/security/advisories/GHSA-f59h-q822-g45g) | Identity headers are removed in every spelling |
| A redirect led to a protected service without sign-in | [Traefik cjr6](https://github.com/traefik/traefik/security/advisories/GHSA-cjr6-pf59-jq29) | A redirect can never remove an access check |
| A sign-in check and a proxy on one route could use the wrong connection | [Caddy 6365](https://github.com/caddyserver/caddy/security/advisories/GHSA-6365-7ppr-5r92) | Access checks and services never share connections |
| Client certificates were silently not asked for | [Caddy hffm](https://github.com/caddyserver/caddy/security/advisories/GHSA-hffm-g8v7-wrv7), [Traefik m3gr](https://github.com/traefik/traefik/security/advisories/GHSA-m3gr-xf9r-m4pm) | A site whose protection cannot be loaded does not start |

These are the makers' own notices. All 22 kinds of fault are in the [threat model](THREAT-MODEL.md).

## What people ask for

| Wish | Where | Stage |
| --- | --- | --- |
| Caching | [Traefik 878](https://github.com/traefik/traefik/issues/878) | 4 |
| Back up from the interface | [Nginx Proxy Manager 168](https://github.com/NginxProxyManager/nginx-proxy-manager/issues/168) | 1 |
| Drain a server | [Traefik 41](https://github.com/traefik/traefik/issues/41) | 4 |
| Rate limits | [Nginx Proxy Manager 116](https://github.com/NginxProxyManager/nginx-proxy-manager/issues/116) | 2 |
| Change settings in the interface | [Traefik 2481](https://github.com/traefik/traefik/issues/2481) | 1 |
| Short-lived certificates | [Caddy 7441](https://github.com/caddyserver/caddy/issues/7441) | 2 |

## What the others do well

Caddy: certificates by themselves and a readable file. Nginx: little memory and steady under load. Traefik: finds new containers. Nginx Proxy Manager: everything in a browser. Gateway must keep all four.

## Measures

Same machine, rules and encryption: requests in a second, slowest answers, memory, failed requests during a change, time to undo and time to find a planted fault. Results are published with the method, also when Gateway is slower.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T11:27:17+00:00 |
