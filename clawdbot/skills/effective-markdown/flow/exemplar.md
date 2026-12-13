---
description: Flow for email bounce handling — from ISP rejection through suppression.
tags: [flow, email, bounces, suppression]
---

# Email Bounce Flow

What should happen when an email can't be delivered, from the recipient's ISP rejecting it through to suppressing the address. Nothing handles bounces today, so this flow proposes how to.

## Why

A bounce means an email wasn't delivered. If we ignore bounces, our reputation as a sender suffers. ISPs block senders that keep emailing dead addresses, so even the mail that does get through lands in spam. And every email sent to a dead address costs money for nothing.

## Trigger

SES publishes an `Email Bounce` event to EventBridge when a recipient ISP rejects delivery.

## Flow Diagram

```mermaid
sequenceDiagram
    participant ISP as Recipient ISP
    participant SES
    participant EB as EventBridge
    participant Handler as Bounce Handler
    participant DB as Database

    SES->>ISP: Delivery attempt
    ISP--)SES: 550 rejection, or NDR hours later

    SES--)EB: Email Bounce event
    EB--)+Handler: Email Bounce event

    Handler->>Handler: Classify by bounceType

    rect rgba(255, 182, 193, 0.3)
        Note over Handler,DB: Hard bounce
        Handler->>DB: Add to suppression list
    end

    rect rgba(255, 224, 130, 0.3)
        Note over Handler,DB: Soft bounce
        Handler->>DB: Record bounce history
        opt 3rd in 30 days
            Handler->>DB: Escalate to suppression
        end
    end

    rect rgba(129, 212, 250, 0.3)
        Note over Handler,DB: Undetermined
        Handler->>DB: Log for review
    end

    Handler--)-EB: Publish MessageBouncedEvent

    %% MEANING: one bounce's journey from ISP rejection to a suppression decision and a downstream event
    %% COLOR: red = permanent suppression, yellow = tracked and may escalate, blue = logged for review only
    %% TIMING: service-to-service arrows are fire-and-forget events; only the database writes wait for an answer
    %% GOTCHA: the three regions are exclusive outcomes of classification; redelivery and the DLQ are omitted — see Error Handling
```
*Regions (exclusive outcomes): Red = hard bounce, suppressed immediately. Yellow = soft bounce, tracked, escalating on the third in 30 days. Blue = undetermined, logged only. Arrows: open arrowheads are fire-and-forget events; solid wait for an answer.*

## Stages

### 1. ISP Rejection
**Actor**:
Recipient ISP
**Action**:
Rejects delivery with an SMTP code, either immediately or hours later as a non-delivery report. The flow has to cope with whenever this happens; it can't influence the timing.
**Output**:
Bounce notification to SES
**Failure**:
None within this flow, because the rejection is what starts it. An ISP that silently drops mail never triggers this flow at all; that gap belongs to the sending flow.

### 2. SES Event Publication
**Actor**:
AWS SES
**Action**:
Publishes the structured bounce event (External Boundary) to EventBridge
**Output**:
Event with bounce type, recipient, diagnostic code
**Failure**:
If the event is lost before it reaches EventBridge, this flow never sees it and none of the later stages run. Only our reputation metrics would show the gap.

### 3. Bounce Classification
**Actor**:
Bounce Handler
**Action**:
Classifies the bounce by permanence
**Output**:
Classification determining suppression action
**Failure**:
A `bounceType` value we don't recognize is classified as Undetermined. It is never dropped.

| Type | SES Value | Meaning | Action |
|------|-----------|---------|--------|
| Hard | `Permanent` | Address doesn't exist | Suppress immediately |
| Soft | `Transient` | Temporary issue | Track; suppress after 3 in 30 days |
| Undetermined | `Undetermined` | Unknown | Log for review, no suppression |

### 4. Suppression Decision
**Actor**:
Bounce Handler
**Action**:
Updates the suppression list based on classification
**Output**:
Address suppressed, or bounce history recorded
**Failure**:
The database is unavailable. EventBridge redelivers the event and the stage runs again. Running it twice is safe, because suppression-list entries are keyed by address (the retry limits are in Error Handling).

### 5. Event Publication
**Actor**:
Bounce Handler
**Action**:
Publishes `MessageBouncedEvent` as a CloudEvent (External Boundary)
**Output**:
Downstream systems notified
**Failure**:
Publishing fails after the suppression list was updated. Redelivery runs the handler again; the second write changes nothing, and the event is published on the retry.

## Termination

Every path ends with a decision about the address, and with the downstream event published. The address is either suppressed (a hard bounce, or the third soft bounce in 30 days), has its bounce history recorded (a soft bounce), or is logged for review (undetermined). Every bounce that reaches the handler leaves a trace. If one doesn't, the stage that dropped it has a bug.

