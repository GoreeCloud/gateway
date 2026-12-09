# SPDX-License-Identifier: AGPL-3.0-only
"""Synthetic loopback executable test. No production configuration or network."""
import http.client
import http.server
import json
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time

binary = str(pathlib.Path(sys.argv[1]).resolve())
class Origin(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"gateway synthetic origin")
    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *_):
        pass

with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Origin) as origin:
    thread = threading.Thread(target=origin.serve_forever, daemon=True)
    thread.start()
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        port = reserve.getsockname()[1]
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "config.json"
        config = {"listen": f"127.0.0.1:{port}", "routes": [{"id":"demo","host":"demo.test","path":"/","upstream":f"http://127.0.0.1:{origin.server_port}"}]}
        p.write_text(json.dumps(config))
        valid = json.loads(subprocess.check_output([binary,"validate",str(p)]))
        assert valid["valid"] and valid["routes"] == 1
        next_path = p.with_name("next.json")
        next_path.write_text(json.dumps({**config,"routes":[]}))
        plan = json.loads(subprocess.check_output([binary,"plan",str(p),str(next_path)]))
        assert plan["changes"] == [{"id":"demo","kind":"remove"}]
        proc = subprocess.Popen([binary,"serve",str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(proc.stderr.read().decode())
                try:
                    with socket.create_connection(("127.0.0.1",port),timeout=.1):
                        break
                except OSError:
                    time.sleep(.03)
            else:
                raise RuntimeError("listener not ready")
            for method,host,body,expected,response in [
                ("GET","demo.test",None,200,b"gateway synthetic origin"),
                ("POST","demo.test",b"payload",200,b"payload"),
                ("GET","unknown.test",None,404,b"404"),
            ]:
                c=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
                try:
                    c.request(method,"/",body=body,headers={"Host":host})
                    r=c.getresponse()
                    assert r.status==expected and response in r.read()
                finally:
                    c.close()
        finally:
            proc.terminate()
            try: proc.wait(timeout=7)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            proc.stderr.close()
        assert proc.returncode == 0
        bad = p.with_name("bad.json")
        bad.write_text(json.dumps({**config,"listen":"0.0.0.0:19080"}))
        assert subprocess.run([binary,"validate",str(bad)],capture_output=True).returncode != 0
    origin.shutdown()
    thread.join(timeout=2)
print("CLI smoke: validate, plan, GET, POST, unmatched host, graceful shutdown, invalid listener passed")
