"""Population plans.

Counts follow the settlement's job. A holding gets more civilians than guards.
A watch gets the reverse. Names are generated placeholders unless a name list is imported.
"""

from __future__ import annotations

import math
import random

from .constants import ROLE_NPC_FLAGS
from .names import person
from .terrain import sample
from .wzsp import NpcRec, Project

PLANS = {
    "start": [
        ("leader", 1), ("quest-giver", 1), ("guard", 2), ("civilian", 4),
        ("merchant", 1), ("trainer", 1), ("innkeeper", 1),
    ],
    "main": [
        ("leader", 1), ("quest-giver", 2), ("priest", 1), ("guard", 4),
        ("civilian", 8), ("merchant", 2), ("blacksmith", 1), ("worker", 3),
        ("trainer", 1), ("hunter", 1),
    ],
    "hamlet": [
        ("quest-giver", 1), ("civilian", 4), ("worker", 2), ("guard", 1), ("hunter", 1),
    ],
    "watch": [("scout", 2), ("guard", 2)],
}

TITLES = {
    "leader": "Speaker",
    "quest-giver": "Guide",
    "guard": "Guard",
    "civilian": "Citizen",
    "merchant": "Trader",
    "blacksmith": "Smith",
    "worker": "Laborer",
    "trainer": "Trainer",
    "priest": "Keeper",
    "innkeeper": "Host",
    "hunter": "Hunter",
    "scout": "Scout",
    "warrior": "Warrior",
    "story": "Elder",
    "flight-master": "Pathfinder",
}


def generate(project: Project, seed: int = 1) -> Project:
    if project.layout.status != "approved":
        raise ValueError("Approve the world layout before generating people. Population follows the approved shelves.")
    rng = random.Random(seed)
    kept = [npc for npc in project.npcs if npc.locked and not npc.deleted]
    locked_ids = {npc.id for npc in kept}
    settlements = [r for r in project.layout.regions if not r.deleted and r.kind in ("settlement", "landmark")]
    fresh: list[NpcRec] = []
    for region in settlements:
        plan = PLANS.get(region.id, [("guard", 1), ("civilian", 2)] if region.kind == "settlement" else [])
        if region.id == "watch":
            plan = PLANS["watch"]
        slots = [(role, n) for role, n in plan]
        total = sum(n for _, n in slots) or 1
        index = 0
        for role, count in slots:
            for _ in range(count):
                angle = (index / total) * math.tau + rng.uniform(-0.2, 0.2)
                dist = region.radius * (0.15 if role in ("leader", "priest", "innkeeper") else rng.uniform(0.35, 0.85))
                x = region.x + math.cos(angle) * dist
                y = region.y + math.sin(angle) * dist
                z, wet = sample(project.terrain, x, y)
                if wet:
                    x, y = region.x, region.y
                    z, _ = sample(project.terrain, x, y)
                gender = 0 if rng.random() < 0.5 else 1
                if project.race.genders and gender not in project.race.genders:
                    gender = project.race.genders[0]
                npc_id = f"npc-{region.id}-{role}-{index}"
                if npc_id in locked_ids:
                    index += 1
                    continue
                fresh.append(NpcRec(
                    id=npc_id,
                    name=person(rng, project.race.brief),
                    title=TITLES.get(role, role),
                    role=role,
                    gender=gender,
                    x=round(x, 2),
                    y=round(y, 2),
                    z=round(z, 2),
                    orientation=round((angle + math.pi) % math.tau, 3),
                    level=region.level_min,
                    settlement_id=region.id,
                    rationale=(
                        f"{role} in {region.name}. "
                        + ("Near the center, where decisions are made." if role in ("leader", "priest") else
                           "Near the edge, watching the road." if role == "guard" else
                           "With the homes and the work, not standing in the road.")
                    ),
                    faction=35,
                    npcflag=ROLE_NPC_FLAGS.get(role, 1),
                ))
                index += 1
    project.npcs = kept + fresh
    civilians = sum(1 for n in project.npcs if n.role == "civilian" and not n.deleted)
    guards = sum(1 for n in project.npcs if n.role == "guard" and not n.deleted)
    project.reports["population"] = {
        "agent": "NPC and Population Designer",
        "count": len(project.npcs),
        "civilians": civilians,
        "guards": guards,
        "note": "Names are generated placeholders. They are not from NameGen.dbc.",
    }
    return project
