"""World Zone Studio HTTP API.

One process serves the API and, when frontend/dist exists, the built UI.
"""

from __future__ import annotations

import csv
import io
import json
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .constants import BIOMES, CAPITALS, GATES
from .dbc import read_charsections, read_chrraces
from .importer import import_tree
from .pipeline import (
    appearances,
    attach_terrain,
    campaign,
    check,
    dressing,
    enemies,
    export_project,
    new_job,
    people,
    propose,
    set_layout,
    step_job,
)
from .races import seed_library
from .similarity import compare
from .store import Store
from .wzsp import Project, RaceRef
from . import ai_orch

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DIST = ROOT / "frontend" / "dist"

app = FastAPI(title="World Zone Studio")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
store = Store(DATA)
store.save_library(seed_library(store.load_library()))


class ProjectIn(BaseModel):
    name: str
    race_id: int
    source: str = "devmenu-adapter"
    faction: str = "neutral"
    biome: str = "plains"
    brief: str = ""
    enemy_notes: str = ""
    destination_city: str = "orgrimmar"
    map_mode: str = "new"
    map_id: int | None = None
    map_name: str = ""
    zone_id: int | None = None
    area_id: int | None = None
    tier: int = 3


class LayoutIn(BaseModel):
    status: str | None = None
    reason: str = ""
    regions: list[dict] = []
    roads: list[dict] = []
    move_npc: dict | None = None


class SettingsIn(BaseModel):
    core: str | None = None
    outfit_base_entry: int | None = None
    id_bases: dict | None = None
    agents: dict | None = None


class SecretIn(BaseModel):
    value: str


class CatalogIn(BaseModel):
    creatures: list[dict]


class RacePatch(BaseModel):
    race_id: int
    source: str
    name: str | None = None
    faction: str | None = None
    biome: str | None = None
    brief: str | None = None
    enemy_notes: str | None = None
    destination_city: str | None = None


class TestNote(BaseModel):
    note: str


class ObjectPatch(BaseModel):
    kind: str
    id: str
    fields: dict


class AgentRun(BaseModel):
    project_id: str
    agent: str
    provider: str = "anthropic"


@app.get("/api/health")
def health():
    return {"ok": True, "service": "world-zone-studio"}


@app.get("/api/meta")
def meta():
    return {
        "biomes": BIOMES,
        "capitals": CAPITALS,
        "gates": GATES,
        "cores": ["azerothcore", "trinitycore-335"],
        "core_note": "SQL is generated for AzerothCore column names. TrinityCore 3.3.5 is not the same schema; a second adapter is not claimed.",
    }


@app.get("/api/library")
def library():
    return store.load_library()


@app.patch("/api/library")
def patch_race(body: RacePatch):
    data = store.load_library()
    for row in data["races"]:
        if row["race_id"] == body.race_id and row["source"] == body.source:
            for key in ("name", "faction", "biome", "brief", "enemy_notes", "destination_city"):
                value = getattr(body, key)
                if value is not None:
                    row[key] = value
                    if key == "name":
                        row["name_source"] = "user"
            store.save_library(data)
            return row
    raise HTTPException(404, "That race id is not in the library under that source.")


@app.post("/api/library/dbc")
async def import_dbc(kind: str, file: UploadFile = File(...)):
    target = DATA / "imports" / (file.filename or "upload.dbc")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(await file.read())
    if kind == "chrraces":
        result = read_chrraces(target)
        if not result.get("ok"):
            raise HTTPException(400, result.get("error"))
        data = store.load_library()
        for race in result["races"]:
            race.setdefault("biome", "plains")
            race.setdefault("brief", "")
            race.setdefault("enemy_notes", "")
            race.setdefault("destination_city", "")
            race.setdefault("genders", [0, 1])
            data["races"] = [row for row in data["races"] if not (row["source"] == "chrraces-dbc" and row["race_id"] == race["race_id"])]
            data["races"].append(race)
        store.save_library(data)
        return {"imported": result["count"]}
    if kind == "charsections":
        result = read_charsections(target)
        if not result.get("ok"):
            raise HTTPException(400, result.get("error"))
        data = store.load_library()
        data["charsections"] = result["rows"]
        store.save_library(data)
        return {"imported": result["count"]}
    raise HTTPException(400, "kind must be chrraces or charsections")


