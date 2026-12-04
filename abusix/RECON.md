# Abusix — Unauthenticated Recon Report

Date: 2026-11-25
Scope: `*.abusix.com`, in-scope per https://abusix.com/security/disclosure/

## Subdomain inventory (35 from crt.sh)

Live hosts (HTTP code on `/`):

| Status | Host | Notes |
|---|---|---|
| 200 | `abusix.com`, `www.abusix.com` | Marketing (OOS for plugin bugs) |
| 307→WorkOS | `app.abusix.com`, `login.abusix.com` | React customer portal, auth via WorkOS |
| 403 | `api.abusix.com` | AWS API Gateway behind CF, mostly auth-gated |
| 200 | `auth.abusix.com` | WorkOS authkit (OOS third-party) |
| 404 | `auth-setup.abusix.com` | Cloudflare-fronted, exists but `/` blank |
| 404 | `dev-datachannels.abusix.com` | **Bento v1.22.0 DEV env** (see below) |
| 200 | `docs.abusix.com` | Mintlify docs |
| 200 | `hailstorm.abusix.com` | **Storybook on GitHub Pages — internal UI component library exposed** |
| 301 | `go.abusix.com` | HubSpot (OOS third-party) |
| 301 | `lookup.abusix.com` | redirects to `app.abusix.com/lookup` |
| 200 | `metrics.abusix.com` | CF-worker, empty body |
| 200 | `partners.abusix.com` | "Abusix Frontline" partner portal (SPA, auth required) |
| 200 | `sales-reports.abusix.com` | **oauth2-proxy sign-in page exposed publicly** |
| 200 | `status.abusix.com` | Statuspage (OOS third-party) |
| 200 | `trust.abusix.com` | Vanta (OOS third-party) |
| 200 | `updates.abusix.com` | CF redirect to marketing |

**NEW undocumented discovery:** `datachannels.abusix.com` (prod, not in crt.sh! Found via DNS guess from dev-* pattern) —
resolves to `bento-xarf-ingestion-lb-prod-1149825754.eu-central-1.elb.amazonaws.com` (eu-central-1 AWS ELB).

---

## Finding surface

### S-1. `datachannels.abusix.com` (PROD) — Bento admin endpoints publicly exposed

**Host**: `https://datachannels.abusix.com/` (production XARF ingestion ELB).

**Exposed without authentication**:
```
GET /endpoints  → 200, full admin endpoint list
GET /version    → 200, {"version":"v1.22.0"}
GET /metrics    → 200, full Prometheus metrics (38342 messages processed, pipeline topology)
GET /stats      → 200, duplicate of /metrics
GET /ready      → 200, OK
GET /ping       → 200, pong
GET /post/ws    → 400 (websocket exists, returns handshake rejection)
```

**Leaked internal architecture** (from `/metrics`):
- Bento v1.22.0 (old; current ~v1.9+)
- Pipeline: `root.input.broker.inputs.{0,1}` → `root.pipeline.processors.0.switch.processors.{0..4}` → `root.output`
- Live throughput: input 0 processed 38,342 messages; output sent 38,361
- Infrastructure: `bento-xarf-ingestion-lb-prod` on AWS eu-central-1

**Data endpoints auth-gated**:
```
POST /data/xarf  → 403 "permission denied" (good)
POST /health     → 405 (good in prod; /health is GET-only here)
```

**Severity assessment per Abusix OOS rules**:
> "Software version or banner disclosure" — **explicitly OOS**.

So `/version` alone: OOS. But:
- `/metrics` + `/stats` + `/endpoints` + `/post/ws` **together** paint a complete internal-architecture picture of a production abuse-report ingestion pipeline. This is not "scanner output" — it's live operational data of the production XARF inference engine.
- A sophisticated attacker gains: pipeline topology, real-time message volumes (traffic analysis), aged Bento version (targeted exploit timing).
- **Demonstrated impact**: pipeline reconnaissance for targeted DoS/pipeline-poisoning follow-up. Not a direct compromise.

**Honest verdict**: Program-rule-friendly reading says this is Informational / Low, likely paid $0–$50 or triaged as "working as intended" due to version-disclosure exclusion. The strongest hook is "live-operational-data exposure" rather than "version disclosure".

### S-2. `dev-datachannels.abusix.com` — same Bento v1.22.0, DEV env publicly exposed

