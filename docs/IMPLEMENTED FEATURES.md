# GoreeCloud Gateway — Implemented features

**Document control:** Founder-perspective planned baseline | December 8, 2026 (America/Chicago) | Owner: GoreeCloud | Status: planned, evidence-dependent | UTF-8 Markdown.
I record only verified implementation. Current maturity: planning; a fresh public repository has been created and GitHub detects GNU AGPL v3.0. No Gateway runtime, proxy engine, tunnel, web or native client, CLI, API, MCP, integration, performance benchmark, test suite or release is verified in the new baseline. Future entries must include exact commit/version, supported target, test result and limitations. Do not classify UI mockups or project milestones as working capabilities.

## Alpha.1 development candidate
Go CLI version, validate, plan and serve; bounded config admission; exact host and longest segment-prefix routing to explicit loopback HTTP origins; regenerated forwarding headers; bounded request buffering and concurrency; redacted 502; immutable in-memory revision/generation CAS with rollback by reapplying prior content. Eight race-tested groups, fuzz seeds and synthetic executable smoke test. No network apply endpoint, health-gated rollback, production TLS or Identity. See ALPHA1.md.
