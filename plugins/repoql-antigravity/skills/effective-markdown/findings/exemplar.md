---
description: How the system sends SMS — two delivery pathways, chosen by carrier.
tags: [findings, sms, delivery]
---

# SMS Delivery Pathways

**Question**: How does the system send SMS messages, and what determines which delivery method is used?

---

**SMS Routing**: The carrier decides which of two pathways a message takes. Messages to AT&T numbers go through the Bandwidth API, which confirms delivery. Messages to every other carrier go through email-to-SMS gateways, which don't. The carrier is looked up when the message is sent, and a message never falls back from one pathway to the other.

---

## Routing Detail

```mermaid
flowchart LR
    Send[Send Request] --> Lookup[Carrier Lookup]
    Lookup --> Check{AT&T?}
    Check -->|Yes| BW[Bandwidth API]
    Check -->|No| Gateway[Email Gateway]
    BW --> Receipt[Delivery Receipt]
    Gateway --> Sent[Sent - No Confirmation]
```

| Path | Carriers | Delivery Confirmation | Rate Limit |
|------|----------|----------------------|------------|
| Bandwidth API | AT&T only | Yes, via webhook | 100/min |
| Email gateway | All others | No | 500/min |

The `send_type` field sets the pathway. Each message uses exactly one, and never tries the other if it fails.

> [SmsService.php:36-80](https://github.com/example/repo/blob/main/src/SmsService.php#L36-L80): carrier detection and routing

> [SmsQueueProcessor.php:142](https://github.com/example/repo/blob/main/src/SmsQueueProcessor.php#L142): the rate limit for each pathway

## Delivery Confirmation

Bandwidth sends a delivery receipt to a webhook. The system updates the message's status within 30 seconds of the carrier confirming delivery.

Email gateways send no confirmation. These messages show "Sent" straight away, but nobody knows whether they arrived. A failed delivery only shows up if the gateway returns a bounce, and most gateways don't.

> [WebhookController.php:88-120](https://github.com/example/repo/blob/main/src/WebhookController.php#L88-L120): how receipts are processed

## Practical Effects

| Action | Effect |
|--------|--------|
| Send to an AT&T number | Delivery is tracked and the status is updated |
| Send to any other carrier | The status stays "Sent" whether or not the message arrived |
| A gateway returns a bounce | The status changes to "Failed" (this is rare) |
| The carrier lookup fails | The message is queued and retried with exponential backoff |
