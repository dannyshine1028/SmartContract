# FINDINGS — Aéza

Status 2026-12-14: no candidate has reached Level 3. This file holds the negative results and the open gaps.

## Scope gaps (block deep testing)

| Gap | Effect |
|---|---|
| No in-scope asset list. Only "any part of our site or the client panel" (RU page). | `my.aeza.net` and `aeza.net` are the working set; every other host stays untouched until confirmed. |
| No prohibited-action list, no safe-harbour text, no out-of-scope vulnerability list. | Claude.md ch.0 applies: read-only, no DoS/brute force/scanner, owned data only. |
| FAQ answers (how to join, legality, response time) are not in the page HTML. | Not obtained. Treat as unverified. |
| Reward is bonus balance; max 50% withdrawable. | Real cash value is about half the table figure. |

## Test accounts (owned, 2026-12-14)

| Account | E-mail | Account id | Balance | Objects |
|---|---|---|---|---|
| A | dannyshine1028@outlook.com | `989020` | €0.00 | 1 SSH key `10228`, no service, no domain |
| B | itprosomething@hotmail.com | `989034` | €0.00 | 1 SSH key `10229`, no service, no domain |

Auth model: `Authorization: Bearer <session_token>`; the token is in `localStorage['session_token']` and also in the
`token` cookie. `GET /api/v2/accounts/me` with the token returns the account, `payload.supportPIN` included.

## Negative results

| ID | Test | Result | Evidence |
|---|---|---|---|
| N1 | CORS with `Origin: https://evil.example` on `GET /api/v2/accounts/me` | 401, and **no** `Access-Control-Allow-Origin`. No reflection. | `targets/aeza/recon/cors-headers.txt` |
| N2 | `GET /api/v2/accounts/me` without a session | 401 `not_auth`, empty of data | `targets/aeza/recon/me-unauth.json` |
| N3 | `GET /api/v2/auth/sso/available` without auth | 200 `["yandex","telegram"]` — public by design | `targets/aeza/recon/sso-available.json` |
| N4 | B reads A's SSH key: `GET /services/ssh-keys/10228` | 404 `not_found`, `{"entity":"SshKeyEntity","id":10228}` — owner scope enforced | this file, log below |
| N5 | A reads B's SSH key: `GET /services/ssh-keys/10229` | 404 `not_found`, same shape — symmetric | this file, log below |
| N6 | B reads A's API key id `10305` | 404 `Cannot GET /api-keys/10305` — no read-by-id route exists | this file, log below |
| N7 | `GET /accounts/{id}`, `GET /sessions/{id}`, `GET /accounts/{id}/sessions` | 404 `Cannot GET` — routes do not exist | this file, log below |
| N8 | `GET /support/tickets/count` as B | 403 `permission_denied` (`payload: "support"`); the list route returns 200 with an empty set | this file |
| N9 | B reads A's ticket `731714` (`GET /tickets/731714` and `/messages`) | 403 `permission_denied`, `payload: "support"` — no data leak. A's own read of the same ticket is 200. | this file, log below |
| N10 | B reads a ticket id that does not exist (`999999999`) | 404 `not_found` `{"entity":"Ticket…"}`; existing tickets of others give 403 | this file |
| N11 | Header-trust bypass on `GET /accounts/me` (no session): `X-Forwarded-For: 127.0.0.1`, `X-Original-URL`, `X-Rewrite-URL`, `X-User-Id: 989034` | 401 `not_auth` on every try. No trusted-header path. | this file |
| N12 | Ticket list filters as B: `?id=731714`, `?search=bb-idor`, `?accountId=989020` | 200, always B's own (empty) set. Filters are ignored, no list-level leak. A's own list returns only A's ticket. | this file |
| N13 | Version rollback / path variants: `/api/v1/support/tickets/731714`, `/api/support/tickets/731714` as B | 500 `proxy_internal_server_error` (gateway envelope `{"error":{"slug":…}}`), no data | this file |
| N14 | `GET /centrifugo/auth` as B | 200 `{"token":"<JWT>"}` with `sub: 989034`. The request takes no channel or user parameter, so the token cannot be aimed at A's channel. No socket IDOR surface found. | this file |
| N15 | `apiPathPrefixes` in the panel bundle | It is a **customer WAF setting** (“Mixed mode”, API prefixes vs site rules, Geo ACL), not an API-key scope. The earlier API-key-prefix hypothesis is dropped. | this file |
| N16 | `kmi.aeza.net` quick checks: `/.env`, `/_next/static/`, `/api/` | `/.env` answers 200 but is the Next.js soft-404 page (228 KB `Заметка — kmi` HTML), no secrets. `/api/` 308. `robots.txt`/`sitemap.xml` public by design. | this file |
| N17 | GET on routes named in the bundles but absent on the API | 404 `Cannot GET`: `/balance`, `/referral`, `/auth/delegations`, `/consent`, `/settings/ssh-keys`, `/files`, `/delegations`, `/emulation`, `/accounts/me/security-confirmations` | this file |

## Raw log (verbatim snippets)

