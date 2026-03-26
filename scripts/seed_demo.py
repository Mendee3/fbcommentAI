from app.db import db


if __name__ == "__main__":
    page_id = int(
        db.scalar(
            """
            INSERT INTO facebook_pages (page_facebook_id, name, page_url)
            VALUES ('demo-page', 'Demo Page', 'http://reactions')
            ON CONFLICT (page_facebook_id)
            DO UPDATE SET name = EXCLUDED.name, updated_at = NOW()
            RETURNING id;
            """
        )
    )
    post_id = int(
        db.scalar(
            f"""
            INSERT INTO page_posts (
                facebook_page_id,
                post_facebook_id,
                source_team,
                source_author,
                message_text,
                media_type,
                media_url,
                permalink_url,
                published_at
            ) VALUES (
                {page_id},
                'demo-post-1',
                'Marketing',
                'Internal Team',
                'Spring campaign launch video with audience feedback.',
                'video',
                'https://example.com/demo-video.jpg',
                'https://facebook.example/posts/demo-post-1',
                NOW() - INTERVAL '2 hours'
            )
            ON CONFLICT (post_facebook_id)
            DO UPDATE SET
                message_text = EXCLUDED.message_text,
                source_team = EXCLUDED.source_team,
                source_author = EXCLUDED.source_author,
                updated_at = NOW()
            RETURNING id;
            """
        )
    )

    db.scalar(
        f"""
        INSERT INTO post_metrics_snapshots (
            post_id,
            total_reactions,
            like_count,
            love_count,
            wow_count,
            haha_count,
            sad_count,
            angry_count,
            care_count,
            comment_count,
            share_count
        ) VALUES (
            {post_id},
            186,
            72,
            34,
            9,
            11,
            18,
            27,
            15,
            43,
            22
        );
        """
    )

    db.scalar(
        f"""
        INSERT INTO post_comments (
            post_id,
            comment_facebook_id,
            author_name,
            author_facebook_id,
            message_text,
            like_count,
            commented_at
        ) VALUES
            ({post_id}, 'demo-comment-1', 'User One', 'u1', 'The video quality is good, but the message feels too pushy.', 4, NOW() - INTERVAL '90 minutes'),
            ({post_id}, 'demo-comment-2', 'User Two', 'u2', 'I like the visuals. The caption needs to be clearer.', 2, NOW() - INTERVAL '75 minutes'),
            ({post_id}, 'demo-comment-3', 'User Three', 'u3', 'Not convinced by this offer.', 1, NOW() - INTERVAL '55 minutes')
        ON CONFLICT (comment_facebook_id)
        DO UPDATE SET
            message_text = EXCLUDED.message_text,
            like_count = EXCLUDED.like_count,
            updated_at = NOW();
        """
    )

    db.scalar(
        f"""
        INSERT INTO ai_post_analysis (
            post_id,
            analysis_version,
            summary_text,
            overall_sentiment,
            dominant_reaction,
            praise_topics,
            complaint_topics,
            audience_intents,
            text_quality_score,
            image_quality_score,
            video_quality_score,
            confidence_score
        ) VALUES (
            {post_id},
            'demo-v1',
            'Audience reaction is mixed. Visual quality is praised, while multiple comments say the promotional message feels too aggressive or unclear.',
            'mixed',
            'like',
            '["visual quality", "branding"]'::jsonb,
            '["pushy message", "unclear caption"]'::jsonb,
            '["wants more detail", "evaluating offer"]'::jsonb,
            61.5,
            78.0,
            80.0,
            72.0
        );
        """
    )

    db.scalar(
        """
        INSERT INTO dictionary_entries (
            entry_type,
            source_phrase,
            normalized_value,
            sentiment_override,
            category_tag,
            created_by,
            updated_by
        ) VALUES
            ('sentiment_override', 'pushy', 'aggressive message', 'negative', 'message-tone', 'demo', 'demo'),
            ('synonym', 'caption', 'post text', NULL, 'copy', 'demo', 'demo')
        ON CONFLICT DO NOTHING;
        """
    )

    print("Demo data inserted.")
