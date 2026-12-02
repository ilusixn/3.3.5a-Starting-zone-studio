"""Enemy Ecology and Encounter Director.

Slots are laid out first. A creature entry is written only when the imported
catalog has a row whose name contains a word from the user's own brief or
enemy notes, and whose level band fits the territory. Nothing is chosen just
because it exists in the database.
"""

from __future__ import annotations

import math
import random

from .names import _words
from .terrain import sample, slope
from .wzsp import CampRec, EncounterRec, PatrolRec, Project, SpawnRec, TerritoryRec

PULL_LIMIT = {1: 2, 2: 2, 3: 2, 4: 3, 5: 3, 6: 3, 7: 4, 8: 4, 9: 4, 10: 4}


def design(project: Project, catalog: list[dict], seed: int = 1) -> Project:
    if project.layout.status != "approved":
        raise ValueError("Approve the world layout before designing enemies.")
    rng = random.Random(seed + 17)
    keywords = list(dict.fromkeys(w.lower() for w in _words(project.race.brief + " " + project.race.enemy_notes)))
    biome = project.race.biome
    kept_camps = [c for c in project.camps if c.locked and not c.deleted]
    kept_spawns = [s for s in project.spawns if s.locked and not s.deleted]
    territories = []
    for region in project.layout.regions:
        if region.deleted or region.kind not in ("wildlife", "territory", "danger"):
            continue
        category = {"wildlife": "neutral-wildlife", "territory": "hostile-faction", "danger": "stronghold"}.get(region.kind, "hostile")
        reaction = "neutral" if region.kind == "wildlife" else "hostile"
        entry, name, aggro = _bind(catalog, keywords, biome, region.level_min, region.level_max, reaction)
        area = math.pi * region.radius * region.radius
        # Spacing uses the catalog detection range when we have one. Otherwise the
        # slot is still placed, and the aggro gate stays open until a creature is bound.
        spacing = max(12.0, aggro * 1.6 if aggro else 18.0)
        target = max(3, min(18, int(area / (spacing * spacing * 1.4))))
        if region.kind == "danger":
            target = min(target, 14)
        territories.append(TerritoryRec(
            id=f"ter-{region.id}",
            name=region.name,
            category=category,
            level_min=region.level_min,
            level_max=region.level_max,
            x=region.x, y=region.y, radius=region.radius,
            creature_entry=entry,
            creature_name=name,
            reaction=reaction,
            aggro_range=aggro or 0,
            density_per_1000=round(target / max(area, 1) * 1000, 3),
            target_count=target,
            rationale=(
                f"{category} on the approved {region.name} shelf, stage {region.stage}. "
                + (f"Bound to catalog entry {entry} ({name}) because its name matches the brief." if entry else
                   "No catalog creature matched the brief and this level band, so the slots stay unbound.")
            ),
        ))
    camps = list(kept_camps)
    spawns = list(kept_spawns)
    patrols: list[PatrolRec] = []
    encounters: list[EncounterRec] = []
    for territory in territories:
        if territory.category == "neutral-wildlife":
            spawns.extend(_scatter(project, territory, rng, group=1, category="neutral-wildlife"))
            continue
        camp = _camp(project, territory, rng)
        camps.append(camp)
        spawns.extend(_camp_population(project, camp, territory, rng))
        patrol = _patrol(project, camp, territory)
        patrols.append(patrol)
        encounters.append(EncounterRec(
            id=f"enc-{camp.id}",
            name=f"Clear {camp.name}",
            kind="camp" if territory.category != "stronghold" else "finale",
            territory_id=territory.id,
            camp_id=camp.id,
            level=territory.level_max,
            objective=camp.purpose,
            composition=f"{camp.population} occupants, archetype {camp.archetype}",
            success="The camp's leader is defeated and the road past it is usable.",
            failure="The player can leave along the road; nothing here is a scripted fail state.",
            rationale=camp.rationale,
        ))
    project.territories = territories
    project.camps = camps
    project.spawns = spawns
    project.patrols = [p for p in project.patrols if p.locked and not p.deleted] + patrols
    project.encounters = encounters
    risks = pull_risks(project)
    project.reports["ecology"] = {
        "agent": "Enemy Ecology & Encounter Director",
        "keywords": keywords,
        "territories": len(territories),
        "bound": sum(1 for t in territories if t.creature_entry),
        "unbound": sum(1 for t in territories if not t.creature_entry),
        "camps": len(project.camps),
        "spawns": len([s for s in project.spawns if not s.deleted]),
        "pull_warnings": risks,
        "note": "Creatures are bound only by a name match against your brief or enemy notes.",
    }
    return project


