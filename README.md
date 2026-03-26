# FB Comment AI

Analytics dashboard for Facebook Pages with:

- post-level reactions, comments, shares, and media quality data
- automatic refresh every 5 minutes
- AI summaries of how people react and what they write
- editable dictionary for domain-specific language and team-specific patterns
- PostgreSQL-backed storage for historical analysis and model features

## Proposed MVP

1. Connect one or more Facebook Pages through the Meta Graph API.
2. Sync posts, reactions, comments, and share counts into PostgreSQL every 5 minutes.
3. Show a dashboard with post cards, totals, and per-post drilldown.
4. Generate AI summaries for each post:
   - overall sentiment and reaction trend
   - what people praise or dislike
   - likely audience intent and recurring complaints
   - basic quality scoring for video, image, and text
5. Let admins edit a custom dictionary used during NLP preprocessing and reporting.
6. Learn team/poster-specific behavior patterns from historical performance.

## Architecture

- `docs/architecture.md`: system design and implementation phases
- `db/schema.sql`: PostgreSQL schema for the first version
- `.env.example`: required configuration

## Important Dependencies

The current workspace is empty and the server does not currently have the Python packages needed for the app installed.

At minimum, the build will need:

- a backend framework such as FastAPI or Flask
- a PostgreSQL driver
- a scheduler for 5-minute sync jobs
- a frontend app or server-rendered UI
- Meta Graph API credentials
- an AI model provider for summarization and classification

## What Is Needed From You

- Facebook Page access and Meta app credentials
- confirmation of the AI provider you want to use
- whether the dashboard is internal-only or multi-user with login/roles
- sample business rules for the editable dictionary
- definition of the "quality" score for video, image, and text

## Recommended Delivery Order

1. Data sync and PostgreSQL schema
2. Dashboard for totals and post drilldown
3. AI summaries and media/text quality scoring
4. Editable dictionary and retraining/reprocessing flow
5. Historical behavior learning by poster/team/content type
