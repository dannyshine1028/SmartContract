# Be-Salt FINDINGS

Program: `https://www.be-salt.com/en/vulnerability-reporting`  
Research window: 2026-11-28 UTC  
Status: submitted by responsible-disclosure email; verified in Outlook Sent Items on 2026-11-28 UTC; do not resubmit  
Contact in official policy: `legal@be-salt.com`

## Scope applied

- Enabled asset: `https://www.be-salt.com` and its same-origin public pages/APIs.
- The official policy broadly covers vulnerabilities affecting SALT applications and infrastructure but does not publish a domain-by-domain asset table.
- Conservative interpretation: only `www.be-salt.com` was requested.
- Never requested during this engagement:
  - `api.be-salt.com`
  - `table.be-salt.com`
  - `support.be-salt.com`
  - `storage.be-salt.com`
  - `nrb.ttm.mybluehost.me`
  - other subdomains, IP ranges, repositories, cloud assets, or contracts
- Excluded: mobile applications, external services, paid resources, purchases, DoS, mass collection, social engineering, and destructive/state-changing tests.
- No cookies, account credentials, or Authorization headers were used.

## F1 — Hidden Dating participant fields returned by unauthenticated API

- Class: unauthenticated information exposure / broken access control at the response layer
- Endpoint: `GET https://www.be-salt.com/api/getDatingContent`
- Related UI: `https://www.be-salt.com/third-wheel-dates`
- Proposed severity: Low
- CVSS:3.1: `AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = `5.3`
- Validation level: Level 3
- Reachability: R1 + R2 + R3
- Submission status: submitted to `legal@be-salt.com`; verified in Outlook Sent Items; do not resubmit

### Hypothesis

The public Dating page suppresses one Season 8 record marked `hide: true`, but the same-origin API may serialize the record to unauthenticated callers. Client-side hiding is not an authorization boundary if the raw response remains available.

### Request used

```http
GET /api/getDatingContent HTTP/1.1
Host: www.be-salt.com
Accept: application/json
User-Agent: BeSalt-Security-Research-PoC/1.0
```

No Cookie or Authorization header was sent.

### Measured API result

| Observation | Value |
|---|---|
| HTTP status | `200` |
| Final URL | Exact scoped endpoint; no redirect |
| Content-Type | `application/json; charset=utf-8` |
| Body size | `11,875` bytes |
| Body SHA-256 | `5971b876a281804321e172252e70a22cf12284b7cff47025fafa96c2b8e0abff` |
| Top-level key | `seasons` |
| Season count | `8` |
| Season 8 API records | `16` |
| Season 8 records with `hide: true` | `1` |
| Season 8 records not marked hidden | `15` |

The hidden record contains these fields and types:

| Field | Type |
|---|---|
| `name` | string |
| `age` | integer |
| `location` | string |
| `season` | integer |
| `episode` | integer |
| `image` | string |
| `hide` | boolean (`true`) |

The hidden record's UI identifier was hashed before evidence was written:

```text
9e332832bc73e7a1e8d8323d8002ab7b9ead3e7d98816125d0a79a572aceb0a5
```

Names, location values, image identifiers, ages, and episode values are intentionally omitted from this record. The unredacted API response remains in the private working evidence and must not be attached to a report.

### Measured UI result

A fresh unauthenticated Chromium context was used for each case. Images, analytics, external origins, Cloudflare image-resizing requests, and non-GET methods were blocked. No form was submitted.

| Case | HTTP | Cookies | Profile/message form | Season 8 visible cards | Hidden identifier in body text |
|---|---:|---|---:|---:|---|
| Visible control | `200` | none | present | n/a — detail view | false |
| Hidden record via `?date=` | `200` | none | absent | `15` | false |
| Invalid identifier control | `200` | none | absent | `15` | false |

This is the relevant asymmetry:

- The API returns `16` Season 8 records, including the hidden record.
- The UI exposes only `15` Season 8 detail cards.
- The hidden identifier is absent from the visible page text.
- A direct route using the hidden identifier does not open its profile/message form, matching the invalid-identifier control.
- A valid visible identifier opens the form.

The exact internal reason the live DOM omits the hidden record is not proven. The finding does not depend on that implementation detail; it depends on the measured API/UI mismatch.

### Relevant client code

The live page chunk calls the public API directly:

```javascript
let e = await O.A.get("/api/getDatingContent");
t(e.data.seasons);
```

Profile selection rejects hidden or disabled records:

```javascript
w = v?.date && e.flat().find(
  e => (e.image ? e.image === v.date : e.name === v.date)
    && (!e.matched || e.overrideSend)
    && !e.disabled
    && !e.hide
);
```

The chunk also contains a `hide` render branch. The live DOM measurement, rather than that branch alone, establishes what a current unauthenticated visitor actually sees.

Verified page chunk:

```text
URL: https://www.be-salt.com/_next/static/chunks/pages/third-wheel-dates-61f40d6a790999b6.js
Size: 23,628 bytes
SHA-256: 3f7d42291b5720603d5ed3f907fa12957cdf8f1f7189297bcbdc2040ab4c640c
```

### Root cause

The public API serializes the hidden participant record without server-side authorization, filtering, or field redaction. The UI's client-side suppression cannot protect the same data from a direct API request. No server source code was available, so no more specific server implementation is claimed.

### Impact

Any unauthenticated third party can issue one GET request and obtain the currently hidden Season 8 participant's:

- name
- age
- coarse `location` value
- season and episode
- image identifier

The observed scope is one currently hidden record. This is disclosure of another person's data, not the researcher's own data. No victim interaction or SALT account is required.

The `image` value is an identifier in the response. No image was fetched, no `storage.be-salt.com` request was made, and photo retrieval is not claimed.

### Level 3 and reachability

- **Level 3 — security invariant violation:** the application suppresses a participant in the UI while the unauthenticated API returns that participant's personal fields.
- **R1:** the trigger is one unauthenticated GET executable by any third party.
- **R2:** reproduced against the current production deployment on 2026-11-28 UTC.
- **R3:** the disclosed record belongs to another participant, not the researcher.

### Seven-question gate

1. **Exact minimal reproduction:** pass — one unauthenticated same-origin GET, no account and no paid resource.
2. **Program acceptance:** pass with policy caveat — the policy has no explicit accepted-impact table, but broadly invites SALT application vulnerabilities and does not exclude personal-data exposure.
3. **Scope:** pass — the affected host is the conservatively enabled `www.be-salt.com` asset.
4. **Privilege:** pass — no authentication or privilege is required.
5. **Known/disclosed duplicate:** pass based on available public searches for `getDatingContent` and Be-Salt reports; private program duplicates cannot be ruled out.
6. **Concrete security impact:** pass — actual fields from a record suppressed in the live UI are returned, not merely a configuration concern.
7. **Rejected informational class:** pass — this is not header absence, version disclosure, rate limiting, self-XSS, or enumeration alone; another person's hidden data is exposed.

### Honest non-claims

- No account takeover or authentication bypass was demonstrated.
- No email address, phone number, exact address, government ID, or payment data was observed in the hidden record.
- No photo was retrieved.
- No message was sent and no state-changing API was called.
- No other user's account was accessed or modified.
- No mass harvesting was performed.
- No external subdomain was requested.
- No claim is made about the reason the participant was hidden.
- No claim is made that every historical or future record will remain exposed.
- Public search cannot prove the absence of a private duplicate report.

### Remediation

1. Filter hidden records server-side before returning `/api/getDatingContent`; do not rely on client-side `hide` handling.
2. Apply an explicit response DTO/allowlist for public participants and omit internal visibility fields such as `hide` from public responses.
3. Add an unauthenticated regression test asserting that records marked hidden are absent from the API response and cannot be selected through the `date` query parameter.
4. Review retention and consent for hidden participant data and remove fields that are not necessary for the public page.
5. Consider short-lived caching only after authorization/filtering is enforced at the response layer.

### Evidence files

- `evidence/poc_run_redacted.json` — fresh API-only PoC output
- `evidence/poc_browser_visibility_redacted.json` — fresh browser asymmetry output
- `evidence/dating_visibility_dom_checks.json` — redacted DOM checks
- `evidence/dating_route_asymmetry_checks.json` — visible/hidden/invalid route controls
- `evidence/dating_hidden_fields_redacted.png` — redacted comparison image
- `poc/getDatingContent_hidden_profile.py` — standard-library API PoC
- `poc/browser_dating_visibility.py` — Playwright UI control PoC

`targets/be-salt/evidence/dating_visibility_browser_checks.json` remains private working evidence because its blocked-request URLs include public image filenames. It is not included in the submission package.

### Reproduction commands

API-only:

```bash
python3 Source/be-salt/poc/getDatingContent_hidden_profile.py \
  --season 8 \
  --expect-sha256 5971b876a281804321e172252e70a22cf12284b7cff47025fafa96c2b8e0abff
