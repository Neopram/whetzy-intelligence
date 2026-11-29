# WI Feed Monitoring Adapter

RSS 2.0 and Atom feeds provide a low-cost, public-source monitoring path without an API key. This parser is intentionally not a crawler: the feed URL must be retrieved through SafeWebFetcher from an exact Owner-approved host. Every discovered item URL must separately pass the same approved-host checks before retrieval.

The parser caps bytes and items, rejects DTD/entity declarations and emits metadata only. It does not auto-fetch feed item links, classify truth, update institutional memory or bypass the review/quarantine pipeline. No feeds are configured or activated by default.
