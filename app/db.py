import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

from app.config import settings


ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "db" / "schema.sql"


class DatabaseError(RuntimeError):
    pass


@dataclass
class Database:
    host: str = settings.postgres_host
    port: int = settings.postgres_port
    dbname: str = settings.postgres_db
    user: str = settings.postgres_user
    password: str = settings.postgres_password

    def _base_cmd(self) -> list[str]:
        return [
            "psql",
            "-X",
            "-h",
            self.host,
            "-p",
            str(self.port),
            "-U",
            self.user,
            "-d",
            self.dbname,
            "-v",
            "ON_ERROR_STOP=1",
        ]

    def _run(self, args: Iterable[str], sql: Optional[str] = None) -> str:
        env = os.environ.copy()
        if self.password:
            env["PGPASSWORD"] = self.password
        cmd = self._base_cmd() + list(args)
        proc = subprocess.run(
            cmd,
            input=sql,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        if proc.returncode != 0:
            raise DatabaseError(proc.stderr.strip() or proc.stdout.strip() or "psql command failed")
        return proc.stdout.strip()

    def execute_file(self, path: Path) -> str:
        return self._run(["-f", str(path)])

    def scalar(self, sql: str) -> str:
        return self._run(["-t", "-A", "-c", sql])

    def json(self, sql: str) -> Any:
        raw = self.scalar(sql)
        if not raw:
            return None
        return json.loads(raw)

    def json_array(self, sql: str) -> list[dict[str, Any]]:
        data = self.json(sql)
        if data is None:
            return []
        if isinstance(data, list):
            return data
        return [data]

    def healthcheck(self) -> dict[str, Any]:
        version = self.scalar("SELECT version();")
        return {"ok": True, "version": version}

    def bootstrap(self) -> str:
        return self.execute_file(SCHEMA_PATH)


db = Database()
