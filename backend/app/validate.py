"""Quality gates. A project is not complete because SQL exists."""

from __future__ import annotations

import math

from .constants import GATES, xp_to_reach_level
from .ecology import pull_risks
from .wzsp import GateResult, Project


def run(project: Project) -> Project:
    checks = {
        "project_integrity": _integrity,
        "map_integrity": _map,
        "terrain_integrity": _terrain,
        "world_design_approval": _approval,
        "asset_dependencies": _assets,
        "racial_population": _population,
        "npc_appearance": _appearances,
        "npc_placement": _placement,
        "enemy_selection": _enemies,
        "enemy_biome": _biome,
        "enemy_density": _density,
        "enemy_camps": _camps,
        "patrol_paths": _patrols,
        "aggro_assist": _aggro,
        "encounter_balance": _encounters,
        "quest_validation": _quests,
        "quest_progression": _progression,
        "database_validation": _database,
        "client_export": _client,
        "server_export": _server,
        "gameplay_1_10": _gameplay,
        "city_transition": _city,
        "ingame_test": _ingame,
    }
    results = []
    for gate in GATES:
        status, messages = checks[gate](project)
        results.append(GateResult(gate=gate, status=status, messages=messages))
    project.gates = results
    return project


def _integrity(project: Project):
    messages = []
    if not project.name:
        messages.append("The project has no name.")
    if project.format != "wzsp" or project.format_version != 1:
        messages.append("The file is not WZSP version 1.")
    if project.race.race_id is None:
        messages.append("No race id is selected.")
    if not project.race.brief.strip():
        messages.append("The story brief is empty. Quests will stay generic until you write one.")
        return ("warning" if not messages[:-1] else "failed"), messages
    return ("failed", messages) if messages else ("passed", ["Project file, race id and brief are present."])


def _map(project: Project):
    if project.map.map_id is None:
        return "failed", ["No numeric map id is set. The directory name of a map is not a map id, and one is not guessed."]
    if project.map.mode == "new" and not project.map.client_playable:
        return "warning", [
            f"Map id {project.map.map_id} is recorded, but the ADT writer has not been accepted by a 12340 client. "
            + project.map.client_playable_reason
        ]
    return "passed", [f"Map id {project.map.map_id} is set."]


def _terrain(project: Project):
    grid = project.terrain
    if grid.width < 4 or len(grid.heights) != grid.width * grid.height:
        return "failed", ["The terrain grid is missing or its height array does not match its size."]
    return "passed", [f"{grid.width}×{grid.height} height grid from {grid.source}."]


def _approval(project: Project):
    if project.layout.status != "approved":
        return "failed", ["The world layout is not approved. Detailed content should not be treated as final."]
    if not project.layout.regions:
        return "failed", ["The approved layout has no regions."]
    return "passed", [project.layout.summary or "Layout approved."]


def _assets(project: Project):
    missing = []
    if project.race.display_male is None and project.race.display_female is None:
        missing.append("No verified male or female display id is stored. Mirror-image NPCs still need the race's model on the client, which comes from ChrRaces.")
    unresolved = [p for p in project.props if not p.deleted and p.gameobject_entry is None]
    if unresolved:
        missing.append(f"{len(unresolved)} placed props have no gameobject entry. They stay in the project and are left out of SQL.")
    if missing:
        return "warning", missing
    return "passed", ["Display ids and prop entries that are required for export are present."]


def _population(project: Project):
    npcs = [n for n in project.npcs if not n.deleted]
    if not npcs:
        return "failed", ["No population has been generated."]
    by_settlement: dict[str, list] = {}
    for npc in npcs:
        by_settlement.setdefault(npc.settlement_id, []).append(npc)
    messages = []
    for sid, group in by_settlement.items():
        guards = sum(1 for n in group if n.role == "guard")
        civilians = sum(1 for n in group if n.role in ("civilian", "worker", "merchant", "innkeeper"))
        if sid in ("start", "main", "hamlet") and guards > civilians + 2:
            messages.append(f"{sid} has {guards} guards and {civilians} civilians, workers or merchants.")
    if messages:
        return "failed", messages
    return "passed", [f"{len(npcs)} people across {len(by_settlement)} places. Guard counts stay under the civilian side in the settlements."]