@app.get("/api/catalog")
def catalog():
    return store.load_catalog()


@app.put("/api/catalog")
def put_catalog(body: CatalogIn):
    current = store.load_catalog()
    cleaned = []
    for row in body.creatures:
        if "entry" not in row or "name" not in row:
            continue
        cleaned.append({
            "entry": int(row["entry"]),
            "name": str(row["name"]),
            "minlevel": int(row.get("minlevel") or 1),
            "maxlevel": int(row.get("maxlevel") or row.get("minlevel") or 1),
            "detection_range": float(row.get("detection_range") or 20),
            "reaction": str(row.get("reaction") or ""),
            "biome": str(row.get("biome") or ""),
        })
    current["creatures"] = cleaned
    store.save_catalog(current)
    return current


@app.post("/api/catalog/csv")
async def catalog_csv(file: UploadFile = File(...)):
    text = (await file.read()).decode("utf-8", "replace")
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        if not row.get("entry") or not row.get("name"):
            continue
        rows.append(row)
    return put_catalog(CatalogIn(creatures=rows))


@app.get("/api/settings")
def get_settings():
    settings = store.load_settings()
    settings["secrets"] = store.secrets_configured()
    return settings


@app.put("/api/settings")
def put_settings(body: SettingsIn):
    settings = store.load_settings()
    if body.core:
        if body.core not in ("azerothcore", "trinitycore-335"):
            raise HTTPException(400, "Unknown core.")
        settings["core"] = body.core
    if body.outfit_base_entry is not None:
        settings["outfit_base_entry"] = body.outfit_base_entry
    if body.id_bases is not None:
        settings["id_bases"] = body.id_bases
    if body.agents is not None:
        settings["agents"] = body.agents
    store.save_settings(settings)
    settings["secrets"] = store.secrets_configured()
    return settings


@app.put("/api/secrets/{name}")
def put_secret(name: str, body: SecretIn):
    if name not in ("anthropic", "xai"):
        raise HTTPException(400, "Supported secret names are anthropic and xai.")
    store.set_secret(name, body.value.strip())
    return {"saved": name, "configured": True}


@app.get("/api/usage")
def usage():
    return store.usage_summary()


@app.get("/api/projects")
def list_projects():
    rows = []
    for row in store.list_projects():
        project = store.get(row["id"])
        gates = {gate.gate: gate.status for gate in project.gates}
        rows.append({
            **row,
            "race_id": project.race.race_id,
            "faction": project.race.faction,
            "map_mode": project.map.mode,
            "layout": project.layout.status,
            "gates": gates,
            "npcs": len(project.active(project.npcs)),
            "quests": len(project.active(project.quests)),
            "camps": len(project.active(project.camps)),
        })
    return rows


@app.post("/api/projects")
def create_project(body: ProjectIn):
    race = _race_from_library(body.race_id, body.source)
    project = Project(
        id=uuid.uuid4().hex[:12],
        name=body.name,
        tier=body.tier if body.tier in (1, 2, 3) else 3,
        race=RaceRef(
            race_id=body.race_id,
            name=race.get("name") or f"Race {body.race_id}",
            faction=body.faction if body.faction in ("alliance", "horde", "neutral") else "neutral",
            biome=body.biome if body.biome in BIOMES else "plains",
            brief=body.brief,
            enemy_notes=body.enemy_notes,
            destination_city=body.destination_city,
            source=body.source,
            display_male=race.get("display_male"),
            display_female=race.get("display_female"),
            genders=race.get("genders") or [0, 1],
            name_source=race.get("name_source") or "",
        ),
    )
    project.map.mode = body.map_mode if body.map_mode in ("existing", "redesign", "new") else "new"
    project.map.map_id = body.map_id
    project.map.map_name = body.map_name
    project.map.zone_id = body.zone_id
    project.map.area_id = body.area_id
    if body.map_mode == "existing":
        project.tier = 1
    elif body.map_mode == "redesign":
        project.tier = 2
    store.create(project)
    return json.loads(project.model_dump_json())


