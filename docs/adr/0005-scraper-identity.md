# ADR-0005: How the scraper presents itself (TLS fingerprint, SEC contact)

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`SCRAPE_IMPERSONATE`, `SEC_CONTACT`, `sec_enabled`)

## Context

**TLS fingerprint.** httpx negotiates TLS through OpenSSL, and that
ClientHello has been in anti-bot fingerprint databases since 2017. A host
behind Cloudflare Bot Management can refuse at the handshake, before it has
read any of our headers. accessnewswire.com does exactly that, with a flat 403.

**SEC EDGAR.** SEC's fair-access policy requires every caller to identify
itself with a contact address, and it is enforced: a User-Agent carrying a
repo URL instead of an email gets a 403, while the same request with an
address returns 200. <https://www.sec.gov/os/accessing-edgar-data>

## Decision

- `STOCKY_SCRAPE_IMPERSONATE` set to a curl_cffi target (`chrome`, `safari`,
  `firefox`, or a pinned version like `chrome131`) presents a real browser
  fingerprint. Empty, the default, keeps httpx. curl-cffi is a required install
  rather than an extra: it is a few MB, and an extra nobody installs is a
  fallback chain that stays broken.
- EDGAR is opt-in. Set `STOCKY_SEC_CONTACT` to an email you actually read and
  the source switches on; leave it unset and it is skipped. Scraping a
  regulator that asked to know who we are, without telling it, is not worth
  one extra source.

## Consequences

Never send EDGAR requests without the contact address, and never put a
placeholder or a URL in its place.