```

Browser control, using a Python environment with Playwright and Chromium installed:

```bash
python3 Source/be-salt/poc/browser_dating_visibility.py
```

Both PoCs intentionally print only counts, field names/types, hashes, statuses, and redacted values.

## Other candidates not promoted to reports

| Candidate | Result |
|---|---|
| Reset/linkup URL transmitted to same-origin analytics collector | Transmission observed; downstream viewer/forwarding and R3 impact not proven |
| Helpdesk `userId` modification | No cross-user effect proven |
| Chat `sessionId` manipulation | No victim identifier acquisition path or cross-user impact proven |
| Stripe subscription tampering | Not tested because it can create external paid resources |
| Dating/Wingman message APIs | Not called because they are state-changing |
| Jetpack CVE-2026-106601 / CVE-2026-106602 | Installed `16.5-a.5` is newer than fixed `16.3`; not affected |
| TranslatePress 3.4.1 known issue | Installed version is patched |
| All-in-One WP Migration | Version unknown; unauthenticated backup endpoint returned `401`; no exploit attempted |
| WordPress admin/Jetpack/site-health endpoints | Unauthenticated requests returned `401` or `404` |
| `/api/getStoryContent` extra parameters | Ignored; no authorization difference observed |
| `/api/getApplication` redirect | Fixed external application link; not an open redirect |
| Token-bearing Next.js data routes | Returned `private, no-cache, no-store` |