@app.get("/api/projects/{project_id}")
def get_project(project_id: str):
    return _load(project_id)


@app.patch("/api/projects/{project_id}")
def patch_project(project_id: str, body: dict):
    project = _project(project_id)
    race = body.get("race") or {}
    for key in ("name", "faction", "biome", "brief", "enemy_notes", "destination_city"):
        if key in race:
            setattr(project.race, key, race[key])
    if "name" in body:
        project.name = body["name"]
    info = body.get("map") or {}
    for key in ("mode", "map_id", "map_name", "zone_id", "area_id"):
        if key in info:
            setattr(project.map, key, info[key])
    if body.get("ingame_note"):
        project.notes.append(str(body["ingame_note"]))
        for gate in project.gates:
            if gate.gate == "ingame_test":
                gate.status = "manual_review"
                gate.messages.append(str(body["ingame_note"]))
    store.save(project, note="edit")
    return json.loads(project.model_dump_json())


@app.post("/api/projects/{project_id}/terrain")
def make_terrain(project_id: str):
    project = _project(project_id)
    attach_terrain(project)
    store.save(project, note="terrain")
    return json.loads(project.model_dump_json())


@app.post("/api/projects/{project_id}/import")
async def import_files(project_id: str, file: UploadFile = File(...)):
    project = _project(project_id)
    folder = store.project_dir(project_id) / "imports" / "upload"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (file.filename or "upload.bin")
    target.write_bytes(await file.read())
    import_tree(project, target, store.project_dir(project_id) / "imports" / "originals")
    if any(item.get("table") == "CharSections" and item.get("rows") for item in project.import_report.get("dbc", [])):
        data = store.load_library()
        for item in project.import_report["dbc"]:
            if item.get("table") == "CharSections":
                data["charsections"] = item.get("rows") or []
        store.save_library(data)
    if any(item.get("table") == "ChrRaces" and item.get("races") for item in project.import_report.get("dbc", [])):
        data = store.load_library()
        for item in project.import_report["dbc"]:
            for race in item.get("races") or []:
                data["races"] = [row for row in data["races"] if not (row.get("source") == "chrraces-dbc" and row.get("race_id") == race["race_id"])]
                data["races"].append(race)
        store.save_library(data)
    store.save(project, note="import")
    return project.import_report


@app.post("/api/projects/{project_id}/propose")
def propose_layout(project_id: str):
    project = _project(project_id)
    propose(project)
    store.save(project, note="propose")
    return json.loads(project.model_dump_json())


@app.post("/api/projects/{project_id}/layout")
def layout(project_id: str, body: LayoutIn):
    project = _project(project_id)
    set_layout(project, body.model_dump())
    store.save(project, note="layout")
    return json.loads(project.model_dump_json())


@app.post("/api/projects/{project_id}/population")
def gen_people(project_id: str):
    return _run(project_id, lambda project: people(project))


@app.post("/api/projects/{project_id}/appearances")
def gen_looks(project_id: str):
    sections = store.load_library().get("charsections", [])
    return _run(project_id, lambda project: appearances(project, sections))


@app.post("/api/projects/{project_id}/ecology")
def gen_ecology(project_id: str):
    catalog = store.load_catalog().get("creatures", [])
    return _run(project_id, lambda project: enemies(project, catalog))


@app.post("/api/projects/{project_id}/quests")
def gen_quests(project_id: str):
    return _run(project_id, lambda project: campaign(project))


@app.post("/api/projects/{project_id}/props")
def gen_props(project_id: str):
    return _run(project_id, lambda project: dressing(project))


@app.post("/api/projects/{project_id}/validate")
def gen_validate(project_id: str):
    return _run(project_id, lambda project: check(project))


