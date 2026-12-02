"""Compare a project with the others already stored.

The check looks at story words, quest titles, camp archetypes and the order of
region kinds. It does not block a save. It reports the closest match.
"""

from __future__ import annotations

import re

from .wzsp import Project

_WORD = re.compile(r"[a-z]{4,}")


def compare(project: Project, others: list[Project]) -> dict:
    left = _features(project)
    scored = []
    for other in others:
        if other.id == project.id:
            continue
        right = _features(other)
        score = _jaccard(left["tokens"], right["tokens"])
        layout = _jaccard(left["shape"], right["shape"])
        scored.append({
            "id": other.id,
            "name": other.name,
            "race": other.race.name,
            "story": round(score, 3),
            "layout": round(layout, 3),
            "flag": score > 0.55 or layout > 0.9,
        })
    scored.sort(key=lambda row: row["story"] + row["layout"], reverse=True)
    flagged = [row for row in scored if row["flag"]]
    return {
        "closest": scored[:5],
        "flagged": flagged,
        "note": "A flag means the story wording or the region-kind sequence is close to another project. Technical reuse is expected; rewrite the brief, camps or landmarks if the zone would feel like a copy.",
    }


def _features(project: Project) -> dict:
    text = " ".join([
        project.race.brief,
        project.race.enemy_notes,
        " ".join(q.title for q in project.quests),
        " ".join(c.archetype for c in project.camps),
        " ".join(p.name for p in project.props if p.kind == "story"),
    ]).lower()
    tokens = set(_WORD.findall(text))
    shape = set(f"{region.kind}:{region.stage}" for region in project.layout.regions)
    return {"tokens": tokens, "shape": shape}


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / max(1, len(a | b))
