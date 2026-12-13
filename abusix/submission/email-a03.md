===== SUBMISSION EMAIL — paste to security@abusix.com =====

To: security@abusix.com
Subject: [VDP] A-03 — Unverified manual-network registration allows arbitrary IP range claim (app.abusix.com)

Hello Abusix Security team,

I am submitting this finding under your public Vulnerability Disclosure Program
(https://abusix.com/security/disclosure/). Full report and PoC are attached; a
condensed version follows below. This is a separate finding from A-01 (submitted
2026-11-25); they share a root cause but affect different resources.

----------------------------------------------------------------
Finding: Unverified manual-network registration allows any authenticated
         user to claim arbitrary IP ranges (CIDR) without ownership proof.

Endpoint: POST https://app.abusix.com/next-api/graphql
Mutation: createManualNetwork(input: { netname: "<label>", cidr: "<any CIDR>" })
Auth:     authenticated customer-portal session
          (WorkOS cookie -> /next-api/auth/refresh-token -> Bearer token)
Severity (proposed): Medium - High

----------------------------------------------------------------
Repro (requires a logged-in session on app.abusix.com):

  const {accessToken} = await (await fetch('/next-api/auth/refresh-token',
    {method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json();
  await fetch('/next-api/graphql', {method:'POST',
    headers:{'Content-Type':'application/json','Authorization':'Bearer '+accessToken},
    body: JSON.stringify({
      query: 'mutation($i:CreateManualNetworkInput!){createManualNetwork(input:$i)}',
      variables: { i: { netname: 'test', cidr: '8.8.8.0/24' } }
    })}).then(r=>r.json());
  // => {"data":{"createManualNetwork":true}}

A subsequent query { networks(limit:50){ id cidr netname manualNetworkId } }
returns the range as registered to the account.

----------------------------------------------------------------
Observed on 2026-11-26 against the production host app.abusix.com from account
dannyshine1028@outlook.com (accountId=189705, userId=192573):

  8.8.8.0/24 (Google Public DNS, AS15169) registered as:
    id=1244168, manualNetworkId=26108, netname="bb-test-net"

No ownership verification was performed — no WHOIS/RDAP check, no LOA upload,
no BGP/RPKI validation, no DNS challenge, no pending/review state.

The test network was cleaned up via:
  removeManualNetwork(manualNetworkId: 26108)
  => {"data":{"removeManualNetwork":true}}
  Final networks list: []

Note: cleanup required the manualNetworkId field (26108), NOT the general network
id (1244168). Using the wrong ID returns ManualNetworkNotFoundError.

----------------------------------------------------------------
Contrast with createAsn:

  createAsn(input: {asnNumber: "15169"})
  => "No valid asn number" (rejected — ASN ownership IS validated)

This makes the absence of validation on createManualNetwork more notable: the ASN
registration path validates ownership, but the network registration path does not.

----------------------------------------------------------------
Impact (short form):

1. Abuse-report hijacking: an attacker claiming a victim's IP range could receive
   abuse reports meant for the legitimate operator. Reports contain IPs, timestamps,
   and descriptions of malicious activity.
2. Data poisoning: false network-to-account mappings degrade the integrity of
   Abusix's network abuse intelligence — the core product.
3. Competitive intelligence: claiming a competitor's ranges gives visibility into
   abuse complaints filed against their infrastructure.
4. Registration denial: if uniqueness is enforced across accounts, the attacker
   blocks the legitimate operator from onboarding.
5. Low barrier: self-serve signup, no payment, no human review.

Not demonstrated / explicitly out of scope:
  - no access to other customers' existing data,
  - no auth bypass / RCE,
  - no change to billing or subscription state,
  - abuse report routing not tested (would require third-party action).

----------------------------------------------------------------
Known-issue check against your published OOS list:

  - "Denial of service, load or stress testing": N/A. Single mutation call.
  - "Missing security headers without demonstrated attack": N/A. Working state
    change demonstrated.
  - "Rate-limiting reports without working attack": N/A. The first unthrottled
    call already registers an unowned range.
  - "Automated scanner output without demonstrated impact": N/A. Hand-crafted
    using the UI's own mutation.

----------------------------------------------------------------
Suggested mitigations (non-prescriptive):

  (a) WHOIS/RDAP cross-check before persisting the network claim.
  (b) LOA upload requirement for manual network registration.
  (c) BGP/RPKI validation for announced prefixes.
  (d) Pending/review queue instead of immediate persistence.
  (e) Cross-account uniqueness constraint on CIDR claims.

----------------------------------------------------------------
Relationship to A-01:

Both findings share the same root cause (mutation trusts user's resource-ownership
claim without verification) but affect different resource types:
  - A-01: email addresses (createAbuseAddress) — impact is email weaponization
  - A-03: IP ranges (createManualNetwork) — impact is data poisoning / report hijacking

A-03 is arguably more severe in the data-integrity dimension because there is NO
verification step at all (A-01 at least sends a verification email, even though
the email dispatch itself is the vulnerability).

----------------------------------------------------------------
Disclosure: I will coordinate per your published 90-day window and will not
discuss publicly until the fix is deployed, or 90 days from this email,
whichever comes first.

Happy to answer any questions or re-run the PoC on request.

Thanks,
Danny Shine (dannyshine1028@outlook.com)

---
Attachments:
  - REPORT-A03.md   — full technical write-up
  - poc-a03.html    — self-contained browser PoC
  - transcript-a03.txt — raw request/response log from 2026-11-26
