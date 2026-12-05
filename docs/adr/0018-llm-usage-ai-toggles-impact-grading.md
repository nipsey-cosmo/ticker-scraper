# ADR-0018: LLM usage, AI toggles and impact grading

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/ai_service.py` (`_key_rejected`, `_get_client`, `_REASONING_HEADROOM`, `_AUTH_FAILURES`, `_complete`), `backend/db/flags.py` (`DEFAULTS`), `frontend/src/services/configApi.ts` (`AppConfig`, `setConfig`, `describeChange`), `frontend/src/services/newsApi.ts` (`getArticleAiSummary`), `frontend/src/components/AiSettingsDialog.tsx` (`Row`, `AiSettingsDialog`), `frontend/src/components/ArticleDialog.tsx`, `frontend/src/components/ImpactTag.tsx`, `frontend/src/lib/format.ts` (`impactRank`, `byImpact`), tests in `backend/tests/test_llm_optional.py`, `backend/tests/test_events.py`, `frontend/src/components/AiSettingsDialog.test.tsx`, `frontend/src/components/AiSettingsToast.test.tsx`

## Context

The LLM does two jobs: impact grading during news scraping (ADR-0016) and
on-demand article summaries. Neither may be load-bearing: news scraping has to
run identically without a key. The model is a reasoning model,
`deepseek-v4-flash`, which thinks before it answers and is slow in wall-clock
time, not just in tokens. Every call spends API tokens.

## Decision

### Client limits (`_get_client`, `_REASONING_HEADROOM`)

- Generous timeout (180s). A 60-article event prompt spends ~7,000 reasoning
  tokens and takes ~57 seconds. The old 45s ceiling silently killed those
  calls, so whole refreshes came back unjudged with nothing but a timeout in the
  log. Every caller is a background job, so a generous ceiling costs latency
  nobody is waiting on.
- `max_tokens` caps the reasoning and the answer *together*, and how long the
  model thinks varies run to run: the same trivial prompt spent 32 reasoning
  tokens on one call and blew a 320-token cap on the next, coming back with
  `finish_reason='length'` and empty content. A real 80-article event prompt
  spent 6,716. So a caller's `max_tokens` is treated as its *content* budget,
  and `_REASONING_HEADROOM` (16000) is added on top for the thinking.
- The headroom is sized well above the worst case observed, because it is a
  ceiling, not a reservation: tokens that are not generated are not billed, so
  headroom costs nothing, while a cap that is too tight costs the whole reply.
- `_complete` logs an empty reply explicitly: it reads to every caller as "the
  AI is down", and the usual cause is the token budget, not the API.

### Bad keys (`_AUTH_FAILURES`, `_key_rejected`, `_complete`)

- `_AUTH_FAILURES` is 401 (expired, revoked, typo'd) and 403 (valid but not
  entitled). No amount of retrying helps either. 429 and 5xx are explicitly
  *not* included: those are worth trying again on the next refresh.
- The status is read off the exception rather than by catching openai's
  classes: the SDK renames them between majors, and every HTTP error it raises
  carries the status. A missing attribute just means "not an auth error".
- `_key_rejected` is tripped by the first 401/403 and is process-local on
  purpose: a restart is how you retry a key you have just fixed. Persisting it
  would leave a corrected key disabled with no obvious way back.

### Two toggles (`backend/db/flags.py`, `configApi.ts`, `AiSettingsDialog.tsx`)

- `llmScraping` (impact grading) and `aiSummaries`. Both default on
  (`DEFAULTS`), so an existing install that has a key keeps behaving the way it
  did before the flags existed.
- Event detection checks `key_usable`, not `available`: the summaries toggle
  must not reach detection.
- `AppConfig`: `llmScraping` / `aiSummaries` are what the user asked for; the
  two `*Available` fields are what is in effect once the key state is folded
  in. They diverge whenever there is no usable key ("wanted on, cannot run"),
  which is the case the UI has to explain rather than showing a dead switch.
- `setConfig` sends only the flag being changed, and the backend leaves the
  other alone. Sending both (`{ llmScraping: false, aiSummaries: true }`) would
  let a stale render clobber the other flag.
- `describeChange` takes the server's resulting config rather than the click,
  so the message describes what is true now. The "on but no key" wording exists
  because that combination otherwise looks like the switch did nothing.
  Switching scraping off says the news keeps coming, since that is the whole
  anxiety behind a toggle with "LLM" in its name on a news app.
- `AiSettingsDialog` copy says the scraping toggle is not load-bearing: news
  scraping runs identically with it off, minus the impact tiers. `Row` warns
  when a flag is on but cannot take effect; that is the difference between
  "this switch is broken" and "you need a key". A flag that is already off gets
  no key warning; only the row that is on carries it.
- A failed save says so instead of claiming the change landed, and the switch
  snaps back to the server's state. `AiSettingsToast.test.tsx` covers the glue
  between the separately tested pieces, which is where "a toggle that silently
  does nothing" would actually live.

### Summaries are on request (`ArticleDialog`, `getArticleAiSummary`)

Most articles have no stored description, barely 9%, because the majority
arrive as a Google News redirect with no summary behind it. So the dialog body
is whatever we actually hold, and the AI summary is an explicit button, not an
automatic fetch: it spends tokens, and spending them on every card a reader
happens to click is not a decision the dialog should make for them.
`getArticleAiSummary` is a POST for the same reason.

### Unjudged is not low (`ImpactTag`, `impactRank`, `byImpact`)

- With the LLM off, articles are stored identically but *ungraded* (null), not
  graded `low`. A later refresh with the LLM back on can still judge them; `low`
  would mean "we looked and found nothing".
- `ImpactTag` renders nothing for an unjudged article. Null is the absence of a
  verdict (the article predates the feature, or the judge could not be
  reached), and printing "LOW" would state a conclusion nobody reached. A judged
  `low` is a real answer and gets its pill. The word carries the tier; colour
  only reinforces it.
- `impactRank` ranks unjudged with `low`, not above it. An article the event
  layer never saw is not a claim that it matters; treating absence as
  significance would float every pre-feature article to the top.
- `byImpact` sorts per page, not across the whole river: re-sorting the
  accumulated list every time a page arrives would slide already-read stories
  out from under the reader's scroll position.

## Consequences

- Lowering the client timeout back toward 45s brings back silently unjudged
  refreshes.
- Removing `_REASONING_HEADROOM`, or treating `max_tokens` as the total, yields
  intermittent empty replies with `finish_reason='length'`.
- Adding 429 or 5xx to `_AUTH_FAILURES` disables the LLM for the life of the
  process on a transient error. Catching SDK exception classes breaks on the
  next openai major.
- Persisting `_key_rejected` strands a fixed key.
- Grading ungraded articles `low` when the LLM is off makes them
  indistinguishable from judged ones and stops later re-judging.
- Sorting `byImpact` across the whole river makes the list jump under the
  reader.
