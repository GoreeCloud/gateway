// SPDX-License-Identifier: AGPL-3.0-only
package gateway

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/netip"
	"net/url"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

const MaxConfig = 256 << 10

type Config struct {
	Listen string  `json:"listen"`
	Routes []Route `json:"routes"`
}
type Route struct {
	ID       string `json:"id"`
	Host     string `json:"host"`
	Path     string `json:"path"`
	Upstream string `json:"upstream"`
}

var label = regexp.MustCompile(`^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$`)
var routeID = regexp.MustCompile(`^[a-z][a-z0-9-]{0,62}$`)
var safePath = regexp.MustCompile(`^/[A-Za-z0-9._~/-]*$`)

func loopbackAddress(s string) (netip.AddrPort, error) {
	a, e := netip.ParseAddrPort(s)
	if e != nil || (a.Addr() != netip.MustParseAddr("127.0.0.1") && a.Addr() != netip.IPv6Loopback()) || a.Port() < 1024 {
		return netip.AddrPort{}, errors.New("numeric loopback address and port 1024–65535 required")
	}
	return a, nil
}
func validHost(s string) bool {
	if len(s) == 0 || len(s) > 253 {
		return false
	}
	for _, l := range strings.Split(s, ".") {
		if !label.MatchString(l) {
			return false
		}
	}
	return true
}
func validPath(s string) bool {
	if len(s) > 1024 || !safePath.MatchString(s) || strings.Contains(s, "//") {
		return false
	}
	for _, p := range strings.Split(s, "/") {
		if p == "." || p == ".." {
			return false
		}
	}
	return true
}
func validUpstream(s string) (*url.URL, netip.AddrPort, error) {
	u, e := url.Parse(s)
	if e != nil || u.Scheme != "http" || u.User != nil || u.Path != "" || u.RawPath != "" || u.RawQuery != "" || u.ForceQuery || u.Fragment != "" || u.Opaque != "" {
		return nil, netip.AddrPort{}, errors.New("only plain HTTP numeric loopback origin is supported")
	}
	a, e := loopbackAddress(u.Host)
	if e != nil || s != "http://"+a.String() {
		return nil, netip.AddrPort{}, errors.New("canonical loopback origin required")
	}
	return u, a, nil
}

// tokens rejects duplicate keys, including case-folded aliases; bounds nesting.
func tokens(d *json.Decoder, depth int) error {
	if depth > 16 {
		return errors.New("JSON nesting limit")
	}
	t, e := d.Token()
	if e != nil {
		return e
	}
	switch t {
	case json.Delim('{'):
		seen := map[string]bool{}
		for d.More() {
			k, e := d.Token()
			if e != nil {
				return e
			}
			s, ok := k.(string)
			if !ok {
				return errors.New("invalid key")
			}
			s = strings.ToLower(s)
			if seen[s] {
				return errors.New("duplicate JSON key")
			}
			seen[s] = true
			if e = tokens(d, depth+1); e != nil {
				return e
			}
		}
		_, e = d.Token()
		return e
	case json.Delim('['):
		for d.More() {
			if e = tokens(d, depth+1); e != nil {
				return e
			}
		}
		_, e = d.Token()
		return e
	}
	return nil
}
func Parse(r io.Reader) (Config, error) {
	raw, e := io.ReadAll(io.LimitReader(r, MaxConfig+1))
	if e != nil {
		return Config{}, e
	}
	if len(raw) > MaxConfig {
		return Config{}, errors.New("config exceeds size limit")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	if e = tokens(d, 0); e != nil {
		return Config{}, e
	}
	if _, e = d.Token(); e != io.EOF {
		return Config{}, errors.New("trailing JSON")
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	var c Config
	if e = d.Decode(&c); e != nil {
		return Config{}, e
	}
	if e = c.Validate(); e != nil {
		return Config{}, e
	}
	return c, nil
}
func (c Config) Validate() error {
	listen, e := loopbackAddress(c.Listen)
	if e != nil {
		return fmt.Errorf("listen: %w", e)
	}
	if len(c.Routes) > 128 {
		return errors.New("route limit exceeded")
	}
	ids, keys := map[string]bool{}, map[string]bool{}
	for i, r := range c.Routes {
		if !routeID.MatchString(r.ID) || ids[r.ID] {
			return fmt.Errorf("route %d: invalid or duplicate ID", i)
		}
		ids[r.ID] = true
		if !validHost(r.Host) || !validPath(r.Path) || (r.Path != "/" && strings.HasSuffix(r.Path, "/")) {
			return fmt.Errorf("route %d: invalid host or path", i)
		}
		key := r.Host + " " + r.Path
		if keys[key] {
			return fmt.Errorf("route %d: duplicate match", i)
		}
		keys[key] = true
		_, a, e := validUpstream(r.Upstream)
		if e != nil || a == listen {
			return fmt.Errorf("route %d: invalid or self-referential upstream", i)
		}
	}
	return nil
}
func canonical(c Config) Config {
	c.Routes = append([]Route{}, c.Routes...)
	sort.Slice(c.Routes, func(i, j int) bool { return c.Routes[i].ID < c.Routes[j].ID })
	return c
}
func Revision(c Config) string {
	b, _ := json.Marshal(canonical(c))
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}
func requestHost(s string) string {
	if h, p, e := net.SplitHostPort(s); e == nil {
		n, e := strconv.Atoi(p)
		if e != nil || n < 1 || n > 65535 {
			return ""
		}
		s = h
	}
	s = strings.ToLower(s)
	if !validHost(s) {
		return ""
	}
	return s
}
func matches(prefix, path string) bool {
	return prefix == "/" || path == prefix || strings.HasPrefix(path, prefix+"/")
}
