import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from app.config import settings
from app.db import db


GRAPH_API_BASE = "https://graph.facebook.com/v20.0"
REACTION_TYPES = ["LIKE", "LOVE", "WOW", "HAHA", "SAD", "ANGRY", "CARE"]


class MetaSyncError(RuntimeError):
    pass


class MetaSyncService:
    def __init__(self) -> None:
        self.page_id = settings.meta_page_id
        self.token = settings.meta_page_access_token

    def enabled(self) -> bool:
        return bool(self.page_id and self.token)

    def sync(self) -> dict[str, Any]:
        if not self.enabled():
            raise MetaSyncError("META_PAGE_ID and META_PAGE_ACCESS_TOKEN are required for sync")
        page = self.fetch_page()
        page_row_id = self.ensure_page(page)
        posts = self.fetch_posts()
        processed = 0
        for post in posts:
            post_id = self.upsert_post(page_row_id, post)
            breakdown = self.fetch_reaction_breakdown(post["id"])
            self.insert_metrics_snapshot(post_id, post, breakdown)
            self.upsert_comments(post_id, post.get("comments", {}).get("data", []))
            processed += 1
        return {
            "page": page.get("name"),
            "page_id": self.page_id,
            "processed_posts": processed,
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }

    def fetch_page(self) -> dict[str, Any]:
        return self._get(f"/{self.page_id}", {"fields": "id,name,link"})

    def fetch_posts(self) -> list[dict[str, Any]]:
        fields = ",".join([
            "id",
            "message",
            "created_time",
            "permalink_url",
            "full_picture",
            "shares",
            "attachments{media_type,media,url}",
            "reactions.limit(0).summary(total_count)",
            "comments.limit(100){id,message,created_time,like_count,from,parent}",
        ])
        payload = self._get(f"/{self.page_id}/posts", {"fields": fields, "limit": "25"})
        return payload.get("data", [])

    def fetch_reaction_breakdown(self, post_facebook_id: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for reaction_type in REACTION_TYPES:
            payload = self._get(
                f"/{post_facebook_id}/reactions",
                {"type": reaction_type, "limit": "0", "summary": "total_count"},
            )
            counts[reaction_type.lower()] = payload.get("summary", {}).get("total_count", 0)
        return counts

    def ensure_page(self, page: dict[str, Any]) -> int:
        sql = f"""
        INSERT INTO facebook_pages (page_facebook_id, name, page_url)
        VALUES ('{self._q(page.get('id'))}', '{self._q(page.get('name'))}', {self._n(page.get('link'))})
        ON CONFLICT (page_facebook_id)
        DO UPDATE SET
            name = EXCLUDED.name,
            page_url = EXCLUDED.page_url,
            updated_at = NOW()
        RETURNING id;
        """
        return int(db.scalar(sql))

    def upsert_post(self, page_row_id: int, post: dict[str, Any]) -> int:
        attachment = (post.get("attachments") or {}).get("data", [{}])[0]
        media_type = attachment.get("media_type") or "unknown"
        media = attachment.get("media") or {}
        media_url = media.get("image", {}).get("src") or attachment.get("url") or post.get("full_picture")
        message = post.get("message") or ""
        sql = f"""
        INSERT INTO page_posts (
            facebook_page_id,
            post_facebook_id,
            message_text,
            media_type,
            media_url,
            permalink_url,
            published_at
        ) VALUES (
            {int(page_row_id)},
            '{self._q(post.get('id'))}',
            {self._n(message)},
            {self._n(media_type)},
            {self._n(media_url)},
            {self._n(post.get('permalink_url'))},
            {self._ts(post.get('created_time'))}
        )
        ON CONFLICT (post_facebook_id)
        DO UPDATE SET
            message_text = EXCLUDED.message_text,
            media_type = EXCLUDED.media_type,
            media_url = EXCLUDED.media_url,
            permalink_url = EXCLUDED.permalink_url,
            published_at = EXCLUDED.published_at,
            updated_at = NOW()
        RETURNING id;
        """
        return int(db.scalar(sql))

    def insert_metrics_snapshot(self, post_id: int, post: dict[str, Any], breakdown: dict[str, int]) -> None:
        total_reactions = (post.get("reactions") or {}).get("summary", {}).get("total_count", 0)
        comment_count = len((post.get("comments") or {}).get("data", []))
        share_count = (post.get("shares") or {}).get("count", 0)
        sql = f"""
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
            {int(post_id)},
            {int(total_reactions)},
            {int(breakdown.get('like', 0))},
            {int(breakdown.get('love', 0))},
            {int(breakdown.get('wow', 0))},
            {int(breakdown.get('haha', 0))},
            {int(breakdown.get('sad', 0))},
            {int(breakdown.get('angry', 0))},
            {int(breakdown.get('care', 0))},
            {int(comment_count)},
            {int(share_count)}
        );
        """
        db.scalar(sql)

    def upsert_comments(self, post_id: int, comments: list[dict[str, Any]]) -> None:
        for comment in comments:
            author = comment.get("from") or {}
            parent = comment.get("parent") or {}
            sql = f"""
            INSERT INTO post_comments (
                post_id,
                comment_facebook_id,
                parent_comment_facebook_id,
                author_name,
                author_facebook_id,
                message_text,
                like_count,
                commented_at
            ) VALUES (
                {int(post_id)},
                '{self._q(comment.get('id'))}',
                {self._n(parent.get('id'))},
                {self._n(author.get('name'))},
                {self._n(author.get('id'))},
                {self._n(comment.get('message'))},
                {int(comment.get('like_count') or 0)},
                {self._ts(comment.get('created_time'))}
            )
            ON CONFLICT (comment_facebook_id)
            DO UPDATE SET
                parent_comment_facebook_id = EXCLUDED.parent_comment_facebook_id,
                author_name = EXCLUDED.author_name,
                author_facebook_id = EXCLUDED.author_facebook_id,
                message_text = EXCLUDED.message_text,
                like_count = EXCLUDED.like_count,
                commented_at = EXCLUDED.commented_at,
                updated_at = NOW();
            """
            db.scalar(sql)

    def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        query = urllib.parse.urlencode({**params, "access_token": self.token})
        url = f"{GRAPH_API_BASE}{path}?{query}"
        with urllib.request.urlopen(url, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if "error" in payload:
            raise MetaSyncError(payload["error"].get("message", "Meta API error"))
        return payload

    def _q(self, value: Any) -> str:
        return str(value or "").replace("'", "''")

    def _n(self, value: Any) -> str:
        if value in (None, ""):
            return "NULL"
        return f"'{self._q(value)}'"

    def _ts(self, value: Any) -> str:
        if value in (None, ""):
            return "NULL"
        return f"'{self._q(value)}'::timestamptz"


meta_sync_service = MetaSyncService()
