# Abusix — Vulnerability Disclosure Program (Scope Record)

Source: https://abusix.com/security/disclosure/
Platform: **Direct email** to `security@abusix.com` (NO HackerOne / Bugcrowd / Immunefi)
Recorded: 2026-11-25.
Program last updated: 2026-11-23.

## Program facts

- **Project**: Abusix — B2B anti-abuse / email intelligence company.
  Products: **Mail** (SMTP abuse), **Intel** (threat intel feeds), **Ops** (abuse management).
  Customers: ISPs, email providers, hosting providers.
- **Program type**: Vulnerability Disclosure Program (VDP) with bounty payouts.
- **Max bounty: $1,000 USD** (Critical range).
- **Response SLA**: 5 business days.
- **Disclosure**: coordinated, 90 days or until fix (whichever first).
- **PoC**: **required** with working reproduction.
- **Submission**: `security@abusix.com` with (1) URL/endpoint, (2) repro steps, (3) PoC, (4) real-world impact.

### Reward table (USD)

| Severity | Range |
|---|---|
| **Critical** | **$500 – $1,000** (e.g., RCE, full auth bypass) |
| **High** | **$250 – $500** |
| **Medium** | **$100 – $250** |
| **Low** | **$0 – $50** |

## In Scope (verbatim)

- `app.abusix.com` — "the Abusix customer portal, and its APIs"
- **Abusix Mail, Intel and Ops** (products)
- Abusix public APIs
- Sign-in and account management for Abusix accounts
- "Other services operated by Abusix"

### Observed infrastructure (2026-11-25)

| Host | Status | Notes |
|---|---|---|
| `app.abusix.com` | 307 → WorkOS auth | React/Next app behind CloudFront + Cloudflare; CSP strict; **auth via WorkOS** (project `01ESPAKB0YR8VEE6YW6DN2A8M0`) |
| `api.abusix.com` | 403 | Cloudflare-fronted; auth required |
| `auth.abusix.com` | 200 (CNAME → `cname.workos-dns.com`) | **WorkOS authkit** — third-party IdP |
| `login.abusix.com` | 307 → WorkOS | Same WorkOS gate |
| `abusix.com` | 200 | Marketing site |
| `portal.abusix.com`, `dashboard.abusix.com`, `admin.abusix.com` | NXDOMAIN | — |

## Out of Scope (verbatim)

- **Third-party services used by Abusix** — so WorkOS, Cloudflare, CloudFront bugs are OOS
- Denial of service, load or stress testing
- Social engineering, phishing, physical attacks
- Spam, and SPF, DKIM, DMARC or DNSSEC configuration suggestions
- Missing security headers or cookie flags **without demonstrated attack**
- Clickjacking on pages without sensitive actions
- Software version or banner disclosure
- **Output from automated scanners without demonstrated impact**
- Self-XSS and issues requiring compromised device or outdated browser
- Rate-limiting or brute-force reports **without working attack**
- Vulnerabilities in marketing website plugins/theme without real impact

## Rules of Engagement

- Test only on **accounts/data you own**; create free test accounts
- Cease immediately if accessing others' data; report to Abusix
- No DoS attacks, spam, or social engineering
- Maintain confidentiality until fix or 90 days
- Working PoC required

### Safe Harbor (verbatim)

> "If you act in good faith and follow this policy, we will not take legal action against you for your research."

## Workspace-gate assessment (Claude.md §2-(-1))

Positive signals:
- (+) Clear scope, verbatim OOS list, Safe Harbor.
- (+) Direct email submission → **no submission cost, no KYC gate**.
- (+) 5 business-day response SLA.
- (+) Product last updated 2 days ago → actively maintained program.

Negative signals:
- (-) **Max $1,000** Critical — modest cap.
- (-) **Authentication is WorkOS** (third-party) → auth-flow bugs are OOS.
- (-) **Cloudflare + CloudFront + strict CSP** → WAF/CDN hardening layer.
- (-) Most attack surfaces (customer portal, APIs, products) **require authenticated access** —
  need to create an Abusix account. Our workspace constraints (Claude.md Rule 0.5): I cannot
  create accounts on third-party production services on the user's behalf.
- (-) Products (Mail/Intel/Ops) are **customer-facing B2B services** — testing requires a
  licensed account. Publicly reachable code is likely minimal.

**Verdict**: **Proceed only via a narrow unauthenticated surface recon**.
Realistic ceiling without an account: Low–Medium findings around:
- Subdomain enumeration / orphaned services
- Pre-auth info disclosure / IDOR on public endpoints
- CORS misconfiguration on `api.abusix.com`
- Public API docs / feature discovery
- Legacy/archived endpoints

Any authenticated finding requires the **user to create an account first** and share credentials
or run PoCs themselves.

## Strategy

1. Enumerate all `*.abusix.com` subdomains via crt.sh / common lists
2. For each live host: baseline HTTP response, CORS, security headers, path probing
3. Check `abusix.com` marketing site for leaked keys / exposed admin panels
4. Probe common SaaS paths (`/health`, `/metrics`, `/.well-known/openid-configuration`,
   `/graphql`, `/api/v1/*`, `/api/v2/*`, `/_next/static`)
5. Check for subdomain takeover candidates (NS/CNAME to third-parties with dangling records)
6. If any authenticated finding appears promising, surface to user and ask them to create
   an account for Level-3 PoC

## Status

Scope recorded. Next: subdomain enumeration + unauthenticated endpoint survey.
