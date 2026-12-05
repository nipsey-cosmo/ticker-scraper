"""Background scheduler. Run alongside the API: `python scheduler.py`.

Deliberately separate from the API process so a long scrape can never block a
request, and so restarting the API doesn't interrupt a refresh.
"""
from __future__ import annotations

import threading

from apscheduler.schedulers.blocking import BlockingScheduler

import db
import jobs
import settings
from services import stream

scheduler = BlockingScheduler(timezone="UTC")

scheduler.add_job(
    jobs.refresh_quotes, "interval",
    minutes=settings.QUOTE_REFRESH_MINUTES, id="quotes",
    max_instances=1, coalesce=True,
)

scheduler.add_job(
    jobs.refresh_prices, "interval",
    minutes=settings.PRICE_REFRESH_OPEN_MINUTES, id="prices",
    max_instances=1, coalesce=True,
)

# WORKAROUND: see ADR-0003
scheduler.add_job(
    jobs.refresh_intraday, "interval",
    minutes=settings.PRICE_REFRESH_OPEN_MINUTES, id="intraday",
    max_instances=1, coalesce=True,
)

scheduler.add_job(
    jobs.refresh_news, "interval",
    minutes=settings.NEWS_REFRESH_MINUTES, id="news",
    max_instances=1, coalesce=True,
)

scheduler.add_job(
    jobs.refresh_news_fast, "interval",
    minutes=settings.NEWS_FAST_MINUTES, id="news_fast",
    max_instances=1, coalesce=True,
)

scheduler.add_job(jobs.aggregate_sentiment, "cron", hour=22, minute=0, id="sentiment")
scheduler.add_job(jobs.prune, "cron", hour=3, minute=30, id="prune")
scheduler.add_job(jobs.refresh_earnings, "cron", hour=9, minute=0, id="earnings")

scheduler.add_job(
    jobs.refresh_social, "interval",
    minutes=settings.NEWS_REFRESH_MINUTES, id="social",
    max_instances=1, coalesce=True,
)


def main() -> None:
    db.create_tables()
    print(f"[scheduler] live quotes from the Yahoo stream, flushed every "
          f"{stream.FLUSH_SECONDS}s; batch quotes every "
          f"{settings.QUOTE_REFRESH_MINUTES}m while a market is open (stale ones "
          f"re-checked every {settings.PRICE_REFRESH_OPEN_MINUTES}m), "
          f"full price pass every {settings.PRICE_REFRESH_MINUTES}m, "
          f"news every {settings.NEWS_REFRESH_MINUTES}m "
          f"(filings every {settings.NEWS_FAST_MINUTES}m)")

    jobs.catch_up()
    jobs.refresh_prices()
    jobs.refresh_intraday()
    jobs.refresh_news()
    jobs.aggregate_sentiment()
    jobs.refresh_earnings()
    jobs.refresh_social()

    # WORKAROUND: see ADR-0003
    threading.Thread(target=stream.run, name="stream", daemon=True).start()

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("[scheduler] stopped")
        scheduler.shutdown(wait=False)


if __name__ == "__main__":
    main()
