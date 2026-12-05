# ADR-0006: Configuration defaults and what must stay overridable

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`DB_DSN`, `DB_POOL_SIZE`, `DEEPSEEK_MODEL`); variable table in `backend/README.md`

## Context

The app must start with no configuration at all, but some values change under
us.

## Decision

- **DB_DSN** assumes a local Postgres with trust auth, which is what
  `scoop install postgresql` gives you; the Docker image overrides it.
- **DB_POOL_SIZE** (10) is enough for the API's request handlers plus the
  scraper's worker threads.
- **DEEPSEEK_MODEL is env-overridable** because DeepSeek retires aliases
  without warning: the `deepseek-chat` alias this used to hardcode went away on
  2026-07-24, and every summary silently started failing. Changing a model
  should not need a deploy.
- Units and meanings of every setting live in the `backend/README.md`
  configuration table, not in comments.

## Consequences

Do not hardcode a model name at a call site; read `settings.DEEPSEEK_MODEL`.
