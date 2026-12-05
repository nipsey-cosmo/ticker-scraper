# ADR-0004: Heavy ML is opt-in; the semantic dedup threshold is deliberately high

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`SENTIMENT_BACKEND`, `EMBED_MODEL`, `EMBED_SIMILARITY`), `backend/pyproject.toml` extras

## Context

FinBERT and sentence-transformers both pull in torch (about 2.5 GB). Most
installs should not pay that.

## Decision

- **Sentiment:** `vader` (finance-tuned VADER, no torch, instant) is the
  default. `finbert` (ProsusAI/finbert) needs `poetry install --extras finbert`
  and is much heavier.
- **Semantic dedup:** a third dedup pass catches rewrites that share a story
  but not a vocabulary ("Nvidia beats on Q3 revenue" / "Chipmaker tops
  estimates"). It needs an embedding model, so it is an opt-in extra
  (`--extras semantic`). An empty `EMBED_MODEL` is both the default and the off
  switch: the two lexical passes carry on unchanged. A good small model once the
  extra is installed is `sentence-transformers/all-MiniLM-L6-v2`.
- **Threshold 0.82, deliberately high.** The original build died of
  over-broad matching, and a semantic test is much easier to make over-broad
  than a lexical one. At 0.7, two unrelated earnings stories about the same
  company look alike, because they *are* alike in every way except the fact
  they report.

## Consequences

Lowering `EMBED_SIMILARITY` to "catch more duplicates" merges distinct
stories. Tune it only against real same-company earnings pairs.
