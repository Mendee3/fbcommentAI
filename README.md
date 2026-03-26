# FB Comment AI

Internal Facebook Page analytics dashboard for `reactions`.

## Current Phase 1 scope

- dashboard homepage for totals and latest posts
- post drilldown for reactions, shares, comments, and AI summary slot
- editable dictionary API and UI
- PostgreSQL schema and bootstrap script
- Meta sync endpoint and 5-minute sync loop hook
- demo seed script for local verification before Meta credentials are added

## Project layout

- `app/`: Python web app, API routes, PostgreSQL access, Meta sync service
- `db/schema.sql`: PostgreSQL schema
- `static/`: dashboard frontend assets
- `scripts/bootstrap_db.py`: applies the schema
- `scripts/seed_demo.py`: inserts demo records
- `scripts/run_server.py`: starts the web app
- `scripts/run_sync_once.py`: runs one Meta sync cycle
- `scripts/run_sync_loop.py`: runs sync every 5 minutes by default
- `docs/architecture.md`: system design and next phases

## Configuration

Copy `.env.example` to `.env` and set at minimum:

- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `APP_HOST`
- `APP_PORT`

For live Facebook sync, also set:

- `META_PAGE_ID`
- `META_PAGE_ACCESS_TOKEN`

## Run

From `/opt/fbcommentAI`:

```bash
python3 scripts/bootstrap_db.py
python3 scripts/seed_demo.py
python3 scripts/run_server.py
```

Then open `http://reactions:8000` or whichever host and port you configure.

## Notes

- The backend is built with Python standard library plus the `psql` CLI to avoid blocking on package installation.
- AI text generation and media-quality scoring are represented in the schema and UI, but the actual model pipeline is the next implementation step.
- The Meta sync flow is implemented as a real integration point, but it cannot run until valid Meta credentials are added.

## Next implementation step

1. Add real PostgreSQL credentials in `.env`
2. Confirm Meta app and page token access
3. Connect the app to `reactions` through your chosen process manager or reverse proxy
4. Add the AI analysis pipeline and background job orchestration