Mirror of S-1. Same `/endpoints`, `/metrics`, `/version`, `/stats`, `/ping`, `/ready`, `/post/ws` exposed.
`/data/xarf` POST also returns 403 "permission denied" (auth-gated). DEV presence itself may be undesirable
(leaks `dev-` naming pattern, enabling prod hostname guessing — which I did: `datachannels.abusix.com`).

**Severity**: Same as S-1 but weaker (dev env; lower stakes).

### S-3. `hailstorm.abusix.com` — Storybook with full component index on GitHub Pages

```
GET https://hailstorm.abusix.com/index.json → 200
```
Returns full Storybook component index including importPaths like
`./src/components/alert/alert.tsx`. Confirms internal UI library name ("hailstorm"), component
inventory, and that the team ships internal Storybook builds to GitHub Pages.

**Impact**: Information disclosure only. Component names don't leak secrets; test stories could
in principle contain mocked tokens/urls but none observed in the index itself. Would need to
pull each `./src/.../*.stories.tsx` to confirm.

**Severity**: Informational. Program OOS excludes "automated scanner output without impact"
— this is closer to "code recon" but no direct exploit demonstrated.

### S-4. `api.abusix.com` — AWS API Gateway error signature + `/ping` unauth

```
GET /openapi.json → 403, body reveals x-amzn-errortype: MissingAuthenticationTokenException
GET /ping         → 200, body "healthy" (unauth)
```

Confirms Cloudflare fronts an AWS API Gateway (region per `x-amzn-requestid`). OOS: "Software
version or banner disclosure" / "automated scanner output". Not reportable.

### S-5. `sales-reports.abusix.com` — publicly exposed oauth2-proxy portal

```
GET / → 200 oauth2-proxy sign-in page (Bulma CSS)
GET /oauth2/sign_in → 200
GET /oauth2/start → 302 (initiates SSO)
GET /ping → 200
```

Exposes an internal analytics/reporting portal protected by oauth2-proxy. The portal presence itself
is semi-public (title "Sign In"). oauth2-proxy versions vary; no version header visible. If an upstream
oauth2-proxy CVE is applicable, could be a bypass route — but without a demonstrated bypass PoC, this
is just "an internal portal has a public sign-in". Not reportable.

---

## Attack paths tried and ruled out

- `app.abusix.com/next-api/*` → requires authenticated session
- `api.abusix.com` → all paths except `/ping` return 403 (API Gateway authorizer)
- No SSRF/XSS reachable without a user session
- Subdomain takeover candidates: none observed (`status`, `trust`, `auth`, `go` all point to
  live third-party resources, no dangling CNAMEs)
- Bento config endpoints (`/config`, `/streams/*`, `/api/v1/*`) all return 404 — streams-mode
  admin endpoints are disabled
- No `.env`, `.git/config`, or `debug/pprof` on either datachannels host
- `partners.abusix.com` SPA with SSO; no unauth entry point
- `WorkOS` auth flow: third-party, OOS per program rules

---

## Honest verdict

**No reportable finding emerged from the external unauthenticated surface.**

The strongest candidate (S-1: Bento prod admin endpoints exposed) is likely ruled out by the
program's explicit OOS clauses for "software version disclosure" and "scanner output without
impact". Submitting it would risk a "working as intended / OOS" triage.

The real attack surface sits behind WorkOS SSO on:
- `app.abusix.com` customer portal + `next-api` routes
- `api.abusix.com` authenticated API
- Mail / Intel / Ops product APIs (customer-facing)

These require an Abusix account. Per our workspace rules, I cannot create accounts on
third-party production services. **Any deeper audit requires you to create a test account
and share credentials, or run authenticated PoCs locally.**

## ROI call

- Max bounty: $1,000 Critical.
- Unauth ceiling: $0 with current findings.
- Auth ceiling (if you create an account): realistic Medium/High bugs in portal flows would
  pay $100–$500 given customer-SaaS maturity + WorkOS SSO + Cloudflare.
- Opportunity cost: a 2–3 day deep audit of the authenticated portal against $100–$500 expected
  value is marginal unless you've already got a Mail/Intel/Ops account.

**Recommendation**: hold off unless you already have an Abusix account or the user's willing
to create one. The unauth attack surface is well-hardened.
