from typing import Any, Optional

from app.db import db


class Repository:
    def bootstrap(self) -> str:
        return db.bootstrap()

    def healthcheck(self) -> dict[str, Any]:
        return db.healthcheck()

    def dashboard_summary(self) -> dict[str, Any]:
        sql = """
        SELECT json_build_object(
            'total_posts', COALESCE((SELECT COUNT(*) FROM page_posts), 0),
            'total_comments', COALESCE((SELECT COUNT(*) FROM post_comments), 0),
            'tracked_pages', COALESCE((SELECT COUNT(*) FROM facebook_pages WHERE is_active), 0),
            'latest_snapshot_at', (SELECT MAX(captured_at) FROM post_metrics_snapshots),
            'total_reactions', COALESCE((
                SELECT SUM(total_reactions)
                FROM (
                    SELECT DISTINCT ON (post_id) total_reactions
                    FROM post_metrics_snapshots
                    ORDER BY post_id, captured_at DESC
                ) latest
            ), 0),
            'total_shares', COALESCE((
                SELECT SUM(share_count)
                FROM (
                    SELECT DISTINCT ON (post_id) share_count
                    FROM post_metrics_snapshots
                    ORDER BY post_id, captured_at DESC
                ) latest
            ), 0)
        );
        """
        data = db.json(sql)
        return data or {
            "total_posts": 0,
            "total_comments": 0,
            "tracked_pages": 0,
            "latest_snapshot_at": None,
            "total_reactions": 0,
            "total_shares": 0,
        }

    def list_posts(self, limit: int = 50) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 200))
        sql = f"""
        SELECT COALESCE(json_agg(row_to_json(t)), '[]'::json)
        FROM (
            SELECT
                p.id,
                p.post_facebook_id,
                p.source_team,
                p.source_author,
                p.message_text,
                p.media_type,
                p.media_url,
                p.permalink_url,
                p.published_at,
                s.total_reactions,
                s.like_count,
                s.love_count,
                s.wow_count,
                s.haha_count,
                s.sad_count,
                s.angry_count,
                s.care_count,
                s.comment_count,
                s.share_count,
                a.summary_text,
                a.overall_sentiment,
                a.text_quality_score,
                a.image_quality_score,
                a.video_quality_score
            FROM page_posts p
            LEFT JOIN LATERAL (
                SELECT *
                FROM post_metrics_snapshots ms
                WHERE ms.post_id = p.id
                ORDER BY ms.captured_at DESC
                LIMIT 1
            ) s ON TRUE
            LEFT JOIN LATERAL (
                SELECT *
                FROM ai_post_analysis apa
                WHERE apa.post_id = p.id
                ORDER BY apa.created_at DESC
                LIMIT 1
            ) a ON TRUE
            ORDER BY p.published_at DESC NULLS LAST, p.id DESC
            LIMIT {safe_limit}
        ) t;
        """
        return db.json_array(sql)

    def get_post(self, post_id: int) -> Optional[dict[str, Any]]:
        sql = f"""
        SELECT row_to_json(t)
        FROM (
            SELECT
                p.id,
                p.post_facebook_id,
                p.source_team,
                p.source_author,
                p.message_text,
                p.media_type,
                p.media_url,
                p.permalink_url,
                p.published_at,
                s.total_reactions,
                s.like_count,
                s.love_count,
                s.wow_count,
                s.haha_count,
                s.sad_count,
                s.angry_count,
                s.care_count,
                s.comment_count,
                s.share_count
            FROM page_posts p
            LEFT JOIN LATERAL (
                SELECT *
                FROM post_metrics_snapshots ms
                WHERE ms.post_id = p.id
                ORDER BY ms.captured_at DESC
                LIMIT 1
            ) s ON TRUE
            WHERE p.id = {int(post_id)}
        ) t;
        """
        return db.json(sql)

    def get_comments(self, post_id: int, limit: int = 200) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 500))
        sql = f"""
        SELECT COALESCE(json_agg(row_to_json(t)), '[]'::json)
        FROM (
            SELECT
                id,
                comment_facebook_id,
                parent_comment_facebook_id,
                author_name,
                author_facebook_id,
                message_text,
                like_count,
                is_hidden,
                commented_at
            FROM post_comments
            WHERE post_id = {int(post_id)}
            ORDER BY commented_at DESC NULLS LAST, id DESC
            LIMIT {safe_limit}
        ) t;
        """
        return db.json_array(sql)

    def get_analysis(self, post_id: int) -> Optional[dict[str, Any]]:
        sql = f"""
        SELECT row_to_json(t)
        FROM (
            SELECT
                id,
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
                confidence_score,
                created_at
            FROM ai_post_analysis
            WHERE post_id = {int(post_id)}
            ORDER BY created_at DESC
            LIMIT 1
        ) t;
        """
        return db.json(sql)

    def list_dictionary(self) -> list[dict[str, Any]]:
        sql = """
        SELECT COALESCE(json_agg(row_to_json(t)), '[]'::json)
        FROM (
            SELECT
                id,
                entry_type,
                source_phrase,
                normalized_value,
                sentiment_override,
                category_tag,
                weight,
                is_active,
                created_by,
                updated_by,
                created_at,
                updated_at
            FROM dictionary_entries
            ORDER BY updated_at DESC, id DESC
        ) t;
        """
        return db.json_array(sql)

    def create_dictionary_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        entry_type = self._quote(payload.get("entry_type", "custom"))
        source_phrase = self._quote(payload.get("source_phrase", ""))
        normalized_value = self._nullable(payload.get("normalized_value"))
        sentiment_override = self._nullable(payload.get("sentiment_override"))
        category_tag = self._nullable(payload.get("category_tag"))
        created_by = self._nullable(payload.get("created_by"))
        weight = self._numeric_or_null(payload.get("weight"))
        sql = f"""
        INSERT INTO dictionary_entries (
            entry_type,
            source_phrase,
            normalized_value,
            sentiment_override,
            category_tag,
            weight,
            created_by,
            updated_by
        ) VALUES (
            '{entry_type}',
            '{source_phrase}',
            {normalized_value},
            {sentiment_override},
            {category_tag},
            {weight},
            {created_by},
            {created_by}
        )
        RETURNING row_to_json(dictionary_entries);
        """
        return db.json(sql) or {}

    def update_dictionary_entry(self, entry_id: int, payload: dict[str, Any]) -> Optional[dict[str, Any]]:
        fields: list[str] = []
        mapping = {
            "entry_type": "TEXT",
            "source_phrase": "TEXT",
            "normalized_value": "NULLABLE",
            "sentiment_override": "NULLABLE",
            "category_tag": "NULLABLE",
            "weight": "NUMERIC",
            "is_active": "BOOLEAN",
            "updated_by": "NULLABLE",
        }
        for key, kind in mapping.items():
            if key not in payload:
                continue
            value = payload[key]
            if kind == "TEXT":
                fields.append(f"{key} = '{self._quote(value)}'")
            elif kind == "NULLABLE":
                fields.append(f"{key} = {self._nullable(value)}")
            elif kind == "NUMERIC":
                fields.append(f"{key} = {self._numeric_or_null(value)}")
            elif kind == "BOOLEAN":
                fields.append(f"{key} = {'TRUE' if value else 'FALSE'}")
        if not fields:
            return None
        fields.append("updated_at = NOW()")
        sql = f"""
        UPDATE dictionary_entries
        SET {', '.join(fields)}
        WHERE id = {int(entry_id)}
        RETURNING row_to_json(dictionary_entries);
        """
        return db.json(sql)

    def delete_dictionary_entry(self, entry_id: int) -> bool:
        sql = f"DELETE FROM dictionary_entries WHERE id = {int(entry_id)};"
        db.scalar(sql)
        return True

    def _quote(self, value: Any) -> str:
        return str(value).replace("'", "''")

    def _nullable(self, value: Any) -> str:
        if value in (None, ""):
            return "NULL"
        return f"'{self._quote(value)}'"

    def _numeric_or_null(self, value: Any) -> str:
        if value in (None, ""):
            return "NULL"
        return str(float(value))


repository = Repository()
