#!/usr/bin/env python3
"""The engine between made-up visitors and made-up services on this computer. Usage: tests/engine.py CODI [megabytes] [seed]"""
# SPDX-License-Identifier: AGPL-3.0-only
import copy, json, os, random, re, signal, socket, ssl, subprocess, sys, tempfile, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
done = bad = 0
def ok(good, what, seen=''):
    global done, bad
    done += 1
    if not good: bad += 1; print(f'FAIL  {what}\n      {str(seen)[:700]}', flush=True)
def until(f, seconds=5):
    end = time.monotonic() + seconds
    while not f():
        if time.monotonic() > end: return False
        time.sleep(.01)
    return True

class Service:
    """Keeps every request exactly as it arrived."""
    def __init__(self, name):
        self.name = name; self.seen = []; self.s = socket.create_server(('127.0.0.1', 0), backlog=128); self.port = self.s.getsockname()[1]; threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        while True: c, _ = self.s.accept(); threading.Thread(target=self.one, args=(c,), daemon=True).start()
    def one(self, c):
        with c:
            try: self.talk(c)
            except OSError: pass
    def talk(self, c):
        f = c.makefile('rb'); head = b''
        while not head.endswith(b'\r\n\r\n'):
            line = f.readline()
            if not line: return
            head += line
        lines = head.decode('latin-1').split('\r\n'); method, target, _ = lines[0].split(' '); fields = {}
        for l in lines[1:-2]: k, v = l.split(':', 1); fields.setdefault(k.lower(), []).append(v.strip())
        me = {'method': method, 'target': target, 'fields': fields, 'size': 0, 'body': b'', 'whole': False}; self.seen.append(me); path = target.split('?')[0]
        def got(p): me['size'] += len(p); me['body'] += p if me['size'] < 1000000 else b''
        if fields.get('transfer-encoding') == ['chunked']:
            while True:
                size = f.readline()
                if not size: return
                n = int(size, 16); left = n
                while left:
                    p = f.read(min(left, 65536))
                    if not p: return
                    got(p); left -= len(p)
                f.readline()
                if not n: break
        else:
            left = int(fields.get('content-length', ['0'])[0])
            while left:
                p = f.read(min(left, 65536))
                if not p: return
                got(p); left -= len(p)
        me['whole'] = True; send = lambda status, extra, body: c.sendall(f'HTTP/1.1 {status} X\r\n{extra}Content-Length: {len(body)}\r\nConnection: close\r\n\r\n'.encode() + (b'' if method == 'HEAD' else body))
        if path.startswith('/large/'):
            n = int(path.split('/')[2]); block = b'0123456789abcdef' * 4096; c.sendall(b'HTTP/1.1 200 X\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n')
            for _ in range(n * 16): c.sendall(b'10000\r\n' + block + b'\r\n')
            c.sendall(b'0\r\n\r\n')
        elif path == '/slow': time.sleep(3); send(200, '', b'late')
        elif path == '/cut': c.sendall(b'HTTP/1.1 200 X\r\nContent-Length: 1000\r\n\r\nhalf')
        elif path == '/damaged': c.sendall(b'HTTP/1.1 200 X\r\nContent-Length: 4\r\nContent-Length: 5\r\n\r\nhalf')
        elif path == '/news': c.sendall(b'HTTP/1.1 200 X\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n6\r\nfirst\n\r\n'); time.sleep(1); c.sendall(b'7\r\nsecond\n\r\n0\r\n\r\n')
        elif path == '/headers': send(200, 'Connection: X-Inner, close\r\nX-Inner: secret\r\nKeep-Alive: timeout=5\r\nProxy-Authenticate: Basic\r\nUpgrade: h2c\r\nSet-Cookie: a=1\r\nSet-Cookie: b=2; Path=/\r\nETag: "x"\r\n', b'ok')
        elif path == '/none': c.sendall(b'HTTP/1.1 204 X\r\nETag: "x"\r\n\r\n')
        elif path == '/same': c.sendall(b'HTTP/1.1 304 X\r\nETag: "x"\r\n\r\n')
        elif path == '/echo': send(200, '', me['body'])
        else: send(200, 'Content-Type: text/plain\r\n', self.name.encode())

