# One container: Postgres 18, the API and the scheduler.
#   docker run -d --name stocky -p 127.0.0.1:5000:5000 -v stocky-data:/data stocky
# Set STOCKY_DB_DSN to use your own Postgres instead of the bundled one.

FROM python:3.12-slim-bookworm AS build

ENV POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1
RUN pip install --no-cache-dir poetry
WORKDIR /app
COPY poetry.lock pyproject.toml ./
RUN poetry install --no-root --only main && rm -rf /root/.cache


FROM python:3.12-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates postgresql-common \
 && /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y \
 && mkdir -p /etc/postgresql-common/createcluster.d \
 && echo "create_main_cluster = false" > /etc/postgresql-common/createcluster.d/no-main.conf \
 && apt-get install -y --no-install-recommends postgresql-18 \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 stocky \
 && mkdir -p /data /run/postgresql \
 && chown stocky:stocky /data /run/postgresql

ENV PATH="/app/.venv/bin:/usr/lib/postgresql/18/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PGDATA=/data/postgres \
    STOCKY_HOST=0.0.0.0 \
    STOCKY_PORT=5000

WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY --chown=stocky:stocky . .
RUN chmod +x docker-entrypoint.sh

USER stocky
VOLUME /data
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"STOCKY_PORT\"]}/health', timeout=8)"

ENTRYPOINT ["/app/docker-entrypoint.sh"]
