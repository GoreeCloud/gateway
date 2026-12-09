// SPDX-License-Identifier: AGPL-3.0-only
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/GoreeCloud/gateway/internal/gateway"
	"net"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func read(path string) (gateway.Config, error) {
	f, e := os.Open(path)
	if e != nil {
		return gateway.Config{}, e
	}
	defer f.Close()
	return gateway.Parse(f)
}
func run(args []string) error {
	if len(args) < 1 {
		return errors.New("usage: gateway version | validate CONFIG | plan OLD NEW | serve CONFIG")
	}
	switch args[0] {
	case "version":
		if len(args) != 1 {
			return errors.New("unexpected arguments")
		}
		fmt.Println("0.1.0-alpha.1")
		return nil
	case "validate":
		if len(args) != 2 {
			return errors.New("usage: gateway validate CONFIG")
		}
		c, e := read(args[1])
		if e != nil {
			return e
		}
		return json.NewEncoder(os.Stdout).Encode(map[string]any{"valid": true, "revision": gateway.Revision(c), "routes": len(c.Routes)})
	case "plan":
		if len(args) != 3 {
			return errors.New("usage: gateway plan OLD NEW")
		}
		a, e := read(args[1])
		if e != nil {
			return e
		}
		b, e := read(args[2])
		if e != nil {
			return e
		}
		p, e := gateway.Diff(a, b)
		if e != nil {
			return e
		}
		return json.NewEncoder(os.Stdout).Encode(p)
	case "serve":
		if len(args) != 2 {
			return errors.New("usage: gateway serve CONFIG")
		}
		c, e := read(args[1])
		if e != nil {
			return e
		}
		engine, e := gateway.New(c)
		if e != nil {
			return e
		}
		defer engine.Close()
		ln, e := net.Listen("tcp", c.Listen)
		if e != nil {
			return e
		}
		defer ln.Close()
		srv := &http.Server{Handler: engine, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 30 * time.Second, WriteTimeout: 35 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 32 << 10}
		ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
		defer stop()
		done := make(chan error, 1)
		go func() { done <- srv.Serve(ln) }()
		fmt.Fprintln(os.Stderr, "Gateway development listener ready; loopback only")
		select {
		case err := <-done:
			if errors.Is(err, http.ErrServerClosed) {
				return nil
			}
			return err
		case <-ctx.Done():
			deadline, cancel := context.WithTimeout(context.Background(), 5*time.Second)
			defer cancel()
			if err := srv.Shutdown(deadline); err != nil {
				_ = srv.Close()
				return err
			}
			return nil
		}
	default:
		return errors.New("unknown command")
	}
}
func main() {
	if e := run(os.Args[1:]); e != nil {
		fmt.Fprintln(os.Stderr, "gateway:", e)
		os.Exit(1)
	}
}
