# PROGRAM — Aéza Bug Bounty

Captured 2026-12-14 from https://aeza.net/bugbounty (EN) and https://aeza.net/ru/bugbounty (RU).
This file is the scope gate. No target test starts until the asset and rules below are confirmed.

## Program

| Field | Value |
|---|---|
| Program | Aéza Bug Bounty (self-hosted, no third-party platform) |
| Policy URL | https://aeza.net/bugbounty · RU: https://aeza.net/ru/bugbounty |
| Operator | EZ Infrastructure Limited (EN page) / Aeza International LTD, company no. 15109642 (RU page) |
| Submission | Support form only: https://my.aeza.net/?support (also support@aeza.net, @aeza_support_bot) |
| Rewards | Credited to the Aéza account **bonus balance** in EUR; up to 50% withdrawable (card, e-wallets, crypto, company account) |
| Payout timing | RU page: after the bug is found and verified, within 2 business days (stated) |
| Duplicates | RU page: "оплачиваются только новые ошибки" — only new bugs are paid |
| Disclosure | No disclosure policy published. Treat as private until fixed. |

## In scope (what the page says)

| Type | Statement |
|---|---|
| Web / account area | RU page: "в любых участках нашего сайта или лк" (any part of our site or the client panel) |
| Client data | Leak of client e-mails, phone numbers or service information — "any access to confidential information" |
| Servers | RCE; reading local files (LFR/RFI/XXE); SQL injection |
| Client VPS | Unauthorized deletion, reinstall or other critical actions on client VPS |
| Other | IDOR / sensitive data disclosure / memory leaks; non-critical backend bugs; anything else judged important |

Hosts seen in navigation (candidate assets, **not** individually confirmed as in scope):
`aeza.net` · `my.aeza.net` · `kmi.aeza.net` · `wiki.aeza.net` · `aezastatus.com` · `terminator.aeza.net`.

## Out of scope / prohibited

**Not published.** The page has no asset list, no excluded-vulnerability list, no prohibited-action list and
no safe-harbour statement. Recorded as a scope gap (Claude.md 2-0: unknown = do not test).

Working assumptions until the vendor answers (conservative, from Claude.md ch.0):
- No DoS, no brute force, no automated scanners, no mass account creation, no social engineering.
- No access to other users' data or servers; owned accounts and synthetic data only.
- Read-only. No delete/reinstall/reboot on any VPS, no data changes.
- Report through the support form only. No public disclosure.

## Report requirements

Not specified beyond "report via support". Use `Tools/Report-Web-Template.md`: HTTP request/response,
step-by-step reproduction, impact, fix, and a PoC video where the impact needs it.

## Reward-eligible impact map (Claude.md 2-0-6)

| Asset | Reward-eligible impact | Reachable read-only? |
|---|---|---|
| my.aeza.net (client panel + API) | IDOR across accounts, client e-mail/phone leak, balance/order manipulation, ATO | Needs an owned account; unauthenticated part: login/registration/recovery only |
| aeza.net (public site) | SQLi, LFI, XSS with session impact | Partly; page did not answer from this host on 2026-12-14 (timeout) |
| kmi.aeza.net (Next.js app) | IDOR, data leak, XSS | Partly, public pages |
| Order/payment flow | Price or balance manipulation | Needs an owned account and a real order |
| VPS management | Cross-account VPS control | Out of limits for this pass (no write tests) |

## Engagement limits for this session

Passive/read-only: public pages, public JS bundles, headers, and unauthenticated API responses.
No account creation or order yet — the value of an Aéza account depends on a payment/verification step
that the user has not approved. Any authenticated pass needs the user's own account.

## Progress

- 2026-12-14: policy captured. Public headers and panel shell fetched. No candidate yet.