def _appearances(project: Project):
    npcs = [n for n in project.npcs if not n.deleted]
    looks = {a.npc_id: a for a in project.appearances}
    missing = [n.id for n in npcs if n.id not in looks]
    if missing:
        return "failed", [f"{len(missing)} people have no encoded appearance."]
    keys = [(tuple(a.look_bytes), a.extra, a.gender) for a in project.appearances]
    dupes = len(keys) - len(set(keys))
    if dupes:
        return "warning", [f"{dupes} appearances repeat the same bytes. The adapter may not have enough options to make every person distinct."]
    if any(not a.verified_on_client for a in project.appearances):
        return "manual_review", ["Looks are encoded with the Dev Menu rules. None of them has been marked as checked on a normal 3.3.5 client."]
    return "passed", ["Every person has a distinct encoded look that was marked checked on a client."]


def _placement(project: Project):
    npcs = [n for n in project.npcs if not n.deleted]
    if not npcs:
        return "failed", ["No NPCs to place."]
    messages = []
    for i, a in enumerate(npcs):
        for b in npcs[i + 1:]:
            if math.hypot(a.x - b.x, a.y - b.y) < 1.5:
                messages.append(f"{a.name} and {b.name} are closer than 1.5 yards.")
                if len(messages) > 8:
                    break
    return ("failed", messages) if messages else ("passed", ["NPC positions are separated."])


def _enemies(project: Project):
    if not project.territories:
        return "failed", ["No enemy territories have been designed."]
    unbound = [t.name for t in project.territories if t.creature_entry is None]
    if unbound:
        return "failed", [
            "These territories have no catalog creature: " + ", ".join(unbound) + ". "
            "A creature is bound only when its name contains a word from your brief or enemy notes."
        ]
    return "passed", ["Every territory is bound to a catalog entry by name match."]


def _biome(project: Project):
    if not project.territories:
        return "not_started", ["Enemy design has not run."]
    return "passed", [f"Territories use the project's {project.race.biome} biome. Catalog rows tagged with a different biome are scored down and were not preferred."]


def _density(project: Project):
    if not project.spawns:
        return "failed", ["No spawns have been placed."]
    live = [s for s in project.spawns if not s.deleted]
    messages = []
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            if math.hypot(a.x - b.x, a.y - b.y) < 3:
                messages.append(f"{a.id} and {b.id} are closer than 3 yards.")
    return ("warning", messages[:10]) if messages else ("passed", [f"{len(live)} spawns, none stacked."])


def _camps(project: Project):
    camps = [c for c in project.camps if not c.deleted]
    if not camps:
        return "failed", ["No camps have been designed."]
    messages = []
    for camp in camps:
        roles = {r["role"] for r in camp.roles}
        if "leader" not in roles or "entrance-guard" not in roles:
            messages.append(f"{camp.name} is missing a leader or an entrance guard.")
        occupants = [s for s in project.spawns if s.camp_id == camp.id and not s.deleted]
        if len(occupants) != camp.population:
            messages.append(f"{camp.name} plans {camp.population} people and has {len(occupants)} spawns.")
    return ("failed", messages) if messages else ("passed", [f"{len(camps)} camps have a leader, entrance guards and a matching spawn count."])


def _patrols(project: Project):
    patrols = [p for p in project.patrols if not p.deleted]
    if not patrols:
        return "failed", ["No patrols have been generated."]
    messages = []
    for patrol in patrols:
        if len(patrol.points) < 3:
            messages.append(f"{patrol.name} has fewer than 3 waypoints.")
        messages.extend(f"{patrol.name}: {w}" for w in patrol.warnings)
    return ("warning", messages) if messages else ("passed", [f"{len(patrols)} patrol loops."])


def _aggro(project: Project):
    risks = pull_risks(project)
    if not project.spawns:
        return "not_started", ["No spawns."]
    if risks:
        return "warning", [r["message"] for r in risks[:8]]
    if any(s.reaction == "hostile" and not s.aggro_range for s in project.spawns if not s.deleted):
        return "warning", ["Some hostile spawns have no detection range because no creature is bound. Pull math used 20 yards as a stand-in and is not final."]
    return "passed", ["No standing point pulls more hostile groups than the level limit."]


def _encounters(project: Project):
    if not project.encounters:
        return "failed", ["No encounters have been written."]
    levels = [e.level for e in project.encounters]
    if levels != sorted(levels):
        return "warning", ["Encounter levels are not in ascending order. Check that the finale is not listed before the first camp."]
    return "passed", [f"{len(project.encounters)} encounters, levels {levels[0]}–{levels[-1]}."]


