// SPDX-License-Identifier: AGPL-3.0-only
package gateway

import (
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
)

func config(up string) Config {
	return Config{"127.0.0.1:19080", []Route{{"root", "demo.test", "/", up}, {"api", "demo.test", "/api", up}}}
}
func TestParseRejection(t *testing.T) {
	for _, raw := range []string{
		`{"listen":"0.0.0.0:19080","routes":[]}`,
		`{"listen":"127.0.0.1:19080","Listen":"127.0.0.1:19081","routes":[]}`,
		`{"listen":"127.0.0.1:19080","routes":[],"unknown":true}`,
		`{"listen":"127.0.0.1:19080","routes":[]}{}`,
		strings.Repeat(" ", MaxConfig+1),
	} {
		if _, e := Parse(strings.NewReader(raw)); e == nil {
			t.Fatalf("accepted invalid config: %.80s", raw)
		}
	}
}
func TestTargetRejection(t *testing.T) {
	for _, u := range []string{"http://169.254.169.254:8080", "http://localhost:8080", "http://127.0.0.1:19080", "http://127.0.0.1:8080/path", "http://user@127.0.0.1:8080", "http://127.0.0.1:8080?", "https://127.0.0.1:8080", "http://[::ffff:127.0.0.1]:8080"} {
		if config(u).Validate() == nil {
			t.Fatal("accepted", u)
		}
	}
	c := config("http://127.0.0.1:19081")
	c.Routes[1].Path = "/"
	if c.Validate() == nil {
		t.Fatal("duplicate accepted")
	}
}
func TestProxyAndAdmission(t *testing.T) {
	upstream := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprintf(w, "%s|%s|%s|%s|%s", r.URL.Path, r.URL.RawQuery, r.Header.Get("X-Forwarded-For"), r.Header.Get("X-Auth-User"), r.Header.Get("Forwarded"))
	}))
	defer upstream.Close()
	alt := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "alternate") }))
	defer alt.Close()
	c := config(upstream.URL)
	c.Routes[1].Upstream = alt.URL
	e, err := New(c)
	if err != nil {
		t.Fatal(err)
	}
	defer e.Close()
	for _, tc := range []struct {
		path, host, method string
		code               int
		body               string
	}{
		{"/api", "demo.test", "GET", 200, "alternate"},
		{"/api/child", "DEMO.TEST:19080", "GET", 200, "alternate"},
		{"/apix?q=1", "demo.test", "GET", 200, "/apix|q=1|192.0.2.1||"},
		{"/", "unknown.test", "GET", 404, "404"},
		{"/api%2fchild", "demo.test", "GET", 400, "invalid"},
		{"/api/../child", "demo.test", "GET", 400, "invalid"},
		{"/", "demo.test", "CONNECT", 400, "unsupported"},
	} {
		r := httptest.NewRequest(tc.method, tc.path, nil)
		r.Host = tc.host
		r.Header.Set("X-Forwarded-For", "evil")
		r.Header.Set("X-Auth-User", "admin")
		r.Header.Set("Forwarded", "for=evil")
		w := httptest.NewRecorder()
		e.ServeHTTP(w, r)
		if w.Code != tc.code || !strings.Contains(w.Body.String(), tc.body) {
			t.Fatalf("%+v got %d %s", tc, w.Code, w.Body.String())
		}
	}
	initial := e.Revision()
	next := config(alt.URL)
	bad := config("http://example.com:8080")
	if _, err = e.Apply(initial, bad); err == nil || e.Revision() != initial {
		t.Fatal("invalid apply changed revision")
	}
	p, err := Diff(c, next)
	if err != nil || len(p.Changes) != 1 || p.Changes[0].ID != "root" {
		t.Fatalf("bad plan %+v %v", p, err)
	}
	rev, err := e.Apply(initial, next)
	if err != nil || rev == initial {
		t.Fatal("apply", err)
	}
	if _, err = e.Apply(initial, c); !errors.Is(err, ErrConflict) {
		t.Fatal("stale revision accepted")
	}
	if _, err = e.Apply(rev, c); err != nil || e.Revision() == initial || e.current.Load().revision != Revision(c) {
		t.Fatal("rollback", err)
	}
	if _, err = e.Apply(initial, next); !errors.Is(err, ErrConflict) {
		t.Fatal("ABA stale token accepted")
	}
}
func TestConcurrentApply(t *testing.T) {
	c := config("http://127.0.0.1:19081")
	e, err := New(c)
	if err != nil {
		t.Fatal(err)
	}
	defer e.Close()
	rev := e.Revision()
	var wg sync.WaitGroup
	results := make(chan error, 20)
	for i := 0; i < 20; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			n := config(fmt.Sprintf("http://127.0.0.1:%d", 19100+i))
			_, err := e.Apply(rev, n)
			results <- err
		}(i)
	}
	wg.Wait()
	close(results)
	n := 0
	for err := range results {
		if err == nil {
			n++
		} else if !errors.Is(err, ErrConflict) {
			t.Fatal(err)
		}
	}
	if n != 1 {
		t.Fatal(n)
	}
}
func TestFailureAndLimit(t *testing.T) {
	u := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { io.Copy(io.Discard, r.Body) }))
	addr := u.URL
	u.Close()
	e, err := New(config(addr))
	if err != nil {
		t.Fatal(err)
	}
	defer e.Close()
	r := httptest.NewRequest("GET", "/", nil)
	r.Host = "demo.test"
	w := httptest.NewRecorder()
	e.ServeHTTP(w, r)
	if w.Code != 502 || strings.Contains(w.Body.String(), addr) {
		t.Fatal(w.Code, w.Body.String())
	}
	r = httptest.NewRequest("POST", "/", nil)
	r.Host = "demo.test"
	r.ContentLength = 9 << 20
	w = httptest.NewRecorder()
	e.ServeHTTP(w, r)
	if w.Code != 413 {
		t.Fatal(w.Code)
	}
}
func TestRevisionOrder(t *testing.T) {
	a := config("http://127.0.0.1:19081")
	b := canonical(a)
	if Revision(a) != Revision(b) {
		t.Fatal("order-dependent revision")
	}
}