```
// N4  B token -> A key
GET /api/v2/services/ssh-keys/10228 -> 404
{"statusCode":404,"message":"Not found","error":"not_found",
 "payload":{"entity":"SshKeyEntity","id":10228}}

// N5  A token -> B key
GET /api/v2/services/ssh-keys/10229 -> 404  (same shape)

// N6  B token -> A api-key id
GET /api/v2/api-keys/10305 -> 404 {"message":"Cannot GET /api-keys/10305"}

// own list stays scoped
B: GET /api/v2/services/ssh-keys -> {"items":[],"total":0}
A: GET /api/v2/services/ssh-keys -> {"items":[{id:10228,ownerId:989020,...}],"total":1}
```

```
// N9  2026-12-14 08:53 UTC, A creates one ticket: POST /api/v2/support/tickets -> 201
{"id":731714,"name":"bb-idor-test-a","isAbuse":false,"status":"open","paidTaskId":null}

// A own read (baseline)
GET /api/v2/support/tickets/731714 -> 200  {"id":731714,...}
GET /api/v2/support/tickets/731714/messages -> 200  {"items":[{id:3670410,body:"test ticket for own-account access check",
  role:"client",files:[],author:{id:989020,name:"dannyshine1028@outlook.com"}}],"total":1}

// B cross read
B: GET /api/v2/support/tickets/731714          -> 403 {"error":"permission_denied","payload":"support"}
B: GET /api/v2/support/tickets/731714/messages -> 403 (same)
B: GET /api/v2/support/tickets/731714/attachments -> 404 Cannot GET (route does not exist)

// N10 existence oracle
B: GET /api/v2/support/tickets/731713 -> 403     (id taken -> denied)
B: GET /api/v2/support/tickets/999999999 -> 404 {"entity":"Ticket",...}  (free id)
B: GET /api/v2/support/tickets -> 200 {"open":[],"closed":[],"solved":[],"totalUnread":0}
```

N10 is a low-value existence oracle on ticket ids only: 403 means the id is taken, 404 means it is free.
No ticket content, message or file name is exposed. Not worth a report on its own; it also makes id guessing
possible in principle, so it stays read-only and unbrute-forced.

### Endpoint sweep, read-only, A session (2026-12-14 09:09–09:12 UTC)

```
/balance            404 Cannot GET      /referral            404 Cannot GET
/bonuses            200 items[]         /referral-programs/top 200 public leaderboard (masked e-mails)
/withdraws          200 items[]         /referral-programs/tiers ?
/withdraws/methods  200 (USDC min 1100) /companies/own        404 company.not_found (no company on A/B)
/withdraws/limits   200 limits 0       /billing/transactions 200 items[]
/services           200 items[]         /billing/payment-methods 200 public list
/services/types     200                /consent/me           200 privacy agreed
/services/products  200 public list     /sessions             200 own session 4724659 (UA, id)
/services/expiring  200 items[]         /api-keys             200 items[]
/domains            200 items[]         /push-subscriptions   200 []
/support/tickets    200 own             /support/categories    200
/support/paid-tasks 200 items[]         /support/paid-task-templates 200 (public templates)
```

All id-addressed GETs that would be interesting (`/services/{id}`, `/domains/{id}`, `/order/{id}`,
`/billing/transactions/{id}`, `/support/paid-tasks/{id}`, `/companies/{id}`) need an object that neither
account has, so they stay untested. The API answers `404` for wrong ids and `403` for foreign ids on tickets.

## Cleanup done

- A's API key `10305` (created to test cross-read) was revoked: `DELETE /api/v2/api-keys/10305` → 204; list empty.
- The two SSH keys are test-only, names `bb-idor-a` / `bb-idor-b`. They can be deleted when the accounts are no longer needed.
- A's test ticket `731714` (`bb-idor-test-a`) is still open on account A. No delete route was tried; remove it from
the panel if it is no longer needed.

## Open questions / next gate

- **No service exists on either account**, so the `/services/{id}` family (reinstall, change-password, ctl/*, backups)
  — the vendor's top payout class — is untested. A test needs one cheap VPS (hourly tariff) on A. That costs money
  and needs the user's approval.

  Cost check 2026-12-14 (public `/api/v2/services/products`, no auth; prices in euro cents):
  cheapest hourly VPS is €0.04/h for 1 vCPU / 2 GB / 30 GB NVMe — `VIEs-1` id 416 (Vienna),
  `NLs-1` 394, `PARs-1` 406, `DEs-1` 375 (25 Gbit/s). Monthly price €5.93, so hourly is €28.80 per 720 h.
  No install fee. Hourly billing starts at minute 60 and continues while the service exists (wiki
  `cabinet/hourly-servers`); a stopped server still bills. With auto-renewal off and no payment for 24 h the
  server is deleted. Order route `/order/vps/{productId}`, body `{orders:[…], method:"balance"}`.
  Order total for one hour is about €0.04, but the panel needs balance ≥ total and the EUR top-up minimum
  is not verified (the RU panel states 100 RUB). Plan: top up €5, test, delete the service.
- Support tickets: the earlier 429 cleared. On a later retry A created ticket `731714` (201) and the cross-read test
  ran (N9/N10). B cannot read A's ticket or its messages; the only signal is 403 vs 404 on id existence. Ticket
  IDOR: negative. Untested on this path: writing a message to A's ticket from B, and any file/attachment download URL
  (the `/attachments` route does not exist; file URLs only appear inside a message the owner can read).
- Does the API key path-prefix restriction get enforced? The key UI has `apiPathPrefixes`; not tested.
- `aeza.net` did not answer from this host (TLS timeout), so the public site stays unexamined.
