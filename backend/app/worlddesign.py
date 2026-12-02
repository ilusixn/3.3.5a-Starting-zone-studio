"""World Architect.

Placement follows the height grid: flat ground for settlements, low-slope
corridors for roads, and the far side of the map for the later campaign.
Levels come from the narrative stage, not from raw distance.
"""

from __future__ import annotations

import math
import random

from .terrain import grid_bounds, sample, slope
from .wzsp import Layout, Project, Region, Road

STAGES = (
    ("arrival", "Safe ground", 1, 2),
    ("explore", "Worked ground", 2, 4),
    ("conflict", "Disputed ground", 4, 6),
    ("escalate", "Enemy approach", 6, 8),
    ("crisis", "Stronghold approach", 8, 10),
)


def propose(project: Project, seed: int | None = None) -> Project:
    if project.layout.status == "approved" and any(r.locked for r in project.layout.regions):
        project.reports["world"] = {"skipped": "Approved locked regions were kept. Reject the layout to replace it."}
        return project
    grid = project.terrain
    if grid.width < 4:
        raise ValueError("The project has no terrain grid. Import a map or generate a design surface first.")
    rng = random.Random(seed if seed is not None else (project.race.race_id or 1) * 1009 + len(project.race.brief))
    minx, miny, maxx, maxy = grid_bounds(grid)
    race = project.race.name or "the people"
    brief = project.race.brief.strip()
    start = _flattest(grid, minx, miny, maxx, maxy, prefer="start")
    main = _flattest(grid, minx + (maxx - minx) * 0.25, miny + (maxy - miny) * 0.25,
                     minx + (maxx - minx) * 0.55, miny + (maxy - miny) * 0.6, prefer="main")
    hamlet = _flattest(grid, minx + (maxx - minx) * 0.15, miny + (maxy - miny) * 0.55,
                       minx + (maxx - minx) * 0.45, maxy * 0.9, prefer="hamlet")
    watch = _high_lookout(grid, minx, miny, maxx, maxy)
    far = (minx + (maxx - minx) * 0.82, miny + (maxy - miny) * 0.78)
    mid = (minx + (maxx - minx) * 0.62, miny + (maxy - miny) * 0.48)

    regions = [
        Region(id="start", kind="settlement", name=f"{race} landing", x=round(start[0], 2), y=round(start[1], 2),
               radius=55, level_min=1, level_max=2, biome=project.race.biome, stage="arrival",
               rationale="Flattest dry ground near the near edge. First camp, trainers and the level 1 quest givers go here, not in the wilds."),
        Region(id="main", kind="settlement", name=f"{race} holding", x=round(main[0], 2), y=round(main[1], 2),
               radius=80, level_min=2, level_max=5, biome=project.race.biome, stage="explore",
               rationale="Largest flat shelf inland of the landing. The main settlement, crafts and the chapter-two hub sit here because the slope stays low enough for roads and buildings."),
        Region(id="hamlet", kind="settlement", name="Outlying homes", x=round(hamlet[0], 2), y=round(hamlet[1], 2),
               radius=45, level_min=3, level_max=5, biome=project.race.biome, stage="explore",
               rationale="A smaller shelf off the main road. Workers and a secondary quest giver live here so the holding is not the only inhabited place."),
        Region(id="watch", kind="landmark", name="Watch height", x=round(watch[0], 2), y=round(watch[1], 2),
               radius=30, level_min=4, level_max=6, biome=project.race.biome, stage="conflict",
               rationale="A local high point with a view of the road. Scouts and the first warning of the conflict belong here."),
        Region(id="wildlife", kind="wildlife", name="Near wilds", x=round((start[0] + main[0]) / 2, 2), y=round((start[1] + hamlet[1]) / 2, 2),
               radius=70, level_min=1, level_max=3, biome=project.race.biome, stage="arrival",
               rationale="The belt between the landing and the holding. Neutral wildlife is introduced here, before any hostile camp."),
        Region(id="border", kind="territory", name="Disputed ground", x=round(mid[0], 2), y=round(mid[1], 2),
               radius=75, level_min=4, level_max=7, biome=project.race.biome, stage="conflict",
               rationale="Past the watch, where the brief's threat has a border. Camps here are the first organized enemies."),
        Region(id="stronghold", kind="danger", name="Far stronghold", x=round(far[0], 2), y=round(far[1], 2),
               radius=90, level_min=8, level_max=10, biome=project.race.biome, stage="crisis",
               rationale="The far corner, reached only along the road through the disputed ground. The level 8–10 confrontation is placed here so the early road stays clear."),
        Region(id="departure", kind="transport", name="Way out", x=round(start[0] + (main[0] - start[0]) * 0.2, 2),
               y=round(miny + 30, 2), radius=25, level_min=10, level_max=10, biome=project.race.biome, stage="crisis",
               rationale="Beside the landing, not inside a hostile territory. The level 10 departure uses this point so the player leaves from home ground."),
    ]
    roads = [
        _road(grid, "road-main", "Holding road", start, main, "Connects the landing to the holding along lower slope."),
        _road(grid, "road-hamlet", "Homes path", main, hamlet, "A short path to the outlying homes, not a second highway."),
        _road(grid, "road-border", "Border road", main, mid, "The only planned route into disputed ground. Patrols can use it; early quests do not have to."),
        _road(grid, "road-far", "Stronghold road", mid, far, "Continues the border road into the final territory."),
    ]
    summary = (
        f"Layout for {race} on a {project.race.biome} surface. "
        "Settlements are on the flattest shelves, the road runs landing → holding → border → stronghold, "
        "and wildlife sits between the first two settlements."
    )
    if brief:
        summary += " The story brief is kept for the quest and enemy pass; this proposal does not invent a second history."
    else:
        summary += " No story brief is stored yet, so settlement names stay structural until you write one."
    project.layout = Layout(status="proposed", summary=summary, regions=regions, roads=roads)
    project.reports["world"] = {
        "agent": "World Architect",
        "seed": seed,
        "regions": len(regions),
        "roads": len(roads),
        "summary": summary,
    }
    return project


