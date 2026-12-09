# GoreeCloud Gateway

Gateway is an open-source, self-hosted application delivery and zero-trust networking platform planned to unify web serving, reverse proxying, automated HTTPS, dynamic service discovery, secure tunnels, identity-aware access, load balancing and operational diagnostics.

**Status: planning baseline with isolated Alpha.1 development candidate.** The Go CLI implements validation, change planning and a loopback-only HTTP reverse proxy. No production installation, completed integration, release or deployment is claimed. The planned control plane is Go with a first-party React/TypeScript console, qualified protocol foundations and later native clients. Core networking will work without AI. No ads or paywalled features are planned.

## Documentation

- [Roadmap](docs/ROADMAP.md)
- [Planned features](docs/PLANNED%20FEATURES.md)
- [Implemented features](docs/IMPLEMENTED%20FEATURES.md)
- [Competitive objectives](docs/COMPETITIVE-OBJECTIVES.md)
- [Integrations](docs/INTEGRATIONS.md)
- [Changelogs](docs/CHANGELOGS.md)

## License and security

GNU Affero General Public License v3.0; see [LICENSE](LICENSE). Upstream implementations are candidates only; all imported dependencies require license and security review. Do not submit secrets or real infrastructure details in public reports. No operational security guarantees are made for this planning repository.

## Isolated development smoke test

Use Go 1.27.4 and Python 3. Do not use real service origins or expose the listener to other networks.

```sh
go test -race ./...
go build -o gateway ./cmd/gateway
./gateway validate examples/local.json
python3 tests/smoke.py ./gateway
```

The smoke test starts synthetic loopback processes and stops them. The CLI also offers `plan OLD NEW` and `serve CONFIG`. This proof accepts only explicit numeric loopback endpoints and plain HTTP; it has no authentication, HTTPS, external exposure, remote management or persistent configuration. See [Alpha.1 limitations](docs/ALPHA1.md).
