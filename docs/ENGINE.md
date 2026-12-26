# The engine

The first version. It takes requests, finds their route, and passes both directions on bit by bit. It is written in [Codi](https://github.com/GoreeCloud/codi) and is **not ready for real websites**: see [what is missing](#what-is-missing).

## Try it

Build Codi, then:

```sh
codi build gateway.codi -o gateway
./gateway check examples/two-sites.json
./gateway explain examples/two-sites.json photos.example.test/admin
./gateway serve examples/two-sites.json
```

- `check` reads the settings and says whether they are complete.
- `explain` says what would happen to an address, and why, without sending anything.
- `serve` runs until it is asked to stop. It then finishes what it has begun.

## Settings

One JSON file. The [example](../examples/two-sites.json) shows its form.

| Setting | Meaning |
| --- | --- |
| `version` | Always 1 |
| `listen` | `address` and `port`. With `certificate` and `key`, two files, the connection is encrypted. Without them, only addresses of this computer are allowed. The key may be readable by its owner alone |
| `limits` | `connections` at once, up to 250. `body`, the most bytes that a request may bring. `pause_ms`, how long either side may stop. `idle_ms`, how long a connection may rest |
| `sites` | Each has a `name` and `routes` |
| `path` | Covers itself and everything below it. The longest one that fits decides |
| `access` | `public` or `closed`. It has to be there |
| `service` | Where the service is, such as `http://127.0.0.1:9001`. It can't have a path |
| `methods`, `body` | Optional. Only these methods, and at most this many bytes |

A file with anything unknown, missing or doubled is refused as a whole. So a slip of the pen never opens something.

## What it promises

- **Nothing is public by itself.** A route without `access` is refused. A closed route also covers other spellings, such as `/Admin`.
- **One Reading.** The path is understood once and written anew for the service. Two slashes in a row, hidden slashes, dots that lead out and unclear lengths are refused.
- **Only the gateway says who asks.** `X-Forwarded-For` and everything like it is removed from the visitor's request in every spelling, and set anew.
- **What belongs to one connection stays there,** in both directions.
- **A missing end is never hidden.** If one side breaks off, the other one sees it.
- **Every request to a service has its own connection.** None is shared.
- **It writes down no addresses, cookies or names of visitors.** Trouble with a service names the site and the route.

## What is missing

- **One certificate for all sites.** Several come next.
- **The service gets its own address as `Host`,** and the name that the visitor asked for as `X-Forwarded-Host`. Many services need the first to be the second. Codi can't do that yet.
- No HTTP/2, WebSocket or compression, and no certificates by itself.
- No sign-in, rate limits, health checks or records of requests.
- Error pages are plain text until their drawings are approved.
- Each connection takes a thread, and 250 at once is the most.
- It was only tested on Linux on x86-64, with made-up sites. It was not compared with another gateway yet.

## Tests

`python3 tests/engine.py PATH-TO-CODI` puts the engine between made-up visitors and services and looks at every byte on both sides. It runs twice, the second time with every piece of memory counted.

| Document control | Value |
| --- | --- |
| Status | In development |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-26T10:27:06+00:00 |
