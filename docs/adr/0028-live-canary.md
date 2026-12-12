# ADR-0028: A nightly live canary

- Status: accepted
- Date: 2026-12-05
- Code: `scripts/canary.py` (`news_drift`, `price_drift`, `host_drift`, `set_aside`,
  `record_fresh`),
  `.github/workflows/canary.yml`, `backend/tests/test_canary.py`

## Context

The gate is offline by design. The golden cases replay responses recorded on
2026-12-05, so they stay green forever after a site renames a table, drops a
field or starts refusing the scraper. Something has to ask the real sources,
and it has to be something other than the gate, which must stay deterministic.

## Decision

`scripts/canary.py` makes one pass a night over the live sources and fails
when one has changed. It runs three checks:

- the `pytest -m live` tests, unchanged;
- a fresh recording of each golden case, written to a temporary folder and
  compared with the committed `expected.json` by shape, never by content;
- agreement between the price sources for each case.

### It runs on a GitHub Actions schedule, not on a laptop

- Actions is free for a public repository, runs whether or not a laptop is
  awake, and can open an issue with the built-in token.
- The cost is a datacentre address, which a source may refuse when it would
  answer a residential one. `host_drift` exists for that: the report names the
  host and its HTTP status, so a block reads differently from a parser break.
  The status comes from the client's per-host `last_status` (ADR-0007), since
  the client returns nothing once it gives up on a refusal.
- The script takes nothing from Actions. If a source turns out to block
  Actions permanently, the same command can run from a local schedule instead.
- GitHub only runs a schedule from the default branch, and pauses it after 60
  days without repository activity.

### Hosts that refuse Actions are listed, not failed (`--may-refuse`)

`www.themarketreporter.co.uk` answered 403 to all of the first six nightly
runs, and `www.globenewswire.com` to the first five, while both answered a
residential address normally on 2026-12-12. A canary that is red every night
for a reason nobody can fix hides the night a source really breaks.

The workflow names both with `--may-refuse`. An HTTP 403 from a named host goes
under "Refused this machine, so not checked" in the report and does not fail
the run. Anything else from that host is judged as usual, and so is a 403 from
any other host. For The Market Reporter that includes a page that no longer
parses, because the sitemap live test reads each feed on its own.
GlobeNewswire has no such check: the wires live test reads the three feeds
merged, so only its HTTP answer is watched. The
list is in the workflow, not the script, because it describes the machine and
not the source: run by hand, the script fails on any refusal.

### Thresholds are loose on purpose

A precise live assertion is a flaky one, and a canary that cries wolf gets
muted. News volume swings with the day of the week, so the comparison asks
only whether a source has collapsed:

- article count between a tenth of the recorded count and five times it plus
  25. A source that recorded fewer than ten articles has a floor of zero for
  that case, and is reported only when it is empty for every case;
- `title`, `url`, `published_at`, `source_domain` and `source_type` filled on
  every article, as `test_golden.py` requires of the recording;
- any other field the recording fills on 90% of a source's articles still
  filled on half of them;
- prices within 1% of each other. The offline test holds the recording to
  0.5%; live quotes are fetched seconds apart and one may be an extended-hours
  print.

### It is polite

- One run a night at 03:17 UTC, when both London and New York are closed.
- No retry or re-run on failure, beyond what `services/http_client.py`
  already does per request.
- A run asks each per-ticker source up to three times: once in its live test
  and once in each of the two cases. That is the same traffic as
  `pytest -m live` followed by `golden.py record`.
- The SEC source is left out. It needs a contact address, and the canary
  forces `STOCKY_SEC_CONTACT` empty so that no address is ever sent from CI.

### A failure becomes one issue

The workflow opens an issue labelled `canary` whose body is the report: which
source, in which check, and what changed. While that issue is open, later
failures are added as comments, and the first green run closes it.

## Consequences

- On a night when a `--may-refuse` host refuses, nothing checks that source.
  If it changes shape meanwhile, the canary does not see it; run
  `scripts/canary.py` from a residential address to cover it.
- Adding a host to `--may-refuse` gives up its check in CI. Do it only after
  seeing the same host answer from somewhere else.
- The canary never writes `backend/tests/golden/`; `record_fresh` refuses a
  folder inside it. Updating the recordings stays a deliberate
  `golden.py record` by a person who has read the issue.
- Tightening a threshold to catch subtler drift will produce false alarms on
  weekends and earnings nights. Measure a few weeks of reports first.
- Adding a golden case adds a pass over every source each night.
- If SEC coverage is wanted, the contact address must come from a repository
  secret, never from the workflow file.