## External Boundary

The flow depends on two contracts: the bounce event SES sends us, and the CloudEvent we send downstream. Everything else is ours to design.

Inbound, from SES via EventBridge:

```json
{
  "detail-type": "Email Bounce",
  "source": "aws.ses",
  "detail": {
    "bounce": {
      "bounceType": "Permanent",
      "bounceSubType": "NoEmail",
      "bouncedRecipients": [{
        "emailAddress": "user@example.com",
        "diagnosticCode": "smtp; 550 5.1.1 User unknown"
      }]
    },
    "mail": {
      "tags": { "messageId": ["our-internal-id"] }
    }
  }
}
```

Outbound, to downstream systems:

```json
{
  "type": "com.acme.communication.MessageBounced",
  "data": {
    "messageId": "our-internal-id",
    "recipientEmail": "user@example.com",
    "bounceType": "Permanent",
    "bounceSubType": "NoEmail"
  }
}
```

| Contract element | Role |
|------------------|------|
| `bounce.bounceType` | Drives classification: `Permanent`, `Transient`, `Undetermined` |
| `mail.tags.messageId` | Joins the bounce back to the message we sent |
| EventBridge redelivery | The retry mechanism the flow relies on when the database is down |

## Error Handling

| Error | Behaviour |
|-------|-----------|
| Database unavailable | EventBridge redelivers the event: at most 3 attempts over 1 hour, then the dead-letter queue |
| No message found for `messageId` | Log a warning and skip it. A bounce for a message we didn't send is worth investigating, but there is nothing to suppress |
| All redeliveries fail | The event goes to the dead-letter queue for manual review. The alarm watches the queue's depth |

## How We'll Know It's Working

- **On a machine**: LocalStack doesn't generate bounce events, so publish one directly to EventBridge and watch the suppression record appear:

  ```bash
  aws --endpoint-url=http://localhost:4566 events put-events \
    --entries '[{
      "Source": "aws.ses",
      "DetailType": "Email Bounce",
      "Detail": "{\"bounce\":{\"bounceType\":\"Permanent\",\"bouncedRecipients\":[{\"emailAddress\":\"test@example.com\"}]},\"mail\":{\"tags\":{\"messageId\":[\"test-123\"]}}}",
      "EventBusName": "communication-events"
    }]'
  ```

- **In tests**: Inject the SES event JSON into the handler. Assert the suppression record is created and the downstream event published; assert a second delivery of the same event changes nothing.
- **In production**: `email.bounced` counter by bounce type, with an alert on sustained spikes. DLQ depth for failures.
- **In staging**: SES mailbox simulator addresses exercise the real path with no reputation impact: `bounce@simulator.amazonses.com` (hard), `ooto@simulator.amazonses.com` (soft).

## Relationship to Other Documents

- `design/communication/suppression.md` — the suppression schema this flow writes to
- `flows/email/quarantine.md` — consumes this flow's output; escalates on high bounce rates
- `flows/email/sending.md` — checks the suppression list this flow maintains, before every send

---

## Why This Works as an Exemplar

**Readers can finish it.** The story, from Why to Termination, takes a few minutes to read and a few sentences to retell. Each Failure line is short: what goes wrong, then what happens next. The reasons behind each choice are left for the design.

**It shows that it is a proposal without saying so.** It has no `verified` key, and the opening states a fact about the system (nothing handles bounces today), which makes it clear that everything after is proposed. When the handler ships, the document will be rewritten to describe what the system does, and will gain the key.

**The story comes first.** The reader gets the why, then the picture, then the stages, then how it ends. The JSON payloads sit further down, in External Boundary, stated once and referred to by name from the stages.

**The diagram follows the mermaid skill.** Open arrowheads show events that nobody waits on, and solid ones appear only where something waits for an answer. The handler's work is shown as one activation. Colored `rect` regions mark the three outcomes, which are exclusive, and the colors are explained twice: in a `%% COLOR` comment for agents and in the visible legend for people.

**Asking about failure at every stage found real problems.** Mail an ISP drops silently never reaches this flow (stage 1). An event lost before EventBridge is invisible to every later stage (stage 2). A publish that fails after the suppression write leaves the work half done, which safe redelivery then repairs (stage 5).

**Each failure fact lives in one place.** A stage's Failure line says what goes wrong there and where the flow goes next. The Error Handling table holds the policy that applies across stages: the retry limit, the dead-letter queue, and the alarm. Neither repeats the other.

**Termination lists every ending, and the template is used as a guide.** Termination names every end state the branches reach and rules out endings that leave no trace, instead of repeating stage 5's output. There is no Timing section, because this proposal makes no promises about timing. Leaving a section out says something too.
