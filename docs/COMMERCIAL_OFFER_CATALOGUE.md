# Commercial Offer Catalogue

**Status:** Implemented as an Owner-controlled internal catalogue; no storefront, channel, checkout or payment integration is active.  
**Wave mapping:** W5/W6/W8/W11.  
**Budget/external effects:** EUR 0; no external network or financial action.

## Offer lifecycle

1. A product version must have an immutable Founder release-readiness record.
2. Owner creates a new immutable offer revision with product type, title, description, ISO-style currency, positive integer minor-unit price, billing interval, fulfillment type/reference, terms and support policy references.
3. Owner separately approves the offer for channel configuration.
4. Resulting status is `APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED`.

Offer revisions are append-only; price, terms, fulfillment or product changes require a new revision. The catalogue does not publish, list, advertise, charge, fulfill, issue licenses, provision API access, renew subscriptions, refund, or contact customers.

## Product coverage

Software, SaaS, courses, licenses, APIs, plugins, datasets and specialist reports are represented. Billing intervals include one-time, monthly and annual; fulfillment types include download, license key, API entitlement, course access and report access. These are product metadata/contracts, not live payment or fulfillment capabilities.

## Required next integrations

A separately approved channel adapter, payment-provider verification, order state machine, idempotent fulfillment/entitlements, subscription lifecycle, customer support workflows and settlement reconciliation must be implemented and independently verified before any real sales are claimed.