def _bind(catalog: list[dict], keywords: list[str], biome: str, lo: int, hi: int, reaction: str):
    best = None
    best_score = 0
    for row in catalog:
        if row.get("rejected"):
            continue
        name = str(row.get("name", "")).lower()
        score = 0
        for word in keywords:
            if word.lower() in name:
                score += 5
        row_reaction = (row.get("reaction") or "").lower()
        if reaction == "neutral" and row_reaction in ("neutral", "passive"):
            score += 2
        if reaction == "hostile" and row_reaction in ("hostile", "aggressive"):
            score += 2
        min_level = int(row.get("minlevel") or 0)
        max_level = int(row.get("maxlevel") or min_level)
        if max_level and (max_level < lo - 1 or min_level > hi + 1):
            score -= 3
        row_biome = (row.get("biome") or "").lower()
        if row_biome and row_biome != biome:
            score -= 4
        if score > best_score:
            best_score = score
            best = row
    if not best or best_score < 5:
        return None, "", 0.0
    aggro = float(best.get("detection_range") or 20)
    return int(best["entry"]), str(best.get("name") or ""), aggro


def _scatter(project, territory: TerritoryRec, rng: random.Random, group: int, category: str) -> list[SpawnRec]:
    placed = []
    spacing = max(14.0, territory.aggro_range * 1.5 if territory.aggro_range else 16)
    for index in range(territory.target_count):
        spot = _find_gap(project, territory, placed, spacing, rng)
        if spot is None:
            break
        z, _ = sample(project.terrain, spot[0], spot[1])
        placed.append(SpawnRec(
            id=f"sp-{territory.id}-{index}",
            territory_id=territory.id,
            catalog_entry=territory.creature_entry,
            creature_name=territory.creature_name,
            category=category,
            level=territory.level_min,
            x=round(spot[0], 2), y=round(spot[1], 2), z=round(z, 2),
            count=group,
            respawn_seconds=150 if category.startswith("neutral") else 90,
            wander=6 if category.startswith("neutral") else 0,
            reaction=territory.reaction,
            aggro_range=territory.aggro_range,
            rationale=f"Spaced at least {spacing:.0f} yards from the previous group in {territory.name}.",
        ))
    return placed


def _find_gap(project, territory, placed, spacing, rng, center=None, radius=None):
    cx = territory.x if center is None else center[0]
    cy = territory.y if center is None else center[1]
    rad = territory.radius if radius is None else radius
    for _ in range(40):
        ang = rng.random() * math.tau
        dist = rng.uniform(0, rad * 0.85)
        x = cx + math.cos(ang) * dist
        y = cy + math.sin(ang) * dist
        if slope(project.terrain, x, y) > 6:
            continue
        _, wet = sample(project.terrain, x, y)
        if wet and project.race.biome not in ("coastal", "wetland", "lake"):
            continue
        if any(math.hypot(x - s.x, y - s.y) < spacing for s in placed):
            continue
        if _blocks_road(project, x, y):
            continue
        return x, y
    return None


def slope(grid, x, y):
    from .terrain import slope as slope_fn
    return slope_fn(grid, x, y)


def _blocks_road(project, x, y) -> bool:
    for road in project.layout.roads:
        if road.deleted:
            continue
        for px, py in road.points:
            if math.hypot(px - x, py - y) < 8:
                return True
    for npc in project.npcs:
        if not npc.deleted and math.hypot(npc.x - x, npc.y - y) < 6:
            return True
    return False


