---
description: Open questions for team invitations — the decisions waiting on people.
tags: [open-questions, invitations]
---

# Open Questions: Team Invitations

These came up while building [team invitations](https://github.com/acme/relay/blob/main/docs/design/team-invites.md).

## Product

**Q: What happens when someone accepts an invite into a full workspace?**

An admin can send more invites than the workspace has seats ([the invite form does not check the seat count (InviteForm.tsx, lines 88–104)](https://github.com/acme/relay/blob/4b7d21e/app/invites/InviteForm.tsx#L88-L104)). Pricing is per seat. When the last seat fills, the next acceptance has no defined result.

- **Option A**: block the acceptance and ask the admin to upgrade. Revenue is protected, but the invitee must wait.
- **Option B**: accept the invitee and add one seat to the next invoice. Growth is smooth, but the charge can surprise the admin.
- **Option C**: stop new invites when the seats are full. This is simple, but teams often invite before they upgrade.

**While open**: invites send without a seat check. An acceptance into a full workspace fails with a generic error.

## UX

**Q: Which account must the accept page use when the signed-in account does not match the invite email?**

Many people hold a work account and a personal account. Today the accept page joins whichever account is signed in ([the code has no match check (AcceptPage.tsx, lines 30–58)](https://github.com/acme/relay/blob/4b7d21e/app/invites/AcceptPage.tsx#L30-L58)). Support sees the result ([issue #3121: "invited my work email, joined as my personal account"](https://github.com/acme/relay/issues/3121)).

```mermaid
flowchart TD
    L(["Invitee opens the invite link"]) --> S{"Signed in?"}
    S -->|"no"| A["Sign in or sign up with the invite email"]:::ships
    A --> J(["Joins the workspace"]):::ships
    S -->|"yes — same email"| J
    S -->|"yes — different email"| Q{"this question"}:::open
    Q -.-> W["Switch to the invited account"]:::candidate
    Q -.-> C["Join with the signed-in account"]:::candidate
    Q -.-> O["Sign out and start again"]:::candidate

    classDef ships fill:#81D4FA,stroke:#0277BD,color:#000
    classDef open fill:#FFE082,stroke:#F57C00,color:#000
    classDef candidate fill:#FFE082,stroke:#F57C00,color:#000,stroke-dasharray: 5 5

    %% MEANING: blue ships today; amber is this question — dotted amber nodes are the candidate answers
```
*Colors: blue = ships today. Amber = this question and its candidate answers.*

- **Switch to the invited account**: correct, and it adds one step.
- **Join with the signed-in account**: no friction, and the tickets continue.
- **Sign out and start again**: safe, and it loses the most people.

**While open**: the accept page joins the signed-in account. The tickets continue.

## Security

**Q: Who must approve the renewal of an expired invite?**

An invite link expires after 14 days ([the token lifetime (config.ts, lines 12–19)](https://github.com/acme/relay/blob/4b7d21e/app/invites/config.ts#L12-L19)). People often open the link late. Today the page shows "This invite expired" and offers nothing. The rest of the flow is settled. The approval step inside it is not.

```mermaid
sequenceDiagram
    participant I as Invitee
    participant R as Relay
    participant A as Admin

    I->>+R: opens the invite link on day 15
    R-->>-I: shows that the invite expired on day 14

    rect rgba(255, 224, 130, 0.35)
        Note over I,A: This question: who approves the renewal?
        alt the admin approves
            R->>A: asks to renew the invite
            A-->>R: approves
        else renewal is automatic
            R->>R: renews the invite
        end
    end

    R--)I: emails a fresh invite link
    I->>R: joins the workspace

    %% MEANING: the amber region is the undecided span — the alt branches are the candidate answers; everything outside it ships
```
*Region: amber = the span this question decides. The two branches are the candidate answers.*

- **The admin approves**: access stays under the admin's control, but the invitee must wait for a person.
- **Renewal is automatic**: the invitee continues at once, but the link then works longer than the admin planned.

**While open**: an expired invite stays expired. The admin must send a new invite.

## Legal

**Q: How long can we keep the email address of an invitee who never accepts?**

A pending invite stores a name and an email address for a person who gave us nothing and has no account ([the invite row has no expiry (schema.sql, lines 41–52)](https://github.com/acme/relay/blob/4b7d21e/db/schema.sql#L41-L52)). This is personal data with no retention period. We need a period and a lawful basis.

**While open**: blocked. The feature cannot launch, because pending invites never expire.

---

## Why This Works as an Exemplar

**Only decisions a person must make.** The same work also raised "does the invite email render in Outlook?" and "how long is the token?". The implementer answered those by trying, so they never appear here. Each question that remains needs authority (how pricing behaves, the security position), taste (an interface), or legal advice (how long to keep data).

**Sorted by who answers.** The seat question came up during engineering work, but it is filed under Product, because the decision is about how pricing behaves, not about a mechanism. Each section is addressed to one discipline and holds only what that reader can settle. There is a Security section because this piece of work raised a security question; the disciplines come from the work, not from a fixed list.

**Controlled entries.** Every **Q:** line is one ASD-STE100 sentence of under 20 words, and it starts the entry, with no label above it and no date beside it. The text under each question follows the specification's rules for descriptive writing: short sentences, active voice, simple tenses, and one idea each.

**Diagrams only where they help.** The account-mismatch question has a flowchart, because three ways of arriving, one shared outcome, and one open branch don't fit in a sentence. The renewal question has a sequence diagram, because the question is who acts and in what order; the amber region marks the one step that waits, with the possible answers drawn as its branches. The other entries stay as prose, because their shape fits in words. The mermaid value test decides, not a wish to decorate.

**Answerable where it is read.** No entry requires opening the codebase or another document. Three entries proceed on a stated assumption. The Legal entry shows the blocked case: the launch waits, and the file says so.

**Links a person can follow.** Line ranges use commit permalinks, and the link text says what the link shows. A reader on a phone sees exactly what the asker saw.

**Answers arrive somewhere else.** No entry has an Answer field. Replies come back in a session or a review comment. The answer goes into the document it belongs in, and the entry is deleted in the same change. Over time the document empties, and empty is its healthy state.

**It has no `verified` key, and neither would a real one.** Open-questions documents never carry the key: the entries are questions rather than claims, and each link is pinned to its own commit.
