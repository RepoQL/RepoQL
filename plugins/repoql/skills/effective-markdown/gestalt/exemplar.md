---
description: How a fictional Identity service issues tokens, why reports still open during a sign-in outage and when permission changes take effect.
tags: [gestalt, identity, sign-in, token validation, reports, membership, revocation]
---

# How Identity and Reports share an access decision

Identity gives Mira's browser a signed copy of her permissions for one organisation. Reports uses that copy to decide whether she can open a report. Reports can make its decision long after Identity made its own.

## Whose permissions go into the token?

Mira works with two organisations. She can read reports for Harbour and enter expenses for Hill. She signs in once through her company's identity provider and chooses Harbour.

| Question | Who answers it? | What does that tell us about Mira? |
|---|---|---|
| Who signed in? | Her company's identity provider checks her credentials. | It's Mira whichever organisation she chooses. |
| What can she do here? | Identity looks up her membership of the chosen organisation. | Her Harbour membership lets her read reports there. |
| Can she open this report? | Reports checks the token against the report she requested. | A Harbour token can only open Harbour reports. |

Identity signs a token containing Mira's identity, Harbour's identifier and her Harbour permissions. It expires in an hour. To work in Hill, Mira needs a token for Hill. Giving her a second membership doesn't give her a second identity.

## Which requests still work when Identity is down?

Ten minutes later Identity goes offline. Mira opens a Harbour report she hasn't seen before. Her browser sends the token. Reports already has the public key to verify its signature. It checks the expiry, matches the organisation and finds the permission to read. The report opens.

Mira tries to switch to Hill. Her company's identity provider still knows who she is, but Identity can't issue a Hill token. Back in Harbour she opens another report without difficulty.

When the Harbour token expires, Reports will reject it. If Identity is still down, Mira can't get a replacement. Two colleagues who signed in at different times can lose access at different times during the same outage.

## When do permission changes take effect?

Imagine Identity stays online and an administrator removes Mira's Harbour reading permission ten minutes after sign-in. Which of the checks in Reports will now fail?

All of them still pass for the original token. The signature tells Reports what Identity issued. Reports has no channel for learning what changed afterwards. A newly issued Harbour token will reflect the removal, but for the remaining fifty minutes Mira can still use the original one.

Granting access works the same way. If the administrator gives Mira permission to read reports in Hill, a Hill token issued before the grant still lacks that permission.
