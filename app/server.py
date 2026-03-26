import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional, Tuple, Union
from urllib.parse import parse_qs, urlparse

from app.config import settings
from app.db import DatabaseError
from app.meta_sync import MetaSyncError, meta_sync_service
from app.repository import repository


ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"


class AppHandler(BaseHTTPRequestHandler):
    server_version = "FBCommentAI/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._serve_static("index.html")
            return
        if parsed.path.startswith("/static/"):
            self._serve_static(parsed.path.replace("/static/", "", 1))
            return
        if parsed.path == "/api/health":
            self._json(HTTPStatus.OK, {"app": "ok", "database": repository.healthcheck()})
            return
        if parsed.path == "/api/dashboard/summary":
            self._json(HTTPStatus.OK, repository.dashboard_summary())
            return
        if parsed.path == "/api/posts":
            params = parse_qs(parsed.query)
            limit = int(params.get("limit", ["50"])[0])
            self._json(HTTPStatus.OK, repository.list_posts(limit=limit))
            return
        if parsed.path == "/api/dictionary":
            self._json(HTTPStatus.OK, repository.list_dictionary())
            return
        if parsed.path == "/api/sync/status":
            self._json(
                HTTPStatus.OK,
                {"enabled": meta_sync_service.enabled(), "interval_seconds": settings.sync_interval_seconds},
            )
            return
        post_match = self._match_post_route(parsed.path)
        if post_match:
            post_id, resource = post_match
            if resource == "post":
                post = repository.get_post(post_id)
                if not post:
                    self._json(HTTPStatus.NOT_FOUND, {"error": "Post not found"})
                    return
                self._json(HTTPStatus.OK, post)
                return
            if resource == "comments":
                self._json(HTTPStatus.OK, repository.get_comments(post_id))
                return
            if resource == "analysis":
                analysis = repository.get_analysis(post_id)
                if not analysis:
                    self._json(HTTPStatus.NOT_FOUND, {"error": "Analysis not found"})
                    return
                self._json(HTTPStatus.OK, analysis)
                return
        self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path == "/api/dictionary":
            payload = self._body_json()
            created = repository.create_dictionary_entry(payload)
            self._json(HTTPStatus.CREATED, created)
            return
        if self.path == "/api/sync/run":
            result = meta_sync_service.sync()
            self._json(HTTPStatus.OK, result)
            return
        self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_PATCH(self) -> None:
        if self.path.startswith("/api/dictionary/"):
            entry_id = int(self.path.rsplit("/", 1)[-1])
            payload = self._body_json()
            updated = repository.update_dictionary_entry(entry_id, payload)
            if not updated:
                self._json(HTTPStatus.NOT_FOUND, {"error": "Dictionary entry not found or no fields provided"})
                return
            self._json(HTTPStatus.OK, updated)
            return
        self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_DELETE(self) -> None:
        if self.path.startswith("/api/dictionary/"):
            entry_id = int(self.path.rsplit("/", 1)[-1])
            repository.delete_dictionary_entry(entry_id)
            self._json(HTTPStatus.OK, {"deleted": True, "id": entry_id})
            return
        self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def log_message(self, fmt: str, *args) -> None:
        return

    def handle_one_request(self) -> None:
        try:
            super().handle_one_request()
        except DatabaseError as exc:
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
        except MetaSyncError as exc:
            self._json(HTTPStatus.BAD_GATEWAY, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})

    def _match_post_route(self, path: str) -> Optional[Tuple[int, str]]:
        parts = [part for part in path.split("/") if part]
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "posts":
            return int(parts[2]), "post"
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "posts" and parts[3] in {"comments", "analysis"}:
            return int(parts[2]), parts[3]
        return None

    def _body_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        return json.loads(raw or "{}")

    def _json(self, status: HTTPStatus, payload: Union[dict, list]) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, relative_path: str) -> None:
        target = (STATIC_DIR / relative_path).resolve()
        if STATIC_DIR not in target.parents and target != STATIC_DIR:
            self._json(HTTPStatus.FORBIDDEN, {"error": "Forbidden"})
            return
        if not target.exists() or not target.is_file():
            self._json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found"})
            return
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        body = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run() -> None:
    server = ThreadingHTTPServer((settings.app_host, settings.app_port), AppHandler)
    print("Listening on http://%s:%s" % (settings.app_host, settings.app_port))
    server.serve_forever()


if __name__ == "__main__":
    run()