def _flattest(grid, x0, y0, x1, y1, prefer: str) -> tuple[float, float]:
    best = None
    best_score = 1e9
    x = x0
    while x <= x1:
        y = y0
        while y <= y1:
            _, wet = sample(grid, x, y)
            s = slope(grid, x, y)
            score = s + (50 if wet else 0)
            if score < best_score:
                best_score = score
                best = (x, y)
            y += grid.cell * 2
        x += grid.cell * 2
    return best or ((x0 + x1) / 2, (y0 + y1) / 2)


def _high_lookout(grid, minx, miny, maxx, maxy) -> tuple[float, float]:
    best = (minx + (maxx - minx) * 0.5, miny + (maxy - miny) * 0.35)
    best_h = -1e9
    x = minx + (maxx - minx) * 0.35
    while x < minx + (maxx - minx) * 0.7:
        y = miny + (maxy - miny) * 0.2
        while y < miny + (maxy - miny) * 0.55:
            h, wet = sample(grid, x, y)
            if not wet and h > best_h and slope(grid, x, y) < 8:
                best_h = h
                best = (x, y)
            y += grid.cell * 3
        x += grid.cell * 3
    return best


def _road(grid, id_, name, a, b, rationale) -> Road:
    points = _route(grid, a, b)
    return Road(id=id_, name=name, points=[[round(p[0], 2), round(p[1], 2)] for p in points], rationale=rationale)


def _route(grid, a, b) -> list[tuple[float, float]]:
    """Greedy low-slope walk. Not a full navmesh; points are rejected when they step into steep cells."""
    points = [a]
    pos = a
    for _ in range(48):
        if math.hypot(b[0] - pos[0], b[1] - pos[1]) < grid.cell * 3:
            break
        best = None
        best_cost = 1e9
        for angle in range(0, 360, 30):
            rad = math.radians(angle)
            nxt = (pos[0] + math.cos(rad) * grid.cell * 4, pos[1] + math.sin(rad) * grid.cell * 4)
            toward = math.hypot(b[0] - nxt[0], b[1] - nxt[1])
            s = slope(grid, nxt[0], nxt[1])
            _, wet = sample(grid, nxt[0], nxt[1])
            cost = toward + s * 40 + (80 if wet else 0)
            if cost < best_cost:
                best_cost = cost
                best = nxt
        if best is None or best == pos:
            break
        points.append(best)
        pos = best
    points.append(b)
    return points
