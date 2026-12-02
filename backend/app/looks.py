"""Bind Dev Menu looks to the people already placed in a project."""

from __future__ import annotations

import random

from .appearance import charsections_limits, load_adapter, unique_looks
from .wzsp import AppearanceRec, Project


def generate(project: Project, charsections: list[dict] | None = None, seed: int = 1) -> Project:
    race_id = project.race.race_id
    if race_id is None:
        raise ValueError("Select a race before generating appearances.")
    npcs = [npc for npc in project.npcs if not npc.deleted]
    if not npcs:
        raise ValueError("Generate the population before appearances.")
    options = _options(race_id, charsections or [])
    if not options:
        raise ValueError(
            f"Race {race_id} has no Dev Menu adapter row and no imported CharSections. "
            "Looks are not invented. Import ChrRaces/CharSections for this exact id, or pick a race the adapter lists."
        )
    locked = {row.npc_id for row in project.appearances if _npc_locked(project, row.npc_id)}
    specs = [(npc.id, npc.role, npc.gender) for npc in npcs if npc.id not in locked and npc.gender in options]
    missing_gender = [npc.id for npc in npcs if npc.gender not in options and npc.id not in locked]
    if missing_gender:
        raise ValueError(
            f"Race {race_id} has no look row for the gender used by {', '.join(missing_gender[:6])}."
        )
    rng = random.Random(seed + race_id)
    encoded = unique_looks(race_id, options, specs, rng)
    fresh = []
    for npc, look in zip((npc for npc in npcs if npc.id not in locked), encoded):
        fresh.append(AppearanceRec(
            id=f"look-{npc.id}",
            npc_id=npc.id,
            race_id=race_id,
            gender=npc.gender,
            role=npc.role,
            choices=look.choices,
            look_bytes=look.look_bytes,
            extra=look.extra,
            outfit=look.outfit,
            armor=[0] * 11,
            weapons=[0, 0, 0],
            source="devmenu-adapter" if race_id in load_adapter() else "charsections",
            rationale=(
                f"{npc.role} look for {npc.name}. Identity options vary. "
                "Armor and weapons stay 0 because no item catalog entry was assigned. "
                "A stock client shows this only when the race model exists and the outfit is applied "
                "(mirror image or the Dev Menu bake). It has not been checked on a client."
            ),
            verified_on_client=False,
        ))
        npc.appearance_id = f"look-{npc.id}"
    kept = [row for row in project.appearances if row.npc_id in locked]
    project.appearances = kept + fresh
    project.reports["appearances"] = {
        "agent": "Racial Appearance Director",
        "count": len(project.appearances),
        "source": fresh[0].source if fresh else "locked",
        "verified_on_client": False,
    }
    return project


def _npc_locked(project: Project, npc_id: str) -> bool:
    npc = next((row for row in project.npcs if row.id == npc_id), None)
    return bool(npc and npc.locked and not npc.deleted)


def _options(race_id: int, charsections: list[dict]):
    adapter = load_adapter()
    if race_id in adapter:
        return adapter[race_id]
    built = {}
    for gender in (0, 1):
        rows = charsections_limits(charsections, race_id, gender)
        if rows:
            built[gender] = rows
    return built
