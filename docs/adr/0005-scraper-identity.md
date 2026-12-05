# ADR-0005: How the scraper presents itself (TLS fingerprint, SEC contact)

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`SCRAPE_IMPERSONATE`, `SEC_CONTACT`, `sec_enabled`), `backend/services/http_client.py` (`_FINGERPRINTS`, `_on_throttle`, `_Impersonator`), `backend/tests/test_http_client.py` (`TestTransportSelection.test_sessions_are_per_thread`)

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

### Browser header sets (`backend/services/http_client.py` `_FINGERPRINTS`)

Without impersonation the scraper still sends browser headers, drawn from
`_FINGERPRINTS`: real, current header sets (currently Chrome 140 on Windows
and Chrome 139 on macOS, each with matching `sec-ch-ua`,
`sec-ch-ua-platform` and `Accept-Language`). A mismatched trio (Chrome UA +
Firefox Accept + no `sec-ch-ua`) is a stronger bot signal than an old UA, so
each set is kept internally consistent.

When a host throttles us, `_on_throttle` rotates to another fingerprint: a
host that dislikes us may dislike this fingerprint, so try another.

### One curl_cffi session per thread (`_Impersonator`)

`Scraper` is shared across the price and news thread pools, and a libcurl
handle is not safe to drive from two threads at once, so `_Impersonator`
keeps its session in a `threading.local`.
`test_sessions_are_per_thread` holds three workers on a barrier, not just
three tasks: a pool will happily serve all three from one worker, and then the
test passes whatever the code does.

## Consequences

Never send EDGAR requests without the contact address, and never put a
placeholder or a URL in its place.

- Editing one header in a `_FINGERPRINTS` entry (bumping the UA version
  alone, or dropping `sec-ch-ua`) makes the set inconsistent and more
  detectable, not less. Update the whole set together from a real browser.
- Sharing one curl_cffi session across threads breaks under the price and
  news pools. Removing the barrier from `test_sessions_are_per_thread` makes
  the test pass even when sessions are shared.