class Gateway:
    def __init__(self, program, settings, folder, tls=None):
        self.file = folder / f'{random.randrange(1 << 60)}.json'; self.file.write_text(json.dumps(settings)); self.said = []; self.tls = tls
        self.p = subprocess.Popen([program, 'serve', self.file], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); first = self.p.stdout.readline(); m = re.search(r'port (\d+)', first); self.port = int(m[1]) if m else 0; ok(self.port, 'the gateway starts', first or self.p.stderr.read())
        threading.Thread(target=lambda: self.said.extend(l.rstrip('\n') for l in self.p.stdout), daemon=True).start()
    def raw(self, data, wait=20):
        c = socket.create_connection(('127.0.0.1', self.port), wait); c = self.tls.wrap_socket(c) if self.tls else c; out = b''
        with c:
            try:
                c.sendall(data)
                if not self.tls: c.shutdown(socket.SHUT_WR)
            except OSError: pass
            try:
                while p := c.recv(65536): out += p
            except OSError: pass
        return out
    def ask(self, host, target, method='GET', headers=(), body=None, chunked=False):
        h = [f'{method} {target} HTTP/1.1', f'Host: {host}', 'Connection: close', *headers]
        if chunked: h.append('Transfer-Encoding: chunked'); body = b''.join(b'%x\r\n%s\r\n' % (len(p), p) for p in (body[i:i + 9000] for i in range(0, len(body), 9000))) + b'0\r\n\r\n'
        elif body is not None: h.append(f'Content-Length: {len(body)}')
        return parsed(self.raw(('\r\n'.join(h) + '\r\n\r\n').encode('latin-1') + (body or b'')))
    def most_memory(self): return int(re.search(r'VmHWM:\s*(\d+)', Path(f'/proc/{self.p.pid}/status').read_text())[1]) // 1024
    def end(self):
        self.p.send_signal(signal.SIGTERM)
        try: self.p.wait(20)
        except subprocess.TimeoutExpired: self.p.kill(); self.p.wait()
        return self.p.returncode, self.p.stderr.read()
def parsed(data):
    head, sep, rest = data.partition(b'\r\n\r\n')
    if not sep: return 0, {}, data, False
    lines = head.decode('latin-1').split('\r\n'); fields = {}
    for l in lines[1:]: k, v = l.split(':', 1); fields.setdefault(k.lower(), []).append(v.strip())
    if 'chunked' in fields.get('transfer-encoding', []):
        body = b''
        while True:
            size, sep, rest = rest.partition(b'\r\n')
            if not sep: return int(lines[0].split()[1]), fields, body, False
            n = int(size, 16); body += rest[:n]
            if not n: return int(lines[0].split()[1]), fields, body, rest == b'\r\n'
            rest = rest[n + 2:]
    n = int(fields.get('content-length', ['0'])[0]); return int(lines[0].split()[1]), fields, rest, len(rest) == n

