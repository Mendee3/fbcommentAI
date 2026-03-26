CREATE TABLE IF NOT EXISTS facebook_pages (
    id BIGSERIAL PRIMARY KEY,
    page_facebook_id TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    page_url TEXT,
    access_token_ref TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS page_posts (
    id BIGSERIAL PRIMARY KEY,
    facebook_page_id BIGINT NOT NULL REFERENCES facebook_pages(id) ON DELETE CASCADE,
    post_facebook_id TEXT NOT NULL UNIQUE,
    source_team TEXT,
    source_author TEXT,
    message_text TEXT,
    media_type TEXT,
    media_url TEXT,
    permalink_url TEXT,
    published_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS post_metrics_snapshots (
    id BIGSERIAL PRIMARY KEY,
    post_id BIGINT NOT NULL REFERENCES page_posts(id) ON DELETE CASCADE,
    captured_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    total_reactions INTEGER NOT NULL DEFAULT 0,
    like_count INTEGER NOT NULL DEFAULT 0,
    love_count INTEGER NOT NULL DEFAULT 0,
    wow_count INTEGER NOT NULL DEFAULT 0,
    haha_count INTEGER NOT NULL DEFAULT 0,
    sad_count INTEGER NOT NULL DEFAULT 0,
    angry_count INTEGER NOT NULL DEFAULT 0,
    care_count INTEGER NOT NULL DEFAULT 0,
    comment_count INTEGER NOT NULL DEFAULT 0,
    share_count INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_post_metrics_post_captured
    ON post_metrics_snapshots (post_id, captured_at DESC);

CREATE TABLE IF NOT EXISTS post_comments (
    id BIGSERIAL PRIMARY KEY,
    post_id BIGINT NOT NULL REFERENCES page_posts(id) ON DELETE CASCADE,
    comment_facebook_id TEXT NOT NULL UNIQUE,
    parent_comment_facebook_id TEXT,
    author_name TEXT,
    author_facebook_id TEXT,
    message_text TEXT,
    like_count INTEGER NOT NULL DEFAULT 0,
    is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
    commented_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_post_comments_post_id
    ON post_comments (post_id);

CREATE TABLE IF NOT EXISTS ai_post_analysis (
    id BIGSERIAL PRIMARY KEY,
    post_id BIGINT NOT NULL REFERENCES page_posts(id) ON DELETE CASCADE,
    analysis_version TEXT NOT NULL,
    summary_text TEXT,
    overall_sentiment TEXT,
    dominant_reaction TEXT,
    praise_topics JSONB NOT NULL DEFAULT '[]'::jsonb,
    complaint_topics JSONB NOT NULL DEFAULT '[]'::jsonb,
    audience_intents JSONB NOT NULL DEFAULT '[]'::jsonb,
    text_quality_score NUMERIC(5,2),
    image_quality_score NUMERIC(5,2),
    video_quality_score NUMERIC(5,2),
    confidence_score NUMERIC(5,2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_post_analysis_post_id
    ON ai_post_analysis (post_id, created_at DESC);

CREATE TABLE IF NOT EXISTS dictionary_entries (
    id BIGSERIAL PRIMARY KEY,
    entry_type TEXT NOT NULL,
    source_phrase TEXT NOT NULL,
    normalized_value TEXT,
    sentiment_override TEXT,
    category_tag TEXT,
    weight NUMERIC(8,4),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by TEXT,
    updated_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_dictionary_entries_type_active
    ON dictionary_entries (entry_type, is_active);

CREATE TABLE IF NOT EXISTS sync_jobs (
    id BIGSERIAL PRIMARY KEY,
    job_name TEXT NOT NULL,
    target_page_id BIGINT REFERENCES facebook_pages(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    rows_processed INTEGER NOT NULL DEFAULT 0,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS poster_behavior_profiles (
    id BIGSERIAL PRIMARY KEY,
    source_team TEXT,
    source_author TEXT,
    media_type TEXT,
    sample_size INTEGER NOT NULL DEFAULT 0,
    expected_negative_ratio NUMERIC(8,4),
    expected_positive_ratio NUMERIC(8,4),
    expected_comment_rate NUMERIC(8,4),
    expected_share_rate NUMERIC(8,4),
    last_retrained_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_team, source_author, media_type)
);