func TestOversizedChunkedBodyNeverForwarded(t *testing.T) {
	calls := 0
	upstream := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { calls++; w.WriteHeader(200) }))
	defer upstream.Close()
	e, err := New(config(upstream.URL))
	if err != nil {
		t.Fatal(err)
	}
	defer e.Close()
	r := httptest.NewRequest("POST", "/", strings.NewReader(strings.Repeat("x", (1<<20)+1)))
	r.Host = "demo.test"
	r.ContentLength = -1
	r.TransferEncoding = []string{"chunked"}
	w := httptest.NewRecorder()
	e.ServeHTTP(w, r)
	if w.Code != 413 || calls != 0 {
		t.Fatal(w.Code, calls)
	}
}
func TestConfigSnapshotIsolation(t *testing.T) {
	c := config("http://127.0.0.1:19081")
	e, err := New(c)
	if err != nil {
		t.Fatal(err)
	}
	defer e.Close()
	c.Routes[0].Upstream = "http://example.com:8080"
	if e.current.Load().config.Routes[1].Upstream != "http://127.0.0.1:19081" {
		t.Fatal("snapshot mutation")
	}
}
func FuzzParse(f *testing.F) {
	f.Add([]byte(`{"listen":"127.0.0.1:19080","routes":[]}`))
	f.Add([]byte(`{"listen":null,"routes":[{}]}`))
	f.Fuzz(func(t *testing.T, b []byte) {
		c, e := Parse(strings.NewReader(string(b)))
		if e == nil && c.Validate() != nil {
			t.Fatal("invalid admitted config")
		}
	})
}
