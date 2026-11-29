# WI Safe Web Fetch Adapter

The adapter retrieves individual public HTTPS documents from exact owner-approved hosts. It is deliberately not a search engine or crawler. It pins public DNS addresses, validates every redirect, limits bytes/time/redirects, accepts only text-oriented MIME types, sends no cookies or credentials, and records SHA-256 provenance. The caller must register the fetched body into KnowledgeStore, where it remains quarantined.

A search-provider adapter is a separate integration and is not included. No source hosts are approved by default. Paywall/login bypass, private network access and unrestricted crawling are prohibited.
