# Be-Salt / SALT Bug Bounty Program

- Reviewed: 2026-11-28
- Official policy: https://www.be-salt.com/en/vulnerability-reporting
- Mode: bug bounty
- Program contact: `legal@be-salt.com` (decoded from the policy page's Cloudflare email-protection link)

## 1. Program summary

- SALT states that it has operated a paid bug bounty program since March 2021.
- Maximum advertised reward: **£4,000**.
- Rewards are assessed by severity, exploitability, demonstrated impact, and report quality.
- Related vulnerabilities with the same root cause may be assessed together.
- Reports should include a clear description, impact, and sufficient reproduction information.
- Researchers must not access or disclose users' personal information, disrupt services, or perform destructive testing.
- Vulnerability details must remain confidential during investigation and remediation.
- The policy directs researchers to the reporting channel for reports, testing authorization, and eligibility questions.

## 2. Exact published scope wording

> SALT has operated a paid bug bounty program since **March 2021**, rewarding independent security researchers for responsibly identifying and reporting vulnerabilities affecting our applications and infrastructure.

> For vulnerability reports, testing authorization or questions about bounty eligibility, please contact our team through the reporting channel below.

The policy page contains **no explicit domain, application, API, IP, repository, cloud, smart-contract, or mobile asset list**. It also contains **no explicit Out of Scope asset table**.

A valid `security.txt` document was not found at `https://www.be-salt.com/.well-known/security.txt`; the request returned homepage-like application content. `robots.txt` identifies `https://www.be-salt.com` as the host, lists two sitemaps, and disallows `/api/getApplication`. A robots rule is not an authorization or vulnerability statement.

## 3. Asset classification for this engagement

| Asset | Classification | Permitted work in this case |
|---|---|---|
| `https://www.be-salt.com` and its public same-origin routes | Directly supplied official web origin; the policy's broad application wording reasonably includes the public website | Passive/read-only mapping, delivered HTML/JavaScript review, public GET requests, and non-destructive browser observation. Active exploitation remains disabled while testing authorization is unresolved. |
| `https://www.be-salt.com/blog/` | Same-origin public WordPress blog listed in official sitemaps | Passive/read-only mapping only. No comments, uploads, account creation, or state changes. |
| `https://www.be-salt.com/api/getApplication` | Same-origin public application-link endpoint linked by the site; disallowed in robots.txt | Route/reference review only initially. Any request must be a normal public GET and must not be fuzzed or automated. |
| `https://support.be-salt.com` | Linked Helpdesk, but not explicitly named in the vulnerability policy | **Unconfirmed; isolated.** No requests or testing until written authorization or official scope clarification. |
| `https://storage.be-salt.com` | Linked public asset host, but not explicitly named in the vulnerability policy | **Unconfirmed; isolated.** No requests or testing until written authorization or official scope clarification. |
| iOS / Android apps | Linked from the website | **Excluded by workspace policy.** No mobile app analysis. |
| Other subdomains, APIs, IPs, cloud resources, repositories, smart contracts | Not listed | **Not authorized by this record.** Do not access or test. |
| Third-party services and external links | Not SALT-controlled | Out of scope. Do not test. |

## 4. Out of Scope and prohibited actions

- Accessing or disclosing users' personal information.
- Service disruption, denial of service, destructive testing, or availability attacks.
- Spam, mass targeting, social engineering, credential guessing, password spraying, or OTP brute force.
- Payments, purchases, paid resources, trading, gifts, subscriptions, or financial transactions.
- State-changing tests against production users or data.
- Mobile application analysis.
- `support.be-salt.com`, `storage.be-salt.com`, other unlisted subdomains, and unlisted infrastructure until authorization is clarified.
- Any logout, account deletion, removal, deactivation, cancellation, withdrawal, unsubscribe, or other destructive route.
- Public disclosure, social-media posting, report submission, or contacting the program without separate explicit user approval.

## 5. Operating limits

- Active scanning: **disabled**.
- DAST / nuclei active templates / ZAP active scan: **disabled**.
- DoS templates: **disabled**.
- Rate: conservative manual/low-rate requests only; no parallel scanning.
- Accounts: only researcher/team-owned accounts, and only if later authorized.
- Evidence: raw observations only; do not collect other users' data.
- Findings: Level 3 plus R1/R2/R3 required before a report draft is treated as submission-worthy.
- Stop if a paid plan, credit purchase, or paid resource becomes necessary; explore free surfaces or switch cases instead.

## 6. Scope conclusion

The program clearly invites responsible vulnerability reports against SALT applications and infrastructure, but it does **not** define asset-level In Scope or Out of Scope lists. This case therefore treats only the directly supplied `www.be-salt.com` origin as the safe investigation boundary. Linked or inferred assets are not silently promoted to in-scope. Active testing authorization remains unresolved and is not assumed.
