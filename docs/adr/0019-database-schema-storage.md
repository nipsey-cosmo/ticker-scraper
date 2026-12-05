# ADR-0019: Database schema and storage

- Status: accepted
- Date: 2026-12-05
- Code: `backend/db/connection.py` (`_SCHEMA_LOCK_ID`, `_ALTERS`, `_TRIGGERS`, `create_tables`), `backend/db/news.py` (`_INSERT_CHUNK`, `insert_news_many`, `_SORTS`, `get_news`, `get_news_by_id`), `backend/db/sentiment.py` (`aggregate_day`), `backend/import_sqlite.py` (`TABLES`), `frontend/src/types/stock.ts` (`id`), tests in `backend/tests/test_events.py`

## Context

Storage moved from SQLite to Postgres (18). Several SQLite habits do not carry
over: LIKE case-insensitivity (ADR-0015), adding booleans, and the cost of a
statement, which is now a network round trip. The API and the scheduler both
start up and create the schema. This is a single-user local tool (ADR-0002).

## Decision

### Schema creation and migrations (`create_tables`, `_SCHEMA_LOCK_ID`, `_ALTERS`, `_TRIGGERS`)

- `create_tables()` runs under an advisory lock, `_SCHEMA_LOCK_ID`. The value
  is arbitrary but fixed: the API and the scheduler both run `create_tables()`
  on start, and concurrent `CREATE TABLE IF NOT EXISTS` can collide in the
  catalogue.
- There is no migration framework; adding one for a single-user local tool
  would be more machinery than the problem deserves. What the problem does need
  is a home: `CREATE TABLE IF NOT EXISTS` leaves an existing table alone, so a
  column added to `_SCHEMA` never reaches a database that already has the
  table. The app then runs on the old shape while the tests, which build from
  scratch, pass happily.
- So every column added after a table first shipped also gets a line in
  `_ALTERS`. `ADD COLUMN IF NOT EXISTS` is idempotent, runs under the same
  advisory lock, and costs a catalogue lookup per start.
- `_TRIGGERS` uses `CREATE OR REPLACE TRIGGER`, which needs PG 14+. The schema
  already requires 18 for `uuidv7()`, and it saves a DROP/CREATE dance to stay
  idempotent.

### Ids are UUIDv7

- Ids are UUIDv7: time-ordered, so they sort chronologically as well as
  uniquely. `DESC` on id puts the last-written first
  (`TestEventsApi.test_orders_newest_first_and_breaks_ties_on_id`).
- `backend/import_sqlite.py` `TABLES` deliberately leaves `id` out everywhere.
  The old ids were 32-bit integers, so there is nothing to carry over; every
  row gets a fresh id from the column default. Nothing outside the database
  holds a news id (the frontend only keeps them for the lifetime of a page), so
  renumbering costs nothing. `TABLES` is in schema order; children have no FKs,
  so order only affects output.

### Batched news inserts (`insert_news_many`, `_INSERT_CHUNK`)

- Multi-row INSERTs rather than one statement per article: each statement is a
  network round trip now, and a backfill stores hundreds at a time.
  `ON CONFLICT DO NOTHING` covers duplicates *within* a batch too, which the old
  row-at-a-time loop leaned on the unique index for.
- Chunked at `_INSERT_CHUNK` (500) rows, because the wire protocol caps a
  statement at 65535 bind parameters. At 16 columns per row that is 4095 rows,
  which a month-long backfill of a heavily covered ticker could plausibly reach.

### Paging order (`_SORTS`)

Every ordering ends with `publish_time DESC, id DESC`. That tail is what makes
offset paging safe: without a total order Postgres may return ties in any order
between two queries, so page 2 could repeat or skip rows page 1 already showed.
Sorting by sentiment alone puts thousands of articles on identical scores,
exactly the case where that breaks.

### Coverage ranking (`get_news`, `get_news_by_id`)

"Most news articles" is a property of the stock, not the article, so it ranks
by how much coverage the article's ticker has in the same window. `coverage`
needs a per-ticker count over the *filtered* set, so the window is computed
after the WHERE rather than over the whole table.

### Postgres SQL (`aggregate_day`)

`COUNT(*) FILTER (...)`, not `SUM(<boolean>)`: SQLite let you add booleans as
1/0, Postgres does not.

## Consequences

- Adding a column to `_SCHEMA` without an `_ALTERS` line: existing databases
  never get it, and tests still pass. `_ALTERS` is append-only and never
  reordered; it is a migration list wearing a smaller hat. Reach for a real
  framework the day one of these needs a data backfill rather than a default.
- Removing the advisory lock lets the API and scheduler race on first start.
- Raising `_INSERT_CHUNK` past 65535 / column count (4095 at 16 columns) makes
  large backfills fail; adding columns lowers that ceiling.
- Dropping the `publish_time DESC, id DESC` tail from any sort makes pages
  repeat or skip rows.
- Replacing UUIDv7 with random UUIDs breaks the id tie-break's chronological
  meaning.
