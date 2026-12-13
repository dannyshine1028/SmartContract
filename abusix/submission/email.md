===== SUBMISSION EMAIL — paste to security@abusix.com =====

To: security@abusix.com
Subject: [VDP] A-01 — Unverified abuse-address registration causes Abusix to send verification mail to arbitrary third-party addresses (app.abusix.com)

Hello Abusix Security team,

I am submitting this finding under your public Vulnerability Disclosure Program
(https://abusix.com/security/disclosure/). Full report and PoC are attached; a
condensed version follows below.

----------------------------------------------------------------
Finding: Unverified abuse-address registration triggers Abusix-origin
         verification email dispatch to arbitrary third-party addresses.

Endpoint: POST https://app.abusix.com/next-api/graphql
Mutation: createAbuseAddress(input: { address: "<any valid email>" })
Auth:     authenticated customer-portal session
          (WorkOS cookie → /next-api/auth/refresh-token → Bearer token)
Severity (proposed): Medium – High

----------------------------------------------------------------
Repro (requires a logged-in session on app.abusix.com):

  const {accessToken} = await (await fetch('/next-api/auth/refresh-token',
    {method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json();
  await fetch('/next-api/graphql', {method:'POST',
    headers:{'Content-Type':'application/json','Authorization':'Bearer '+accessToken},
    body: JSON.stringify({
      query: 'mutation($i:CreateAbuseAddressInput!){createAbuseAddress(input:$i)}',
      variables: { i: { address: 'abuse@google.com' } }
    })}).then(r=>r.json());
  // => {"data":{"createAbuseAddress":true}}

A subsequent query { abuseAddresses(limit:50){ id address verifiedAt verificationSentAt } }
returns the row with verificationSentAt set to the dispatch timestamp.

----------------------------------------------------------------
Observed on 2026-11-25 against the production host app.abusix.com from account
dannyshine1028@outlook.com (accountId=189705, userId=192573). Four addresses
registered end-to-end:

  abuse@google.com      (verificationSentAt 2026-11-25T12:33:27.766Z)
  abuse@abusix.com      (verificationSentAt 2026-11-25T12:33:28.507Z)
  abuse@microsoft.com   (verificationSentAt 2026-11-25T12:38:49.026Z)
  security@apple.com    (verificationSentAt 2026-11-25T12:38:50.616Z)

All four records were removed via removeAbuseAddress(abuseAddressId: Int!)
at the end of the test. The account's abuseAddresses list is currently [].

----------------------------------------------------------------
Impact (short form):

1. An attacker controlling any Abusix account can trigger an Abusix-origin
   email to any syntactically-valid address. Signup is free/self-serve
   (WorkOS AuthKit, no manual review).
2. The sender is Abusix, whose mail enjoys exceptionally clean reputation
   at major ISPs because of your core anti-abuse business — delivery is
   essentially guaranteed, and the mail will reach a human.
3. Operational cost at target abuse desks (abuse@/security@ inboxes at
   large providers) is immediate: each dispatch is a human-handled ticket.
4. Phishing amplifier: the message is a branded, signed verification mail
   whose click-target can be presented as Abusix-authored.
5. Dedup is per-account; a second attacker-controlled account can repeat
   the same victim address, so the current same-account guard is not a
   mitigation across the attack population.

Not demonstrated / explicitly out of scope of this report:
  - no access to other customers' data,
  - no auth bypass / RCE,
  - no change to billing or subscription state.

----------------------------------------------------------------
Known-issue check against your published OOS list:

  - "Spam / SPF/DKIM/DMARC/DNSSEC suggestions": N/A. This is an
    authorization flaw in your own app's email-dispatch path, not a
    config suggestion.
  - "Missing security headers without demonstrated attack": N/A.
  - "Rate-limiting reports without working attack": N/A. The bug is
    that the very first unthrottled call already dispatches mail to a
    non-owned address; rate-limiting is an amplification concern, not
    the finding.
  - "Automated scanner output without demonstrated impact": N/A. The
    repro was hand-crafted using the UI's own mutation.

----------------------------------------------------------------
Suggested mitigations (non-prescriptive):

  (a) Defer the verification-mail send until a domain-ownership check
      is satisfied for the address's domain (e.g., DNS TXT record, or
      the domain already being linked to an ASN/network on the account).
  (b) Globally debounce "verification mail recently sent to this address"
      across all accounts, not just within one.
  (c) Per-account + per-destination-domain rate limits on
      createAbuseAddress mail-dispatch.

----------------------------------------------------------------
Disclosure: I will coordinate per your published 90-day window and will
not discuss publicly until the fix is deployed, or 90 days from this
email, whichever comes first.

Happy to answer any questions or re-run the PoC on request.

Thanks,
Danny Shine (dannyshine1028@outlook.com)

---
Attachments:
  - REPORT.md   — full technical write-up
  - poc.html    — self-contained browser PoC
  - transcript.txt — raw request/response log from 2026-11-25