def _camp(project, territory: TerritoryRec, rng: random.Random) -> CampRec:
    archetype = "stronghold" if territory.category == "stronghold" else "military"
    if "hunt" in (project.race.enemy_notes + project.race.brief).lower():
        archetype = "hunting"
    purpose = (
        "Holds the far end of the road and the last fight of the starting campaign."
        if territory.category == "stronghold"
        else "Watches the border road. Guards at the entrance, a leader inside, workers by the fire."
    )
    roles = [
        {"role": "entrance-guard", "count": 2},
        {"role": "leader", "count": 1},
        {"role": "worker", "count": 1},
        {"role": "patrol", "count": 1},
    ]
    if territory.category == "stronghold":
        roles.append({"role": "lookout", "count": 1})
    return CampRec(
        id=f"camp-{territory.id}",
        name=f"{territory.name} camp",
        territory_id=territory.id,
        purpose=purpose,
        archetype=archetype,
        level_min=territory.level_min,
        level_max=territory.level_max,
        x=territory.x, y=territory.y,
        radius=28 if territory.category != "stronghold" else 40,
        population=sum(int(role["count"]) for role in roles),
        rationale=purpose + " The camp sits on the approved territory center, off the road centerline.",
        roles=roles,
    )


def _camp_population(project, camp: CampRec, territory: TerritoryRec, rng) -> list[SpawnRec]:
    offsets = {
        "entrance-guard": (-camp.radius * 0.7, 0),
        "leader": (0, 4),
        "worker": (6, -4),
        "patrol": (camp.radius * 0.4, camp.radius * 0.4),
        "lookout": (0, camp.radius * 0.85),
    }
    spawns = []
    index = 0
    for role in camp.roles:
        for n in range(role["count"]):
            ox, oy = offsets.get(role["role"], (0, 0))
            x = camp.x + ox + n * 3
            y = camp.y + oy
            z, _ = sample(project.terrain, x, y)
            spawns.append(SpawnRec(
                id=f"sp-{camp.id}-{index}",
                territory_id=territory.id,
                camp_id=camp.id,
                catalog_entry=territory.creature_entry,
                creature_name=territory.creature_name,
                category="camp-" + role["role"],
                level=territory.level_max if role["role"] == "leader" else territory.level_min,
                x=round(x, 2), y=round(y, 2), z=round(z, 2),
                count=1,
                respawn_seconds=300 if role["role"] == "leader" else 120,
                reaction="hostile",
                aggro_range=territory.aggro_range,
                rationale=f"{role['role']} at {camp.name}. Entrance guards face the road; the leader is inset from the entrance.",
            ))
            index += 1
    return spawns


def _patrol(project, camp: CampRec, territory: TerritoryRec) -> PatrolRec:
    r = camp.radius
    points = [
        [round(camp.x - r, 2), round(camp.y, 2)],
        [round(camp.x, 2), round(camp.y + r, 2)],
        [round(camp.x + r, 2), round(camp.y, 2)],
        [round(camp.x, 2), round(camp.y - r, 2)],
    ]
    warnings = []
    for x, y in points:
        if slope(project.terrain, x, y) > 7:
            warnings.append(f"Waypoint ({x}, {y}) is steep. Move it before treating the path as walkable.")
    return PatrolRec(
        id=f"pat-{camp.id}",
        name=f"{camp.name} perimeter",
        kind="perimeter",
        territory_id=territory.id,
        points=points,
        pauses=[0, 2000, 0, 2000],
        speed="walk",
        rationale="A loop around the camp perimeter, pausing on two corners. It does not follow the player road.",
        warnings=warnings,
    )


def pull_risks(project: Project) -> list[dict]:
    hostile = [s for s in project.spawns if not s.deleted and s.reaction == "hostile"]
    warnings = []
    for spawn in hostile:
        reach = spawn.aggro_range or 20
        limit = PULL_LIMIT.get(spawn.level, 3)
        nearby = []
        for other in hostile:
            if other.id == spawn.id:
                continue
            if math.hypot(other.x - spawn.x, other.y - spawn.y) <= reach + (other.aggro_range or reach) * 0.25:
                nearby.append(other.id)
        if 1 + len(nearby) > limit:
            warnings.append({
                "spawn_id": spawn.id,
                "level": spawn.level,
                "can_pull": 1 + len(nearby),
                "limit": limit,
                "neighbors": nearby,
                "message": f"Standing on {spawn.id} can pull {1 + len(nearby)} hostile groups. The level {spawn.level} limit used here is {limit}.",
            })
    return warnings
