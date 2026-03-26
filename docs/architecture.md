# Architecture

## Goals

Build an internal dashboard that monitors Facebook Page posts and answers:

- How many reactions, comments, and shares each post has
- How people feel about the post
- What they are saying in comments
- Whether the content quality is strong or weak across text, image, and video
- How behavior changes by team, poster, or content type over time

## Core Modules

### 1. Meta ingestion service

Responsibilities:

- fetch page posts from Meta Graph API
- fetch reactions summary, comments, and share counts
- refresh data every 5 minutes
- upsert changes into PostgreSQL
- track sync state and API errors

Recommended tables:

- `facebook_pages`
- `page_posts`
- `post_metrics_snapshots`
- `post_comments`
- `post_reaction_breakdown`
- `sync_jobs`

### 2. Analytics API

Responsibilities:

- serve dashboard totals
- list posts with filters and sorting
- return per-post reactions and comments
- expose AI-generated summary payloads
- manage editable dictionary entries
- trigger re-analysis after dictionary changes

Suggested endpoints:

- `GET /api/dashboard/summary`
- `GET /api/posts`
- `GET /api/posts/{id}`
- `GET /api/posts/{id}/comments`
- `GET /api/posts/{id}/analysis`
- `GET /api/dictionary`
- `POST /api/dictionary`
- `PATCH /api/dictionary/{id}`
- `DELETE /api/dictionary/{id}`

### 3. AI analysis pipeline

Responsibilities:

- normalize comment text
- apply dictionary replacements, synonyms, intent tags, and banned/important phrases
- generate sentiment, themes, and complaints/praise extraction
- score post quality for text, image, and video
- learn recurring patterns by poster/team/content type

Outputs:

- summary text
- structured labels
- confidence score
- feature vectors for future modeling

### 4. Dictionary management

The dictionary should be editable by users because your team has business-specific terms that generic NLP will miss.

Dictionary types:

- synonym mapping
- sentiment overrides
- phrase categories
- spam phrases
- brand/entity aliases
- campaign tags
- language normalization

Example:

- `uneheer taalagdsangui` -> negative sentiment
- `marketing team` -> source group tag
- `boost hiisen baina` -> promotion-related phrase

### 5. Behavior learning

This should not start as a vague "AI learns everything" feature. It should begin as explicit historical modeling with clear features.

Recommended first features:

- posting team
- post author
- time of day
- day of week
- media type
- campaign/category
- text length
- prior average sentiment for the same team
- dictionary tag frequencies

Recommended first outputs:

- expected reaction mix
- expected negative comment probability
- anomaly detection when a post performs far worse than usual

This directly supports your example:

- if marketing-team posts usually attract more negative reactions, the model can learn that baseline and flag stronger-than-usual negative response.

## Data Flow

1. Meta job pulls latest page posts and engagement data.
2. Raw data is stored in PostgreSQL.
3. A processing job normalizes text and applies dictionary rules.
4. AI analysis creates summary records and quality scores.
5. Dashboard reads precomputed analytics for fast response.
6. Dictionary edits trigger reprocessing for affected posts/comments.

## Refresh Model

- ingestion job every 5 minutes
- dashboard reads latest materialized or precomputed summary
- per-post detail page can request latest cached analysis
- heavy AI re-analysis should run asynchronously, not during page load

## Quality Scoring

To avoid subjective output, define quality as structured scores.

### Text quality

- clarity
- call-to-action strength
- readability
- sentiment risk
- relevance to campaign/category

### Image quality

- visual clarity
- branding presence
- text overlay density
- composition heuristic

### Video quality

- hook strength in early segment
- caption presence
- duration suitability
- frame/encoding health if available

## Security

- store Meta tokens in environment variables or secret storage
- admin-only dictionary editing
- audit log for dictionary changes
- role-based access if multiple internal teams use the dashboard

## Phase Plan

### Phase 1

- PostgreSQL schema
- Meta sync job
- dashboard with totals, posts list, and comments drilldown

### Phase 2

- AI summary generation per post
- text sentiment and topic extraction
- share count and reaction breakdown visualizations

### Phase 3

- editable dictionary UI and reprocessing flow
- historical behavior modeling by team/poster/content type

### Phase 4

- alerts for unusual negative performance
- recommendations on how to improve future posts