@app.post("/api/projects/{project_id}/export")
def gen_export(project_id: str):
    project = _project(project_id)
    bases = store.load_settings().get("id_bases") or {}
    if store.load_settings().get("core") == "trinitycore-335":
        raise HTTPException(
            400,
            "The SQL writer targets AzerothCore columns. TrinityCore 3.3.5 uses a different creature model layout, and that adapter is not written.",
        )
    try:
        report = export_project(project, store.project_dir(project_id) / "export", bases)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, str(exc)) from exc
    project.reports["export"] = {"client_files": report["client_files"], "sql": report["sql"]}
    store.save(project, note="export")
    return report


@app.get("/api/projects/{project_id}/export/{name}")
def download_export(project_id: str, name: str):
    if name not in ("world.sql", "rollback.sql", "manifest.json", "EXPORT.txt"):
        raise HTTPException(404, "Unknown export file.")
    path = store.project_dir(project_id) / "export" / name
    if not path.exists():
        raise HTTPException(404, "Export that file first.")
    return FileResponse(path, filename=name)


@app.post("/api/projects/{project_id}/snapshot")
def snapshot(project_id: str, label: str = "manual"):
    _project(project_id)
    return store.snapshot(project_id, label)


@app.get("/api/projects/{project_id}/snapshots")
def snapshots(project_id: str):
    return store.snapshots(project_id)


@app.post("/api/projects/{project_id}/rollback/{snapshot_id}")
def rollback(project_id: str, snapshot_id: str):
    try:
        project = store.rollback(project_id, snapshot_id)
    except KeyError as exc:
        raise HTTPException(404, "Snapshot not found.") from exc
    return json.loads(project.model_dump_json())


@app.post("/api/projects/{project_id}/lock/{kind}/{item_id}")
def lock_item(project_id: str, kind: str, item_id: str, locked: bool = True):
    project = _project(project_id)
    table = {"npc": project.npcs, "spawn": project.spawns, "camp": project.camps, "patrol": project.patrols, "quest": project.quests, "prop": project.props}.get(kind)
    if table is None:
        raise HTTPException(400, "Unknown item kind.")
    item = next((row for row in table if row.id == item_id), None)
    if item is None:
        raise HTTPException(404, "Item not found.")
    item.locked = locked
    store.save(project, note=f"lock {kind}")
    return {"id": item_id, "locked": locked}


@app.delete("/api/projects/{project_id}/{kind}/{item_id}")
def delete_item(project_id: str, kind: str, item_id: str):
    project = _project(project_id)
    table = {"npc": project.npcs, "spawn": project.spawns, "region": project.layout.regions, "quest": project.quests, "prop": project.props}.get(kind)
    if table is None:
        raise HTTPException(400, "Unknown item kind.")
    item = next((row for row in table if row.id == item_id), None)
    if item is None:
        raise HTTPException(404, "Item not found.")
    item.deleted = True
    store.save(project, note=f"delete {kind}")
    return {"id": item_id, "deleted": True}


@app.get("/api/similarity/{project_id}")
def similarity(project_id: str):
    project = _project(project_id)
    others = [store.get(row["id"]) for row in store.list_projects()]
    return compare(project, others)


@app.get("/api/jobs")
def jobs():
    return store.list_jobs()


@app.post("/api/jobs")
def create_job(project_ids: list[str]):
    for project_id in project_ids:
        _project(project_id)
    return new_job(store, project_ids)


@app.post("/api/jobs/{job_id}/step")
def job_step(job_id: str):
    try:
        return step_job(store, job_id)
    except KeyError as exc:
        raise HTTPException(404, "Job not found.") from exc


@app.post("/api/jobs/{job_id}/pause")
def job_pause(job_id: str):
    job = _job(job_id)
    job["status"] = "paused"
    return store.save_job(job)


@app.post("/api/jobs/{job_id}/resume")
def job_resume(job_id: str):
    job = _job(job_id)
    if job["status"] == "cancelled":
        raise HTTPException(400, "A cancelled job stays stopped.")
    job["status"] = "queued"
    return store.save_job(job)


