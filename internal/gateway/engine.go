// SPDX-License-Identifier: AGPL-3.0-only
package gateway

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type compiledRoute struct {
	route   Route
	handler http.Handler
}
type snapshot struct {
	config     Config
	revision   string
	generation uint64
	routes     []compiledRoute
}
type Engine struct {
	mu        sync.Mutex
	current   atomic.Pointer[snapshot]
	transport *http.Transport
	slots     chan struct{}
}
type Change struct {
	ID   string `json:"id"`
	Kind string `json:"kind"`
}
type Plan struct {
	From    string   `json:"from"`
	To      string   `json:"to"`
	Changes []Change `json:"changes"`
}

var ErrConflict = errors.New("revision conflict")

func New(c Config) (*Engine, error) {
	e := &Engine{slots: make(chan struct{}, 16), transport: &http.Transport{Proxy: nil, DialContext: (&net.Dialer{Timeout: 3 * time.Second, KeepAlive: 30 * time.Second}).DialContext, MaxIdleConns: 32, MaxIdleConnsPerHost: 4, MaxConnsPerHost: 16, IdleConnTimeout: 30 * time.Second, ResponseHeaderTimeout: 10 * time.Second, MaxResponseHeaderBytes: 64 << 10}}
	s, err := e.compile(c)
	if err != nil {
		return nil, err
	}
	s.generation = 1
	e.current.Store(s)
	return e, nil
}
func (e *Engine) Close() { e.transport.CloseIdleConnections() }
func (e *Engine) compile(c Config) (*snapshot, error) {
	if err := c.Validate(); err != nil {
		return nil, err
	}
	c = canonical(c)
	s := &snapshot{config: c, revision: Revision(c)}
	for _, r := range c.Routes {
		u, _, _ := validUpstream(r.Upstream)
		p := &httputil.ReverseProxy{Transport: e.transport, Rewrite: func(pr *httputil.ProxyRequest) {
			pr.SetURL(u)
			for key := range pr.Out.Header {
				l := strings.ToLower(key)
				if strings.HasPrefix(l, "x-forwarded-") || strings.HasPrefix(l, "x-auth-") || strings.HasPrefix(l, "x-gateway-") || l == "forwarded" || l == "x-real-ip" || l == "remote-user" {
					pr.Out.Header.Del(key)
				}
			}
			pr.SetXForwarded()
			pr.Out.Header.Set("X-Forwarded-Host", requestHost(pr.In.Host))
		}, ErrorHandler: func(w http.ResponseWriter, _ *http.Request, _ error) {
			http.Error(w, "upstream unavailable", http.StatusBadGateway)
		}}
		s.routes = append(s.routes, compiledRoute{r, p})
	}
	sort.Slice(s.routes, func(i, j int) bool { return len(s.routes[i].route.Path) > len(s.routes[j].route.Path) })
	return s, nil
}
func Diff(old, next Config) (Plan, error) {
	if err := old.Validate(); err != nil {
		return Plan{}, err
	}
	if err := next.Validate(); err != nil {
		return Plan{}, err
	}
	if old.Listen != next.Listen {
		return Plan{}, errors.New("listener change requires restart")
	}
	a, b := map[string]Route{}, map[string]Route{}
	for _, r := range old.Routes {
		a[r.ID] = r
	}
	for _, r := range next.Routes {
		b[r.ID] = r
	}
	p := Plan{From: Revision(old), To: Revision(next), Changes: []Change{}}
	for id, r := range a {
		n, ok := b[id]
		if !ok {
			p.Changes = append(p.Changes, Change{id, "remove"})
		} else if n != r {
			p.Changes = append(p.Changes, Change{id, "modify"})
		}
	}
	for id := range b {
		if _, ok := a[id]; !ok {
			p.Changes = append(p.Changes, Change{id, "add"})
		}
	}
	sort.Slice(p.Changes, func(i, j int) bool { return p.Changes[i].ID < p.Changes[j].ID })
	return p, nil
}
func (s *snapshot) token() string  { return fmt.Sprintf("%d:%s", s.generation, s.revision) }
func (e *Engine) Revision() string { return e.current.Load().token() }

// Apply is an in-memory compare-and-swap. No network probing, persistence or remote admin.
func (e *Engine) Apply(expected string, c Config) (string, error) {
	s, err := e.compile(c)
	if err != nil {
		return "", err
	}
	e.mu.Lock()
	defer e.mu.Unlock()
	cur := e.current.Load()
	if cur.token() != expected {
		return "", ErrConflict
	}
	if cur.config.Listen != s.config.Listen {
		return "", errors.New("listener change requires restart")
	}
	if cur.generation == ^uint64(0) {
		return "", errors.New("generation exhausted")
	}
	s.generation = cur.generation + 1
	e.current.Store(s)
	return s.token(), nil
}
func (e *Engine) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if !allowedMethod(r.Method) || r.URL.IsAbs() || r.Header.Get("Upgrade") != "" || strings.Contains(strings.ToLower(r.Header.Get("Connection")), "upgrade") {
		http.Error(w, "unsupported request", 400)
		return
	}
	if _, err := url.ParseQuery(r.URL.RawQuery); err != nil || len(r.Trailer) > 0 {
		http.Error(w, "invalid query or unsupported trailer", 400)
		return
	}
	host := requestHost(r.Host)
	if host == "" || !validPath(r.URL.Path) || r.URL.EscapedPath() != r.URL.Path {
		http.Error(w, "invalid route request", 400)
		return
	}
	s := e.current.Load()
	for _, c := range s.routes {
		if c.route.Host == host && matches(c.route.Path, r.URL.Path) {
			select {
			case e.slots <- struct{}{}:
				defer func() { <-e.slots }()
			default:
				http.Error(w, "gateway busy", 503)
				return
			}
			const maxBody = 1 << 20
			if r.ContentLength > maxBody {
				http.Error(w, "request too large", 413)
				return
			}
			if r.Body != nil && r.Body != http.NoBody {
				limited := http.MaxBytesReader(w, r.Body, maxBody)
				data, err := io.ReadAll(limited)
				_ = limited.Close()
				if err != nil {
					var tooLarge *http.MaxBytesError
					if errors.As(err, &tooLarge) {
						http.Error(w, "request too large", 413)
					} else {
						http.Error(w, "invalid request body", 400)
					}
					return
				}
				if (r.ContentLength >= 0 && int64(len(data)) != r.ContentLength) || len(r.Trailer) > 0 {
					http.Error(w, "invalid request body", 400)
					return
				}
				r.Body = io.NopCloser(bytes.NewReader(data))
				r.ContentLength = int64(len(data))
				r.TransferEncoding = nil
			}
			ctx, cancel := context.WithTimeout(r.Context(), 30*time.Second)
			defer cancel()
			c.handler.ServeHTTP(w, r.WithContext(ctx))
			return
		}
	}
	http.NotFound(w, r)
}

func allowedMethod(m string) bool {
	switch m {
	case "GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS":
		return true
	}
	return false
}