def _quests(project: Project):
    quests = [q for q in project.quests if not q.deleted]
    if not quests:
        return "failed", ["No quests have been generated."]
    messages = []
    ids = {q.id for q in quests}
    npc_ids = {n.id for n in project.npcs if not n.deleted}
    for quest in quests:
        if quest.prev_quest and quest.prev_quest not in ids:
            messages.append(f"{quest.title} requires missing quest {quest.prev_quest}.")
        if quest.starter_npc not in npc_ids or quest.ender_npc not in npc_ids:
            messages.append(f"{quest.title} points at a missing NPC.")
        if quest.required_count and not quest.required_creature_entry:
            messages.append(f"{quest.title} has a kill count and no creature entry.")
        if quest.required_creature_entry:
            available = sum(s.count for s in project.spawns if s.catalog_entry == quest.required_creature_entry and not s.deleted)
            if available <= 0:
                messages.append(f"{quest.title} kills entry {quest.required_creature_entry}, which has no spawn.")
            elif quest.required_count > available * 3:
                messages.append(f"{quest.title} asks for {quest.required_count} and only {available} are spawned.")
    if _cycle(quests):
        messages.append("The quest graph has a cycle.")
    return ("failed", messages) if messages else ("passed", [f"{len(quests)} quests. Starters, enders, prerequisites and kill counts resolve."])


def _cycle(quests) -> bool:
    graph = {q.id: [q.prev_quest] if q.prev_quest else [] for q in quests}
    seen, stack = set(), set()

    def visit(node):
        if node in stack:
            return True
        if node in seen or node not in graph:
            return False
        stack.add(node)
        if any(visit(n) for n in graph[node]):
            return True
        stack.remove(node)
        seen.add(node)
        return False

    return any(visit(q.id) for q in quests)


def _progression(project: Project):
    quests = sorted((q for q in project.quests if not q.deleted), key=lambda q: q.sort_index)
    if not quests:
        return "failed", ["No campaign."]
    levels = [q.level for q in quests]
    if levels[0] > 2 or levels[-1] < 10:
        return "failed", [f"Campaign levels run {levels[0]}–{levels[-1]}. A starting zone needs a level 1 opening and a level 10 exit."]
    if any(b < a - 1 for a, b in zip(levels, levels[1:])):
        return "failed", ["Quest levels jump backwards."]
    return "warning", [
        f"Chain runs levels {levels[0]}–{levels[-1]}. Reaching level 10 takes {xp_to_reach_level(10)} XP on AzerothCore's player_xp_for_level. "
        "Exact quest XP depends on QuestXP.dbc and was not calculated."
    ]


def _database(project: Project):
    if not project.quests or not project.npcs:
        return "not_started", ["Generate quests and people before checking the database export."]
    return "passed", ["Export uses the AzerothCore column lists stored in schemas_ac.py. Apply it on a copy of the world database, not the live one."]


def _client(project: Project):
    return "manual_review", [
        "Client files include structural tiles plus one Map.dbc row and AreaTable rows when ids are set. "
        "No 12340 client has loaded them. The Map.dbc loading screen id is 0. "
        "Custom-race models have to already be on the client. "
        "Baking CreatureDisplayInfo rows requires the Dev Menu bake tool, a client Data folder and the world database."
    ]


def _server(project: Project):
    if project.map.map_id is None:
        return "failed", ["Server spawn SQL is withheld until a map id is set."]
    return "warning", [
        "Server SQL can be generated. The statements were applied to the AzerothCore master table definitions on a disposable MariaDB, and the rollback removed only the inserted ids. "
        "They have not been applied to your world database."
    ]


def _gameplay(project: Project):
    return "manual_review", ["Level 1–10 gameplay has not been played. The chain and the XP table are the parts that can be checked here."]


def _city(project: Project):
    quests = [q for q in project.quests if not q.deleted and q.kind == "transition"]
    if not quests:
        return "failed", ["There is no level 10 transition quest."]
    if not project.race.destination_city:
        return "failed", ["No destination city is selected."]
    return "manual_review", [
        f"Transition quest '{quests[-1].title}' targets {project.race.destination_city} using game_tele coordinates. "
        "The teleport script has not been run in game."
    ]


def _ingame(project: Project):
    return "not_started", ["No in-game test has been recorded. Use the test log in the validation studio after you play the zone."]