@app.post("/api/jobs/{job_id}/cancel")
def job_cancel(job_id: str):
    job = _job(job_id)
    job["status"] = "cancelled"
    return store.save_job(job)


@app.post("/api/projects/{project_id}/object")
def patch_object(project_id: str, body: ObjectPatch):
    project = _project(project_id)
    tables = {
        "npc": project.npcs,
        "spawn": project.spawns,
        "camp": project.camps,
        "patrol": project.patrols,
        "quest": project.quests,
        "prop": project.props,
        "encounter": project.encounters,
        "territory": project.territories,
        "region": project.layout.regions,
    }
    allowed = {
        "npc": {"name", "title", "x", "y", "locked", "role"},
        "spawn": {"x", "y", "level", "respawn_seconds", "locked"},
        "camp": {"name", "purpose", "locked"},
        "patrol": {"points", "locked", "name"},
        "quest": {"title", "text", "objective", "completion", "locked"},
        "prop": {"name", "x", "y", "locked", "gameobject_entry"},
        "encounter": {"name", "objective", "success"},
        "territory": {"name", "radius", "locked"},
        "region": {"name", "x", "y", "radius", "locked"},
    }
    table = tables.get(body.kind)
    fields = allowed.get(body.kind)
    if table is None or fields is None:
        raise HTTPException(400, "Unknown object kind.")
    item = next((row for row in table if row.id == body.id), None)
    if item is None:
        raise HTTPException(404, "Object not found.")
    for key, value in body.fields.items():
        if key not in fields:
            raise HTTPException(400, f"{key} cannot be edited on {body.kind}.")
        setattr(item, key, value)
    if body.kind in ("npc", "spawn", "prop") and ("x" in body.fields or "y" in body.fields):
        from .terrain import sample
        z, _ = sample(project.terrain, float(item.x), float(item.y))
        item.z = round(z, 2)
    store.save(project, note=f"edit {body.kind}")
    return json.loads(project.model_dump_json())


@app.get("/api/projects/{project_id}/sql-preview")
def sql_preview(project_id: str):
    project = _project(project_id)
    if store.load_settings().get("core") == "trinitycore-335":
        raise HTTPException(400, "SQL preview uses the AzerothCore writer. Switch the core setting off TrinityCore until that adapter exists.")
    from .exporting import build
    try:
        files = build(project, store.load_settings().get("id_bases") or {})
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, str(exc)) from exc
    sql = files["world.sql"]
    return {
        "lines": len(sql.splitlines()),
        "preview": "\n".join(sql.splitlines()[:180]),
        "manifest": json.loads(files["manifest"]),
    }


@app.post("/api/agents/run")
def run_agent(body: AgentRun):
    project = _project(body.project_id)
    settings = store.load_settings()
    model = (settings.get("agents") or {}).get(body.agent) or ""
    try:
        result = ai_orch.run(project, body.agent, body.provider, model, store.get_secret)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc
    if result.get("usage"):
        usage = result["usage"]
        store.record_usage(project.id, body.agent, result.get("model", model), usage["prompt_tokens"], usage["completion_tokens"], usage["cost_usd"])
    return result


@app.post("/api/projects/{project_id}/test-log")
def test_log(project_id: str, body: TestNote):
    project = _project(project_id)
    project.notes.append(body.note)
    store.save(project, note="test log")
    return {"notes": project.notes}


def _race_from_library(race_id: int, source: str) -> dict:
    for row in store.load_library().get("races", []):
        if row.get("race_id") == race_id and row.get("source") == source:
            return row
    return {}


def _project(project_id: str) -> Project:
    try:
        return store.get(project_id)
    except KeyError as exc:
        raise HTTPException(404, "Project not found.") from exc


def _load(project_id: str):
    return json.loads(_project(project_id).model_dump_json())


def _run(project_id: str, fn):
    project = _project(project_id)
    try:
        fn(project)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    store.save(project, note="generate")
    return json.loads(project.model_dump_json())


def _job(job_id: str) -> dict:
    try:
        return store.get_job(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Job not found.") from exc


if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="ui")