def run(program, checked, megabytes, seed, t):
    R = random.Random(seed); a, b = Service('a'), Service('b'); dead = socket.create_server(('127.0.0.1', 0)); gone = dead.getsockname()[1]; dead.close(); at = lambda s: f'http://127.0.0.1:{s.port}'
    base = {'version': 1, 'listen': {'address': '127.0.0.1', 'port': 0}, 'limits': {'connections': 64, 'body': 1 << 40, 'pause_ms': 1000, 'idle_ms': 1000}, 'sites': [
        {'name': 'a.test', 'routes': [{'path': '/', 'access': 'public', 'service': at(a)}, {'path': '/admin', 'access': 'closed'}, {'path': '/admin/open', 'access': 'public', 'service': at(b)}, {'path': '/small', 'access': 'public', 'service': at(a), 'body': 1000}, {'path': '/read', 'access': 'public', 'service': at(a), 'methods': ['GET', 'HEAD']}]},
        {'name': 'b.test', 'routes': [{'path': '/only', 'access': 'public', 'service': at(b)}, {'path': '/gone', 'access': 'public', 'service': f'http://127.0.0.1:{gone}'}]}]}

    # The settings. Each slip has to be refused as a whole, with words that say where it is.
    def check(j): f = t / 'c.json'; f.write_text(j if isinstance(j, str) else json.dumps(j)); r = subprocess.run([program, 'check', f], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
    code, said = check(base); ok(code == 0 and 'Sites: 2, routes: 7' in said, 'good settings are taken', said); code, said = check((ROOT / 'examples/two-sites.json').read_text()); ok(code == 0, 'the example is good', said)
    def slip(what, change, word):
        j = copy.deepcopy(base); change(j); code, said = check(j); ok(code not in (0, 99) and word in said and 'panic' not in said, f'refused: {what}', (code, said))
    site = lambda j: j['sites'][0]; route = lambda j, i=0: j['sites'][0]['routes'][i]
    for what, change, word in [
        ('an unknown setting', lambda j: j.update(acces='public'), '`acces`'), ('an unknown setting in a route', lambda j: route(j).update(acess='public'), '`acess`'), ('a route that says nothing about access', lambda j: route(j).pop('access'), '`access`'), ('an unknown access', lambda j: route(j).update(access='open'), 'open'),
        ('another version', lambda j: j.update(version=2), '`version`'), ('no version', lambda j: j.pop('version'), '`version`'), ('no sites', lambda j: j.update(sites=[]), '`sites`'), ('a site without routes', lambda j: site(j).update(routes=[]), 'no routes'), ('a site twice', lambda j: j['sites'].append(site(j)), 'twice'), ('a route twice', lambda j: site(j)['routes'].append(route(j)), 'two routes'),
        ('large letters in a name', lambda j: site(j).update(name='A.test'), 'name of a site'), ('a star', lambda j: site(j).update(name='*'), 'name of a site'), ('a name with a port', lambda j: site(j).update(name='a.test:80'), 'name of a site'), ('a name with a dot at the end', lambda j: site(j).update(name='a.test.'), 'name of a site'),
        ('a path without a slash', lambda j: route(j, 1).update(path='admin'), 'slash'), ('a path that leads out', lambda j: route(j, 1).update(path='/x/../admin'), 'out of its folder'), ('two slashes', lambda j: route(j, 1).update(path='//admin'), 'two slashes'), ('a slash at the end', lambda j: route(j, 1).update(path='/admin/'), 'ends with a slash'),
        ('a closed route with a service', lambda j: route(j, 1).update(service=at(a)), 'closed'), ('a public route without one', lambda j: route(j).pop('service'), 'service'), ('a service with a path', lambda j: route(j).update(service=at(a) + '/x'), 'port'), ('a service without a port', lambda j: route(j).update(service='http://127.0.0.1'), 'port'), ('a service with a password', lambda j: route(j).update(service='http://u:p@127.0.0.1:80'), 'port'), ('another kind of service', lambda j: route(j).update(service='file:///etc/passwd'), 'http://'), ('port 0', lambda j: route(j).update(service='http://127.0.0.1:0'), 'port'), ('port 080', lambda j: route(j).update(service='http://127.0.0.1:080'), 'port'),
        ('itself as a service', lambda j: (j['listen'].update(port=8099), route(j).update(service='http://localhost:8099')), 'circles'), ('TRACE', lambda j: route(j, 4).update(methods=['TRACE']), 'TRACE'), ('no methods', lambda j: route(j, 4).update(methods=[]), 'empty'), ('a larger body than allowed at all', lambda j: route(j).update(body=1 << 41), '`body`'), ('too many connections', lambda j: j['limits'].update(connections=1000), '`connections`'), ('a number as text', lambda j: j['listen'].update(port='80'), '`port`'), ('a certificate without a key', lambda j: j['listen'].update(certificate='x'), 'key')]: slip(what, change, word)
    code, said = check(json.dumps(base).replace('"version": 1', '"version": 1, "version": 1')); ok(code not in (0, 99) and 'twice' in said, 'refused: a setting twice', said)
    for junk in ('', '{', '[]', 'null', '{"version": 1e999}', '\0', '[' * 100000): code, said = check(junk); ok(code not in (0, 99) and code > 0, f'refused: {junk[:20]!r}', (code, said[:200]))

    g = Gateway(program, base, t); clear = lambda: (a.seen.clear(), b.seen.clear())
    # Which route takes a request. Whatever is refused must never reach a service.
    for host, target, method, status, who in [('a.test', '/', 'GET', 200, a), ('A.TEST:8443', '/', 'GET', 200, a), ('a.test', '/x/y?z=/admin', 'GET', 200, a), ('a.test', '/administrator', 'GET', 200, a), ('a.test', '/admin/open/x', 'GET', 200, b), ('b.test', '/only', 'GET', 200, b), ('b.test', '/only/x', 'GET', 200, b), ('a.test', '/read', 'GET', 200, a), ('a.test', '/x', 'PROPFIND', 200, a),
        ('a.test', '/admin', 'GET', 403, None), ('a.test', '/admin/', 'GET', 403, None), ('a.test', '/admin/x', 'POST', 403, None), ('a.test', '/Admin', 'GET', 403, None), ('a.test', '/%61dmin', 'GET', 403, None), ('a.test', '/ADMIN/x', 'GET', 403, None), ('b.test', '/', 'GET', 404, None), ('b.test', '/onlyx', 'GET', 404, None), ('a.test', '/read', 'POST', 405, None), ('a.test', '/', 'TRACE', 405, None),
        ('c.test', '/', 'GET', 421, None), ('a.test.', '/', 'GET', 421, None), ('127.0.0.1', '/', 'GET', 421, None), ('a.test@c.test', '/', 'GET', 400, None)]:
        clear(); r = g.ask(host, target, method); n = len(a.seen) + len(b.seen); ok(r[0] == status and n == (who is not None) and (not who or (len(who.seen) == 1 and r[2] == who.name.encode())), f'{method} {host}{target} gives {status}', (r, n))
    clear(); r = parsed(g.raw(b'GET http://a.test/admin HTTP/1.1\r\nHost: b.test\r\nConnection: close\r\n\r\n')); ok(r[0] == 403 and not a.seen + b.seen, 'a whole address in the first line counts, and not the header', r)
    # One Reading: what can be read in two ways is refused, and everything else is written anew.
    for target in ['//admin', '/x//admin', '/./admin', '/x/../admin', '/x/%2e%2e/admin', '/%2e/admin', '/x%2fadmin', '/x%5cadmin', '/x\\admin', '/a%00b', '/a%0d%0ab', '/%zz', '/%', 'admin', '*']: clear(); r = g.ask('a.test', target); ok(r[0] == 400 and not a.seen + b.seen, f'{target} is refused', r)
    for target, sent in [('/a%20b', '/a%20b'), ('/%7Euser', '/~user'), ('/x;y=1', '/x%3By=1'), ('/admin;x', '/admin%3Bx'), ('/%C3%BC', '/%C3%BC'), ('/a%252e%252e', '/a%252e%252e'), ("/!$&'()*+,=:@-._~", "/!$&'()*+,=:@-._~"), ('/x?a=%2F..%2F&b=//', '/x?a=%2F..%2F&b=//'), ('/%3Fx', '/%3Fx'), ('/%23x', '/%23x'), ('/"<>', '/%22%3C%3E')]: clear(); r = g.ask('a.test', target); ok(r[0] == 200 and [x['target'] for x in a.seen] == [sent], f'{target} arrives as {sent}', (r, a.seen))
    # What a visitor says about itself does not arrive in any spelling, and what belongs to one connection stays there.
    lies = ['X-Forwarded-For: 6.6.6.6', 'x-forwarded-for: 6.6.6.6', 'X_Forwarded_For: 6.6.6.6', 'X-Forwarded_For: 6.6.6.6', 'X-Forwarded-Host: evil', 'X-Forwarded-Proto: https', 'X-Forwarded-User: root', 'Forwarded: for=6.6.6.6', 'X-Real-IP: 6.6.6.6', 'Remote-User: root', 'REMOTE_USER: root', 'Remote-Groups: admins', 'X-Auth-User: root', 'X-authentik-username: root', 'X-WebAuth-User: root', 'X-GoreeCloud-User: root', 'True-Client-IP: 6.6.6.6', 'X-Original-URL: /admin', 'X-Rewrite-URL: /admin', 'X-HTTP-Method-Override: DELETE', 'Via: 1.1 x', 'Proxy-Authorization: Basic x', 'Proxy-Connection: x', 'Keep-Alive: x', 'TE: trailers', 'Upgrade: h2c', 'X.Odd: 1']
    clear(); r = g.ask('a.test', '/', headers=[*lies, 'Connection: X-Mine, close', 'X-Mine: secret', 'Cookie: c=1', 'Authorization: Bearer x', 'X-Custom: yes', 'Accept: text/html', 'User-Agent: me']); f = a.seen[0]['fields'] if a.seen else {}
    ok(r[0] == 200 and f.get('x-forwarded-for') == ['127.0.0.1'] and f.get('x-forwarded-host') == ['a.test'] and f.get('x-forwarded-proto') == ['http'], 'only the gateway says who asks', f); ok(not re.search('6\\.6\\.6|evil|root|admin|DELETE|secret|h2c|_|x\\.odd', json.dumps(f)), 'no lie arrives', f); ok(all(f.get(k) == [v] for k, v in (('cookie', 'c=1'), ('authorization', 'Bearer x'), ('x-custom', 'yes'), ('accept', 'text/html'), ('user-agent', 'me'))), 'and everything else does', f)
    r = g.ask('a.test', '/headers'); ok(r[0] == 200 and r[1].get('set-cookie') == ['a=1', 'b=2; Path=/'] and r[1].get('etag') == ['"x"'] and not {'x-inner', 'keep-alive', 'proxy-authenticate', 'upgrade'} & set(r[1]) and r[1].get('connection') == ['close'], 'the same on the way back', r)
    # Bodies.
    for i in range(120): clear(); body = R.randbytes(R.choice([0, 1, 5, 9000, 70000, 300000])); ch = R.random() < .5; r = g.ask('a.test', '/echo', 'POST', body=body, chunked=ch); ok(r[0] == 200 and r[2] == body and r[3] and a.seen[0]['whole'], f'{len(body)} bytes go there and back', (r[0], len(r[2]), ch))
    for n, ch, status in [(1000, 0, 200), (1000, 1, 200), (1001, 0, 413), (1001, 1, 413), (90000, 1, 413)]: clear(); r = g.ask('a.test', '/small', 'POST', body=b'x' * n, chunked=ch); ok(r[0] == status and all(x['whole'] == (status == 200) for x in a.seen) and (status == 200 or ch or not a.seen), f'{n} bytes where 1000 may pass give {status}', (r[0], a.seen and a.seen[0]['whole']))
    for path, status in (('/none', 204), ('/same', 304)): r = g.ask('a.test', path); ok(r[0] == status and r[2] == b'' and r[1].get('etag') == ['"x"'], f'{status} has no body', r)
    r = g.raw(b'HEAD /x HTTP/1.1\r\nHost: a.test\r\nConnection: close\r\n\r\n'); ok(r.startswith(b'HTTP/1.1 200') and b'Content-Length: 1\r\n' in r and r.endswith(b'\r\n\r\n'), 'HEAD says how long it would be', r)
    # Two requests in one, and requests hidden in others.
    clear(); r = g.raw(b'GET /1 HTTP/1.1\r\nHost: a.test\r\n\r\nGET /2 HTTP/1.1\r\nHost: b.test\r\nConnection: close\r\n\r\n'); ok(r.count(b'HTTP/1.1 ') == 2 and [x['target'] for x in a.seen] == ['/1'] and not b.seen, 'each request of a connection gets its own route', (r, a.seen, b.seen))
    hidden = b'GET /hidden HTTP/1.1\r\nHost: a.test\r\n\r\n'
    for what, lines, body in [('two lengths', 'Content-Length: 0\r\nContent-Length: 5', b''), ('a length and pieces', 'Content-Length: 5\r\nTransfer-Encoding: chunked', b'0\r\n\r\n'), ('odd pieces', 'Transfer-Encoding: xchunked', b'0\r\n\r\n'), ('a space before the colon', 'Content-Length : 5', b''), ('a folded line', 'X: a\r\n Content-Length: 5', b''), ('a length with a sign', 'Content-Length: +5', b''), ('two hosts', 'Host: b.test', b''), ('a bare line end', 'X: a\nContent-Length: 40', b''), ('a damaged piece', 'Transfer-Encoding: chunked', b'5\r\nhello!!\r\n0\r\n\r\n')]:
        clear(); r = g.raw(f'POST /x HTTP/1.1\r\nHost: a.test\r\n{lines}\r\n\r\n'.encode() + body + hidden); ok(r.count(b'HTTP/1.1 ') == 1 and re.match(rb'HTTP/1.1 (400|501)', r) and not any('hidden' in x['target'] or x['whole'] for x in a.seen + b.seen), f'{what} hides nothing', (r, a.seen))
    # When something fails.
    r = g.ask('b.test', '/gone'); ok(r[0] == 502 and b'127.0.0.1' not in r[2] and str(gone).encode() not in r[2], 'a service that is gone gives 502, without details', r); r = g.ask('a.test', '/slow'); ok(r[0] == 504, 'one that is silent gives 504', r); r = g.ask('a.test', '/damaged'); ok(r[0] == 502, 'a damaged answer gives 502', r); r = g.ask('a.test', '/cut'); ok(r[0] == 200 and not r[3], 'half an answer is seen to be half', r)
    clear(); g.raw(b'POST /x HTTP/1.1\r\nHost: a.test\r\nContent-Length: 1000\r\n\r\nhalf'); ok(until(lambda: a.seen) and not a.seen[0]['whole'], 'half a request is seen to be half', a.seen)
    ok(until(lambda: any('b.test, route /gone' in x for x in g.said)), 'the owner is told', g.said); g.ask('a.test', '/private-place?secret=1', headers=['Cookie: hush']); g.ask('b.test', '/gone/private-place?secret=1'); time.sleep(.1); ok(not any(w in x for x in g.said for w in ('private', 'secret', 'hush', '/cut', '/slow')), 'and not what anybody looked at', g.said)
    with socket.create_connection(('127.0.0.1', g.port), 5) as c: c.sendall(b'GET /news HTTP/1.1\r\nHost: a.test\r\n\r\n'); start = time.monotonic(); got = b''; [got := got + c.recv(4096) for _ in range(5) if b'first' not in got]; ok(b'first' in got and time.monotonic() - start < .8, 'news arrive when they happen', got)
    # More than fits into memory.
    with socket.create_connection(('127.0.0.1', g.port), 60) as c:
        c.sendall(f'GET /large/{megabytes} HTTP/1.1\r\nHost: a.test\r\nConnection: close\r\n\r\n'.encode()); n = 0; last = b''; start = time.monotonic()
        while p := c.recv(1 << 20): n += len(p); last = (last + p)[-9:]
        down = megabytes / (time.monotonic() - start); ok(n > megabytes << 20 and last.endswith(b'0\r\n\r\n'), f'{megabytes} MB come down', (n, last))
    clear()
    with socket.create_connection(('127.0.0.1', g.port), 60) as c:
        c.sendall(f'POST /up HTTP/1.1\r\nHost: a.test\r\nConnection: close\r\nContent-Length: {megabytes << 20}\r\n\r\n'.encode()); start = time.monotonic(); block = b'x' * (1 << 20)
        for _ in range(megabytes): c.sendall(block)
        got = c.recv(4096); up = megabytes / (time.monotonic() - start); ok(b'200' in got[:15] and a.seen[0]['size'] == megabytes << 20, f'{megabytes} MB go up', (got, a.seen and a.seen[0]['size']))
    memory = g.most_memory(); ok(checked or memory < 60, 'without being held', f'{memory} MB')
    # Many at once.
    wrong = []
    def visitor(k):
        r = random.Random(f'{seed} {k}')
        for _ in range(15): body = r.randbytes(r.choice([0, 100, 50000])); got = g.ask('a.test', '/echo', 'POST', body=body, chunked=r.random() < .5); got[2] == body or wrong.append((got[0], len(body)))
    jobs = [threading.Thread(target=visitor, args=(k,)) for k in range(24)]; [j.start() for j in jobs]; [j.join() for j in jobs]; ok(not wrong, 'nobody gets what belongs to somebody else', wrong[:5])
    start = time.monotonic(); code, err = g.end(); ok(code == 0 and ('all released' in err if checked else not err) and time.monotonic() - start < 3, 'ends when asked to, and gives everything back', (code, err))
    # Encrypted, with a key that only its owner may read.
    key, cert = t / 'key.pem', t / 'cert.pem'; subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes', '-days', '2', '-subj', '/CN=a.test', '-addext', 'subjectAltName=DNS:a.test', '-keyout', key, '-out', cert], check=True, capture_output=True)
    safe = copy.deepcopy(base); safe['listen'].update(certificate=str(cert), key=str(key)); key.chmod(0o644); f = t / 'open.json'; f.write_text(json.dumps(safe)); r = subprocess.run([program, 'serve', f], capture_output=True, text=True, timeout=20); ok(r.returncode not in (0, 99) and 'others on this computer may read this key' in r.stderr, 'a key that others may read is refused', r)
    key.chmod(0o600); trust = ssl.create_default_context(cafile=cert); trust.check_hostname = False; g = Gateway(program, safe, t, trust); clear(); r = g.ask('a.test', '/x', 'POST', body=b'y' * 200000); ok(r[0] == 200 and a.seen[0]['fields'].get('x-forwarded-proto') == ['https'] and a.seen[0]['size'] == 200000, 'the same, encrypted', (r[0], a.seen)); code, err = g.end(); ok(code == 0, 'and ends well', (code, err))
    wide = copy.deepcopy(base); wide['listen']['address'] = '0.0.0.0'; f.write_text(json.dumps(wide)); r = subprocess.run([program, 'serve', f], capture_output=True, text=True, timeout=20); ok(r.returncode not in (0, 99) and 'certificate' in r.stderr, 'without a certificate it only serves this computer', r)
    return f'down {down:.0f} MB/s, up {up:.0f} MB/s, at most {memory} MB'

if __name__ == '__main__':
    codi = sys.argv[1]; megabytes = int(sys.argv[2]) if len(sys.argv) > 2 else 300; seed = int(sys.argv[3]) if len(sys.argv) > 3 else random.randrange(1 << 32)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for checked in (False, True):
            p = t / f'gateway{checked:d}'; r = subprocess.run([codi, 'build', ROOT / 'gateway.codi', '-o', p, *(['--check-memory'] if checked else [])], capture_output=True, text=True); ok(r.returncode == 0, 'builds', r.stderr)
            if r.returncode: break
            print(('with every allocation counted: ' if checked else 'as it is used: ') + run(str(p), checked, 20 if checked else megabytes, seed, t), flush=True)
    print(f'the engine: {done} checks, {bad} failed, seed {seed}'); sys.exit(bad > 0)
