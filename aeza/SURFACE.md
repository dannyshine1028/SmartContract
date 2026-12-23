# SURFACE — Aéza (my.aeza.net)

Passive recon only, 2026-12-14. Read-only GETs; no scanner, no account.

## Hosts

| Host | Result (2026-12-14) |
|---|---|
| `aeza.net` | TLS connect timeout from this host (both `/` and `/.well-known/security.txt`). `robots.txt` returned 200 and points to `https://aeza.net/sitemap.xml`. |
| `my.aeza.net` | 200. SPA shell + `/api/v2` (NestJS-style JSON errors, `server: nginx`). |
| `kmi.aeza.net` | 200, Next.js. |
| `wiki.aeza.net`, `aezastatus.com` | timeout from this host. |
| `terminator.aeza.net` | DNS does not resolve. |

## my.aeza.net panel

- Vite/rolldown SPA. 53 JS assets in `targets/aeza/recon/js/` (9 chunks time out on download).
- API base `/api/v2`. Real-time: `wss://my.aeza.net/api/centrifugo/connection/websocket`.
- Session auth is cookie based (the `/accounts/me` 401 body is `{"statusCode":401,"message":"Not authenticated","error":"not_auth",...}`).
- Rate limit header on every API reply: `x-ratelimit-limit: 10`, `x-ratelimit-reset: 1` (≈10 req/s per client). Keep the rate low.
- Response header `gitlab-on-demand-dast: <uuid>` is present on panel responses; it looks like a DAST marker, not a finding.

## Endpoint map from the public bundles (names only, not tested)

Account/auth: `/accounts/me` · `/auth/login` · `/auth/restore-password` · `/auth/sso` · `/auth/sso/available` · `/auth/delegations` · `/sso/link` · `/sso/{code}` · `/sessions` · `/consent`
Services: `/services` · `/services/{id}` · `/services/products` · `/services/products/parameters-schema` · `/services/types` · `/services/expiring` · `/services/{id}/resources` · `/services/{id}/change-product` · `/services/{id}/reinstall` · `/services/{id}/change-password` · `/services/{id}/ctl/{restart|suspend|resume}` · `/services/{id}/rescue[/leave]` · `/services/{id}/backups/*` · `/services/{id}/additional-resources` · `/services/{id}/command/domain.*` · `/services/ssh-keys`
Domains: `/domains` · `/domains/{id}`
Money: `/balance` · `/bonuses` · `/withdraws` · `/withdraws/methods` · `/withdraws/limits` · `/order` · `/billing/recurrent-payments/config`
Support: `/support/tickets` · `/support/tickets/{id}/messages` · `/support/paid-tasks` · `/support/paid-task-templates` · `/support/categories`
Other: `/settings/ssh-keys` · `/push-subscriptions` · `/api-keys` · `/api-keys/{id}` · `/referral`

## Route extraction from the bundles (2026-12-14)

`grep -ohE` over `targets/aeza/recon/js` gives 204 unique front-end route strings. New ones not in the list above:
`/accounts/me/2fa`, `/accounts/me/password`, `/accounts/me/phone`, `/accounts/me/security-confirmations`,
`/auth/magic-link`, `/auth/refresh`, `/auth/logout`, `/auth/tfa/check-allow`, `/auth/tfa/backup-code`,
`/billing/transactions`, `/billing/transactions/{id}`, `/billing/payment-methods`, `/companies/own`,
`/companies/{id}`, `/companies/{id}/invoices`, `/companies/{id}/kyb/request`, `/companies/{id}/reseller/request`,
`/consent/me`, `/consent/revoke`, `/referral-programs/{tiers,top,daily-stats}`, `/services/operating-systems[/recipes]`,
`/services/{id}/command/domain.*`, `/support/tickets/{id}/{archive,rate,read,count}`,
`/support/paid-tasks/{id}/{approve,cancel,reject,review,submit}`, `/centrifugo/auth`, `/promo/giftcodes/{code}/use`,
`/auth/sso/{provider}/{login,registration}`.

Note: `apiPathPrefixes` in these bundles belongs to the customer **WAF** config (mixed mode / Geo ACL),
not to API-key scoping.

## Observations

| # | Test | Result |
|---|---|---|
| 1 | `GET /api/v2/accounts/me` without auth | 401 `not_auth`, no data |
| 2 | Same request with `Origin: https://evil.example` | **No `Access-Control-Allow-Origin`** returned; only `access-control-allow-credentials: true` and `vary: Origin`. No CORS reflection → negative. |
| 3 | `GET /api/v2/auth/sso/available` without auth | 200 `["yandex","telegram"]` — public, expected |

## Candidate directions (unverified, need an owned account)

1. **IDOR on `/services/{id}` family** — the richest reward band (€32–730) and the class the vendor names explicitly. Needs two owned accounts to compare.
2. **`/api-keys` scope** — `apiPathPrefixes` exists in the UI; check whether a key restricted to one path prefix can use other endpoints.
3. **`/auth/delegations` and `/sso/link`** — cross-account access grant; check who can create a delegation for whom.
4. **`/support/tickets`** — ticket/message read by id, attachment access.
5. **Balance/withdraw logic** — bonus balance and the 50% withdraw rule; only with owned money, no real payout.

None of these is tested yet. Aéza account registration and any order need the user's decision first.
