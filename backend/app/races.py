"""Race library.

Two id spaces are stored side by side and never merged:

- Dev Menu adapter ids, from client/DevMenu/DevMenu_CoA.lua. Names are not in that file.
- Historical RaceGuide allocation ids from CustomRacesCoa tag coa-custom-2.0.6.
  Those ids are not ChrRaces rows and are not adapter ids.

A ChrRaces.dbc import is a third source and is labeled as such.
"""

from __future__ import annotations

import json
from pathlib import Path

from .appearance import load_adapter

ALLOCATION = Path(__file__).resolve().parent / "data" / "raceguide_allocation.json"


def seed_library(existing: dict | None = None) -> dict:
    data = existing or {"races": []}
    races = list(data.get("races") or [])
    known = {(row.get("source"), row.get("race_id"), row.get("gender_key")) for row in races}
    adapter = load_adapter()
    for race_id, genders in sorted(adapter.items()):
        key = ("devmenu-adapter", race_id, None)
        if key in known:
            continue
        races.append({
            "race_id": race_id,
            "name": f"Dev Menu race {race_id}",
            "name_source": "placeholder",
            "source": "devmenu-adapter",
            "faction": "neutral",
            "biome": "plains",
            "genders": sorted(genders),
            "brief": "",
            "enemy_notes": "",
            "destination_city": "",
            "namespace_warning": "Id comes from the Dev Menu look adapter. It is not a RaceGuide allocation id.",
        })
    raw = json.loads(ALLOCATION.read_text(encoding="utf-8"))
    for slug, ids in raw["allocation"]["race_ids"].items():
        for race_id in ids:
            key = ("raceguide-allocation", int(race_id), slug)
            if key in known:
                continue
            races.append({
                "race_id": int(race_id),
                "name": slug,
                "name_source": "raceguide-slug",
                "source": "raceguide-allocation",
                "faction": "neutral",
                "biome": "plains",
                "genders": [0, 1],
                "brief": "",
                "enemy_notes": "",
                "destination_city": "",
                "namespace_warning": raw["warning"],
                "allocation_slug": slug,
            })
    data["races"] = races
    data["charsections"] = data.get("charsections") or []
    data["note"] = (
        "Dev Menu adapter ids and RaceGuide allocation ids are different namespaces. "
        "Do not copy a look from one onto the other."
    )
    return data


def adapter_ids() -> list[int]:
    return sorted(load_adapter())
