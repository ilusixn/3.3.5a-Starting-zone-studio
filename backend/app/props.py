"""Vegetation, buildings and storytelling marks.

Every row is a placement with a reason. None of them carry a gameobject or
doodad id, because those ids are not invented. The asset gate stays open
until a catalog entry is assigned.
"""

from __future__ import annotations

import math
import random

from .terrain import sample
from .wzsp import Project, PropRec

COVER = {
    "coastal": ("salt pine", "shore reed", "driftwood"),
    "forest": ("broadleaf", "underbrush", "standing stone"),
    "plains": ("grass clump", "lone tree", "field stone"),
    "mountain": ("pine", "scree", "cliff shrub"),
    "wetland": ("reed", "bog stump", "willow"),
    "cave": ("mushroom", "rock pillar", "dripstone"),
    "tundra": ("snow pine", "scrub", "boulder"),
    "volcanic": ("cinder rock", "ash brush", "obsidian shard"),
    "ruins": ("broken column", "weed", "rubble"),
    "jungle": ("canopy tree", "vine", "fern"),
    "desert": ("dry scrub", "sand rock", "dead tree"),
    "lake": ("reed", "willow", "smooth stone"),
}


def place(project: Project, seed: int = 1) -> Project:
    if project.layout.status != "approved":
        raise ValueError("Approve the layout before placing vegetation and buildings.")
    rng = random.Random(seed + 3)
    biome = project.race.biome if project.race.biome in COVER else "plains"
    species = COVER[biome]
    kept = [prop for prop in project.props if prop.locked and not prop.deleted]
    fresh: list[PropRec] = []
    for region in project.layout.regions:
        if region.deleted:
            continue
        if region.kind == "settlement":
            fresh.append(_building(project, region))
            fresh.extend(_cluster(project, region, species, rng, count=7, kind="vegetation"))
        elif region.kind == "wildlife":
            fresh.extend(_cluster(project, region, species, rng, count=10, kind="vegetation"))
        elif region.kind == "territory":
            fresh.append(PropRec(
                id=f"story-{region.id}",
                kind="story",
                name=f"Abandoned post at {region.name}",
                x=region.x - 12, y=region.y + 8,
                z=_z(project, region.x - 12, region.y + 8),
                rationale="A marker that someone held this ground before the current camp. It is a storytelling prop, not a quest object, and it has no gameobject entry yet.",
            ))
        elif region.kind == "danger":
            fresh.append(PropRec(
                id=f"story-{region.id}",
                kind="story",
                name=f"Old fight at {region.name}",
                x=region.x + 10, y=region.y - 6,
                z=_z(project, region.x + 10, region.y - 6),
                rationale="Debris at the edge of the stronghold so the last fight has a history. No gameobject entry is assigned.",
            ))
    project.props = kept + fresh
    project.reports["props"] = {
        "count": len(project.props),
        "unassigned": sum(1 for prop in project.props if prop.gameobject_entry is None),
        "note": "Species names are biome labels. They are not doodad file ids.",
    }
    return project


def _building(project, region) -> PropRec:
    return PropRec(
        id=f"building-{region.id}",
        kind="building",
        name=f"{region.name} hall",
        x=region.x, y=region.y,
        z=_z(project, region.x, region.y),
        rationale=(
            f"The main building of {region.name}, on the flattest point of that shelf, "
            "oriented toward the road. No WMO path is assigned until the asset catalog has one."
        ),
    )


def _cluster(project, region, species, rng, count, kind) -> list[PropRec]:
    rows = []
    for index in range(count):
        angle = rng.random() * math.tau
        dist = region.radius * rng.uniform(0.25, 0.95)
        x = region.x + math.cos(angle) * dist
        y = region.y + math.sin(angle) * dist
        name = species[index % len(species)]
        rows.append(PropRec(
            id=f"veg-{region.id}-{index}",
            kind=kind,
            name=name,
            x=round(x, 2), y=round(y, 2), z=_z(project, x, y),
            rationale=f"{name} in a cluster on {region.name}. Spacing follows the random cluster, not a grid. No doodad id is attached.",
        ))
    return rows


def _z(project, x, y) -> float:
    z, _ = sample(project.terrain, x, y)
    return round(z, 2)
