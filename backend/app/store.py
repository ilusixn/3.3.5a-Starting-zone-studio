"""SQLite index plus WZSP files, snapshots and rollback."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .wzsp import Project

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  race_label TEXT,
  revision INTEGER NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  revision INTEGER NOT NULL,
  label TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ai_usage (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id TEXT,
  agent TEXT,
  model TEXT,
  prompt_tokens INTEGER,
  completion_tokens INTEGER,
  cost_usd REAL,
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  kind TEXT,
  status TEXT,
  detail TEXT,
  created_at TEXT,
  updated_at TEXT
);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Store:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "projects").mkdir(exist_ok=True)
        (self.root / "imports").mkdir(exist_ok=True)
        (self.root / "exports").mkdir(exist_ok=True)
        self.db_path = self.root / "studio.sqlite"
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()
        if not (self.root / "settings.json").exists():
            self.save_settings({
                "core": "azerothcore",
                "outfit_base_entry": 68,
                "id_bases": {},
                "agents": {},
            })

    def close(self):
        self._conn.close()

    def settings_path(self) -> Path:
        return self.root / "settings.json"

    def secrets_path(self) -> Path:
        return self.root / "secrets.json"

    def load_settings(self) -> dict:
        return json.loads(self.settings_path().read_text(encoding="utf-8"))

    def save_settings(self, data: dict) -> None:
        self.settings_path().write_text(json.dumps(data, indent=2), encoding="utf-8")

    def secrets_configured(self) -> dict[str, bool]:
        path = self.secrets_path()
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return {key: bool(value) for key, value in data.items()}

    def set_secret(self, name: str, value: str) -> None:
        path = self.secrets_path()
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data[name] = value
        path.write_text(json.dumps(data), encoding="utf-8")
        path.chmod(0o600)

    def get_secret(self, name: str) -> str:
        path = self.secrets_path()
        if not path.exists():
            return ""
        return json.loads(path.read_text(encoding="utf-8")).get(name, "")

    def project_dir(self, project_id: str) -> Path:
        path = self.root / "projects" / project_id
        path.mkdir(parents=True, exist_ok=True)
        (path / "snapshots").mkdir(exist_ok=True)
        return path

    def wzsp_path(self, project_id: str) -> Path:
        return self.project_dir(project_id) / "project.wzsp.json"

    def create(self, project: Project) -> Project:
        now = utcnow()
        project.created_at = project.created_at or now
        project.updated_at = now
        self._write(project)
        self._index(project)
        return project

    def save(self, project: Project, note: str = "") -> Project:
        project.revision += 1
        project.updated_at = utcnow()
        self._write(project)
        self._index(project)
        if note:
            self.snapshot(project.id, note)
        return project

    def _write(self, project: Project) -> None:
        path = self.wzsp_path(project.id)
        path.write_text(project.model_dump_json(indent=2), encoding="utf-8")

    def _index(self, project: Project) -> None:
        label = project.race.name or (str(project.race.race_id) if project.race.race_id else "")
        self._conn.execute(
            "INSERT INTO projects (id, name, race_label, revision, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, race_label=excluded.race_label, "
            "revision=excluded.revision, updated_at=excluded.updated_at",
            (project.id, project.name, label, project.revision, project.updated_at),
        )
        self._conn.commit()

    def get(self, project_id: str) -> Project:
        path = self.wzsp_path(project_id)
        if not path.exists():
            raise KeyError(project_id)
        return Project.model_validate_json(path.read_text(encoding="utf-8"))

    def list_projects(self) -> list[dict]:
        rows = self._conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
        found = []
        for row in rows:
            if self.wzsp_path(row["id"]).exists():
                found.append(dict(row))
        return found

    def snapshot(self, project_id: str, label: str) -> dict:
        project = self.get(project_id)
        snap_id = uuid.uuid4().hex[:12]
        dest = self.project_dir(project_id) / "snapshots" / f"{snap_id}.wzsp.json"
        dest.write_text(project.model_dump_json(indent=2), encoding="utf-8")
        created = utcnow()
        self._conn.execute(
            "INSERT INTO snapshots (id, project_id, revision, label, created_at) VALUES (?, ?, ?, ?, ?)",
            (snap_id, project_id, project.revision, label, created),
        )
        self._conn.commit()
        return {"id": snap_id, "revision": project.revision, "label": label, "created_at": created}

    def snapshots(self, project_id: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM snapshots WHERE project_id = ? ORDER BY created_at DESC", (project_id,)
        ).fetchall()
        return [dict(row) for row in rows]

    def rollback(self, project_id: str, snapshot_id: str) -> Project:
        src = self.project_dir(project_id) / "snapshots" / f"{snapshot_id}.wzsp.json"
        if not src.exists():
            raise KeyError(snapshot_id)
        project = Project.model_validate_json(src.read_text(encoding="utf-8"))
        # Keep the restored body, then record it as a new revision of the same project.
        current = self.get(project_id)
        project.revision = current.revision
        project.id = project_id
        return self.save(project, note=f"rollback to {snapshot_id}")

    def record_usage(self, project_id: str, agent: str, model: str, prompt_tokens: int, completion_tokens: int, cost: float) -> None:
        self._conn.execute(
            "INSERT INTO ai_usage (project_id, agent, model, prompt_tokens, completion_tokens, cost_usd, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (project_id, agent, model, prompt_tokens, completion_tokens, cost, utcnow()),
        )
        self._conn.commit()

    def usage_summary(self) -> dict:
        row = self._conn.execute(
            "SELECT COALESCE(SUM(prompt_tokens),0) p, COALESCE(SUM(completion_tokens),0) c, COALESCE(SUM(cost_usd),0) cost FROM ai_usage"
        ).fetchone()
        by_project = self._conn.execute(
            "SELECT project_id, SUM(cost_usd) cost, SUM(prompt_tokens + completion_tokens) tokens FROM ai_usage GROUP BY project_id"
        ).fetchall()
        return {
            "prompt_tokens": row["p"],
            "completion_tokens": row["c"],
            "cost_usd": row["cost"],
            "by_project": [dict(item) for item in by_project],
        }

    def save_job(self, job: dict) -> dict:
        self._conn.execute(
            "INSERT INTO jobs (id, kind, status, detail, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET kind=excluded.kind, status=excluded.status, detail=excluded.detail, updated_at=excluded.updated_at",
            (job["id"], job.get("kind", ""), job.get("status", ""), json.dumps(job.get("detail", {})), job.get("created_at", utcnow()), utcnow()),
        )
        self._conn.commit()
        job["updated_at"] = utcnow()
        return job

    def get_job(self, job_id: str) -> dict:
        row = self._conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise KeyError(job_id)
        data = dict(row)
        data["detail"] = json.loads(data["detail"] or "{}")
        return data

    def list_jobs(self) -> list[dict]:
        rows = self._conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
        found = []
        for row in rows:
            data = dict(row)
            data["detail"] = json.loads(data["detail"] or "{}")
            found.append(data)
        return found

    def library_path(self) -> Path:
        return self.root / "library.json"

    def catalog_path(self) -> Path:
        return self.root / "catalog.json"

    def load_library(self) -> dict:
        path = self.library_path()
        if not path.exists():
            return {"races": []}
        return json.loads(path.read_text(encoding="utf-8"))

    def save_library(self, data: dict) -> None:
        self.library_path().write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_catalog(self) -> dict:
        path = self.catalog_path()
        if not path.exists():
            return {"creatures": [], "items": [], "gameobjects": []}
        return json.loads(path.read_text(encoding="utf-8"))

    def save_catalog(self, data: dict) -> None:
        self.catalog_path().write_text(json.dumps(data, indent=2), encoding="utf-8")
