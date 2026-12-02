"""Ordered generation. Approval sits between the layout and everything else."""

from __future__ import annotations

import uuid
from pathlib import Path

from . import ecology, looks, population, props, quests, validate, worlddesign
from .exporting import write_export
from .store import Store, utcnow
from .terrain import sample, synthesize
from .wzsp import Approval, Project


def attach_terrain(project: Project, seed: int = 1) -> Project:
    if project.terrain.width >= 4 and project.terrain.source == "adt":
        project.reports["terrain"] = {"kept": "Imported ADT heights were kept."}
        return project
    project.terrain = synthesize(project.race.biome or "plains", seed)
    project.map.client_playable = False
    if project.map.mode == "existing" and not project.map.files:
        project.map.mode = "new"
        project.tier = 3
    return project


def propose(project: Project, seed: int = 1) -> Project:
    attach_terrain(project, seed)
    return worlddesign.propose(project, seed)


def set_layout(project: Project, body: dict) -> Project:
    status = body.get("status")
    if status in ("approved", "rejected", "proposed", "empty"):
        project.layout.status = status
        if status == "rejected":
            project.layout.rejected_reason = body.get("reason", "")
        if status == "approved":
            project.approvals.append(Approval(what="world-layout", status="approved", note=body.get("reason", ""), at=utcnow()))
    for patch in body.get("regions", []):
        region = next((row for row in project.layout.regions if row.id == patch.get("id")), None)
        if not region:
            continue
        for key in ("x", "y", "radius", "name", "level_min", "level_max"):
            if key in patch:
                setattr(region, key, patch[key])
        if "locked" in patch:
            region.locked = bool(patch["locked"])
        if "deleted" in patch:
            region.deleted = bool(patch["deleted"])
    for patch in body.get("roads", []):
        road = next((row for row in project.layout.roads if row.id == patch.get("id")), None)
        if not road:
            continue
        if "points" in patch:
            road.points = patch["points"]
        if "locked" in patch:
            road.locked = bool(patch["locked"])
    if body.get("move_npc"):
        npc = next((row for row in project.npcs if row.id == body["move_npc"]["id"]), None)
        if npc and not npc.locked:
            npc.x = float(body["move_npc"]["x"])
            npc.y = float(body["move_npc"]["y"])
            z, _ = sample(project.terrain, npc.x, npc.y)
            npc.z = round(z, 2)
    return project


def people(project: Project, seed: int = 1) -> Project:
    return population.generate(project, seed)


def appearances(project: Project, charsections: list[dict], seed: int = 1) -> Project:
    return looks.generate(project, charsections, seed)


def enemies(project: Project, catalog: list[dict], seed: int = 1) -> Project:
    return ecology.design(project, catalog, seed)


def campaign(project: Project) -> Project:
    return quests.generate(project)


def dressing(project: Project, seed: int = 1) -> Project:
    return props.place(project, seed)


def check(project: Project) -> Project:
    return validate.run(project)


def export_project(project: Project, folder: Path, bases: dict) -> dict:
    return write_export(project, folder, bases)


def new_job(store: Store, project_ids: list[str]) -> dict:
    job = {
        "id": uuid.uuid4().hex[:12],
        "kind": "batch",
        "status": "queued",
        "created_at": utcnow(),
        "detail": {
            "projects": project_ids,
            "index": 0,
            "step": "terrain",
            "steps": ["terrain", "propose", "population", "appearances", "ecology", "quests", "props", "validate", "export"],
            "log": [],
        },
    }
    return store.save_job(job)


def step_job(store: Store, job_id: str) -> dict:
    job = store.get_job(job_id)
    if job["status"] in ("paused", "cancelled", "done"):
        return job
    detail = job["detail"]
    ids = detail["projects"]
    if detail["index"] >= len(ids):
        job["status"] = "done"
        return store.save_job(job)
    project = store.get(ids[detail["index"]])
    step = detail["step"]
    if step == "population" and project.layout.status != "approved":
        detail["log"].append(f"{project.name} is waiting for world-design approval.")
        job["status"] = "paused"
        return store.save_job(job)
    try:
        _run_step(store, project, step)
        store.save(project, note=f"batch {step}")
        detail["log"].append(f"{project.name}: {step}")
        steps = detail["steps"]
        pos = steps.index(step)
        if pos + 1 < len(steps):
            detail["step"] = steps[pos + 1]
        else:
            detail["index"] += 1
            detail["step"] = steps[0]
        job["status"] = "queued"
    except Exception as exc:  # noqa: BLE001 — the job records the failure and can be retried
        detail["log"].append(f"{project.name}: {step} failed: {exc}")
        job["status"] = "failed"
    return store.save_job(job)


def _run_step(store: Store, project: Project, step: str) -> None:
    catalog = store.load_catalog().get("creatures", [])
    sections = store.load_library().get("charsections", [])
    bases = store.load_settings().get("id_bases") or {}
    if step == "terrain":
        attach_terrain(project)
    elif step == "propose":
        propose(project)
    elif step == "population":
        people(project)
    elif step == "appearances":
        appearances(project, sections)
    elif step == "ecology":
        enemies(project, catalog)
    elif step == "quests":
        campaign(project)
    elif step == "props":
        dressing(project)
    elif step == "validate":
        check(project)
    elif step == "export":
        folder = store.project_dir(project.id) / "export"
        project.reports["export"] = export_project(project, folder, bases)
    else:
        raise ValueError(f"Unknown step {step}")
