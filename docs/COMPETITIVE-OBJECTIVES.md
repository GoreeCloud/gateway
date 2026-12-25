# Competitive objectives

Researched on December 25, 2026. Nothing is built, so nothing here says that Gateway is better.

## Faults to learn from

| Seen in 2026 | Source | What Gateway must pass |
| --- | --- | --- |
| One user could receive another's answer through a shared connection in Traefik; the report names the same root cause in Caddy | [CVE-2026-71324](https://advisories.gitlab.com/golang/github.com/traefik/traefik/CVE-2026-71324/) | No answer crosses from one visitor to another |
| Header names in another spelling got past Traefik's identity check | [CVE-2026-88879](https://access.redhat.com/security/cve/cve-2026-88879) | Identity headers are removed in every spelling |
| A redirect dropped sign-in and address limits in Traefik 3.7 | [CVE-2026-88877](https://www.thehackerwire.com/vulnerability/CVE-2026-88877/) | A redirect can never remove an access check |
| A sign-in check and a proxy on one route could use the wrong connection in Caddy | [GHSA-6365-7ppr-5r92, in Caddy's releases](https://github.com/caddyserver/caddy/releases) | Access checks and services never share connections |

Each fault is checked against the maker's own notice before it becomes a test.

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
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T10:36:47+00:00 |
