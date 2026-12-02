"""AzerothCore world SQL and a structural client folder.

The SQL names only columns listed in schemas_ac.py. It deletes only the ids it
inserts. It does not connect to a database by itself.

Creature templates for friendly NPCs are copied from creature_template 68, the
Dev Menu outfit base. If that row is missing, the INSERT copies nothing.
Enemy spawns use catalog entries. Unbound spawns are omitted and named in the
manifest.
"""

from __future__ import annotations

from pathlib import Path

from .constants import (
    CAPITALS,
    DEFAULT_ID_BASES,
    OUTFIT_BASE_ENTRY,
    SMART_ACTION_FOLLOW,
    SMART_ACTION_TELEPORT,
    SMART_EVENT_ACCEPTED_QUEST,
    SMART_EVENT_REWARD_QUEST,
    SMART_SCRIPT_TYPE_CREATURE,
    SMART_TARGET_ACTION_INVOKER,
    UNIT_FLAG2_MIRROR_IMAGE,
)
from .dbc import area_rows, write_area_dbc, write_map_dbc
from .mapfmt import design_to_world, write_flat_adt, write_wdl_from_heights, write_wdt
from .schemas_ac import AC_COLUMNS, require_columns
from .wzsp import Project


def build(project: Project, bases: dict | None = None) -> dict[str, str]:
    ids = {**DEFAULT_ID_BASES, **(bases or {})}
    npcs = [npc for npc in project.npcs if not npc.deleted]
    quests = sorted((q for q in project.quests if not q.deleted), key=lambda q: q.sort_index)
    looks = {row.npc_id: row for row in project.appearances}
    for index, npc in enumerate(npcs):
        npc.entry = ids["creature_entry"] + index
        npc.guid = ids["creature_guid"] + index
    for index, quest in enumerate(quests):
        quest.entry = ids["quest"] + index
    bound = [spawn for spawn in project.spawns if not spawn.deleted and spawn.catalog_entry]
    for index, spawn in enumerate(bound):
        spawn.guid = ids["creature_guid"] + len(npcs) + index
    path_ids = []
    for spawn in bound:
        if _patrol_for(project, spawn):
            path_ids.append(ids["creature_guid"] + 5000 + len(path_ids))
    by_id = {npc.id: npc for npc in npcs}
    involved = {quest.starter_npc for quest in quests} | {quest.ender_npc for quest in quests}
    for npc in npcs:
        if npc.id in involved:
            npc.npcflag |= 2
    lines = [_header(project)]
    lines.append(_outfit_table())
    creature_ids = [npc.entry for npc in npcs if npc.entry]
    quest_ids = [q.entry for q in quests if q.entry]
    guid_ids = [npc.guid for npc in npcs if npc.guid] + [spawn.guid for spawn in bound if spawn.guid]
    lines.append(_deletes(creature_ids, quest_ids, guid_ids, path_ids))
    lines.append("-- Friendly NPC templates, cloned from creature_template "
                 f"{OUTFIT_BASE_ENTRY} (Dev Menu OUTFIT_BASE_ENTRY).")
    for npc in npcs:
        look = looks.get(npc.id)
        lines.append(_creature_template(npc, look))
        lines.append(_model_copy(npc.entry))
        if look:
            lines.append(_outfit(npc, look))
        lines.append(_gossip(npc, ids))
        lines.append(_text(npc, ids))
    if project.map.map_id is None:
        lines.append("-- Spawns omitted: the project has no numeric map id.")
    else:
        lines.append(f"-- Spawns on map {project.map.map_id}. zoneId and areaId use the project's values or 0.")
        for npc in npcs:
            lines.append(_spawn(project, npc, movement=0, path_id=0))
    script_rows = []
    script_seq: dict[int, int] = {}
    omitted_spawns = [spawn.id for spawn in project.spawns if not spawn.deleted and not spawn.catalog_entry]
    if project.map.map_id is not None:
        path_cursor = 0
        for spawn in bound:
            path_id = 0
            movement = 0
            patrol = _patrol_for(project, spawn)
            if patrol:
                path_id = path_ids[path_cursor]
                path_cursor += 1
                movement = 2
                lines.append(_waypoints(path_id, patrol, spawn.z))
            lines.append(_enemy_spawn(project, spawn, movement, path_id))
    for quest in quests:
        starter = by_id.get(quest.starter_npc)
        ender = by_id.get(quest.ender_npc)
        if not starter or not ender or starter.entry is None or ender.entry is None or quest.entry is None:
            continue
        lines.append(_quest(project, quest, starter, ender))
        lines.append(
            f"INSERT INTO creature_queststarter (id, quest) VALUES ({starter.entry}, {quest.entry});"
        )
        lines.append(
            f"INSERT INTO creature_questender (id, quest) VALUES ({ender.entry}, {quest.entry});"
        )
        if quest.kind == "escort":
            script_rows.append(_follow_script(starter.entry, quest.entry, script_seq))
        if quest.kind == "transition":
            script_rows.append(_teleport_script(project, starter.entry, quest.entry, script_seq))
    if script_rows:
        lines.append("\n".join(script_rows))
    if project.map.map_id is not None and project.map.zone_id is not None and project.race.race_id is not None:
        lines.append(_createinfo(project))
    else:
        lines.append("-- playercreateinfo omitted. It is written only when race id, map id and zone id are all set. Class 10 and other non-3.3.5 classes are never written.")
    manifest = {
        "omitted_unbound_spawns": omitted_spawns,
        "creature_entries": creature_ids,
        "quest_entries": quest_ids,
        "allowable_races": "0. Race ids above 31 cannot be expressed in the 32-bit AllowableRaces mask. Confirm on your core that 0 means unrestricted.",
        "map_id": project.map.map_id,
        "client_playable": project.map.client_playable,
    }
    sql = "\n".join(lines) + "\n"
    rollback = _rollback(creature_ids, quest_ids, guid_ids, path_ids, project)
    return {"world.sql": sql, "rollback.sql": rollback, "manifest": _manifest(manifest)}


def write_client(project: Project, folder: Path) -> list[str]:
    """Write structural WDT/ADT/WDL for a new map. Not a client-verified patch."""
    folder.mkdir(parents=True, exist_ok=True)
    name = _map_dir(project)
    world = folder / "World" / "Maps" / name
    world.mkdir(parents=True, exist_ok=True)
    grid = project.terrain
    tiles = []
    if grid.width >= 16 and grid.height >= 16:
        tiles_x = min(4, grid.width // 16)
        tiles_y = min(4, grid.height // 16)
        for ty in range(tiles_y):
            for tx in range(tiles_x):
                heights = []
                for cy in range(16):
                    row = []
                    for cx in range(16):
                        index = (ty * 16 + cy) * grid.width + (tx * 16 + cx)
                        row.append(grid.heights[index] if index < len(grid.heights) else 0.0)
                    heights.append(row)
                blob = write_flat_adt(tx, ty, base_z=0, heights=heights, area_id=project.map.area_id or 0)
                (world / f"{name}_{tx}_{ty}.adt").write_bytes(blob)
                tiles.append((tx, ty, heights[8][8]))
    (world / f"{name}.wdt").write_bytes(write_wdt([(t[0], t[1]) for t in tiles]))
    (world / f"{name}.wdl").write_bytes(write_wdl_from_heights(tiles))
    notes = [
        "These ADT, WDT and WDL files were written by World Zone Studio's structural writer.",
        "Each ADT has an MCIN table whose offsets point at the 256 MCNK chunks, and each chunk",
        "stores its height in the middle position float. No 3.3.5.12340 client has loaded them.",
        "SQL spawns use the same world axes: design (0, 0) is the northwest corner of tile 0,0.",
        "These files are not an MPQ patch. Custom race models and baked displays are separate.",
        f"Map directory name: {name}.",
    ]
    if project.map.map_id is None:
        notes.append("Map.dbc was not written. The project has no numeric map id.")
    else:
        dbc = folder / "DBFilesClient"
        dbc.mkdir(parents=True, exist_ok=True)
        zone = project.map.zone_id or project.map.area_id or 0
        display = project.name or name
        (dbc / "Map.dbc").write_bytes(write_map_dbc(project.map.map_id, name, display, zone))
        notes.append(
            f"DBFilesClient/Map.dbc has one row for map {project.map.map_id}, directory {name}. "
            "The loading screen id is 0, so the client still needs a LoadingScreens.dbc id before this row is finished. "
            "The expansion field is 2 (Wrath). The entrance map is -1."
        )
        rows = area_rows(project)
        if rows:
            (dbc / "AreaTable.dbc").write_bytes(write_area_dbc(rows))
            bits = ", ".join(str(row[0]) for row in rows)
            notes.append(
                f"DBFilesClient/AreaTable.dbc uses area bits {bits}, the same numbers as the area ids. "
                "Each bit has to be free in the client's existing AreaTable, and a bit above 4095 is unreliable on 3.3.5. "
                "Sound, music, liquid and light ids are 0."
            )
        else:
            notes.append("AreaTable.dbc was not written. Set a zone id or an area id first.")
    note = folder / "CLIENT_README.txt"
    note.write_text("\n".join(notes) + "\n", encoding="utf-8")
    return [str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file()]


def _header(project: Project) -> str:
    return "\n".join([
        "-- World Zone Studio export",
        f"-- Project: {project.name} ({project.id}) revision {project.revision}",
        "-- Target columns: AzerothCore data/sql/base/db_world, as listed in backend/app/schemas_ac.py.",
        "-- Apply this file to a copy of the world database. Do not point it at a live realm.",
        "-- AllowableRaces is written as 0. A 32-bit mask cannot select race ids above 31.",
        "-- Confirm on your core that 0 means the quest is not race-masked.",
        "-- Spawn coordinates are world space. Design (0, 0) is the northwest corner of tile 0,0.",
        "-- +design x is south, +design y is east. Capital teleports are already game_tele world coordinates.",
        "SET NAMES utf8mb4;",
    ])


def _outfit_table() -> str:
    return """
CREATE TABLE IF NOT EXISTS `coa_npc_outfit` (
  `entry` int unsigned NOT NULL,
  `outfit` varchar(600) NOT NULL,
  `comment` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`entry`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip()


def _deletes(creatures, quests, guids, paths) -> str:
    parts = ["-- Removes only the ids inserted below."]
    if creatures:
        listing = _in(creatures)
        parts.append(f"DELETE FROM coa_npc_outfit WHERE entry IN ({listing});")
        parts.append(f"DELETE FROM creature_template_model WHERE CreatureID IN ({listing});")
        parts.append(f"DELETE FROM creature_template WHERE entry IN ({listing});")
        parts.append(f"DELETE FROM gossip_menu WHERE MenuID IN ({listing});")
        parts.append(f"DELETE FROM npc_text WHERE ID IN ({listing});")
        parts.append(f"DELETE FROM creature_text WHERE CreatureID IN ({listing});")
        parts.append(f"DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN ({listing});")
    if guids:
        parts.append(f"DELETE FROM creature_addon WHERE guid IN ({_in(guids)});")
        parts.append(f"DELETE FROM creature WHERE guid IN ({_in(guids)});")
    if quests:
        listing = _in(quests)
        parts.append(f"DELETE FROM creature_queststarter WHERE quest IN ({listing});")
        parts.append(f"DELETE FROM creature_questender WHERE quest IN ({listing});")
        parts.append(f"DELETE FROM quest_template_addon WHERE ID IN ({listing});")
        parts.append(f"DELETE FROM quest_template WHERE ID IN ({listing});")
    if paths:
        parts.append(f"DELETE FROM waypoint_data WHERE id IN ({_in(paths)});")
    return "\n".join(parts)


def _creature_template(npc, look) -> str:
    overrides = {
        "entry": str(npc.entry),
        "name": _q(npc.name[:100]),
        "subname": _q((npc.title or "")[:100]),
        "minlevel": str(npc.level),
        "maxlevel": str(npc.level),
        "exp": "2",
        "faction": str(npc.faction),
        "npcflag": str(npc.npcflag),
        "unit_flags2": f"(unit_flags2 | {UNIT_FLAG2_MIRROR_IMAGE})",
        "gossip_menu_id": str(npc.entry),
        "AIName": _q("SmartAI" if npc.npcflag & 2 or npc.role in ("quest-giver", "leader") else ""),
        "ScriptName": _q(""),
    }
    return _clone("creature_template", "entry", OUTFIT_BASE_ENTRY, overrides)


def _model_copy(entry: int) -> str:
    cols = list(AC_COLUMNS["creature_template_model"])
    require_columns("creature_template_model", cols)
    select = []
    for col in cols:
        select.append(str(entry) if col == "CreatureID" else f"`{col}`")
    names = ", ".join(f"`{c}`" for c in cols)
    return (
        f"INSERT INTO creature_template_model ({names}) "
        f"SELECT {', '.join(select)} FROM creature_template_model WHERE CreatureID = {OUTFIT_BASE_ENTRY};"
    )


def _outfit(npc, look) -> str:
    require_columns("coa_npc_outfit", ["entry", "outfit", "comment"])
    return (
        "INSERT INTO coa_npc_outfit (entry, outfit, comment) VALUES ("
        f"{npc.entry}, {_q(look.outfit)}, {_q(npc.name[:80])});"
    )


def _gossip(npc, ids) -> str:
    require_columns("gossip_menu", ["MenuID", "TextID"])
    return f"INSERT INTO gossip_menu (MenuID, TextID) VALUES ({npc.entry}, {npc.entry});"


def _text(npc, ids) -> str:
    cols = list(AC_COLUMNS["npc_text"])
    require_columns("npc_text", cols)
    values = []
    for col in cols:
        if col == "ID":
            values.append(str(npc.entry))
        elif col == "text0_0":
            values.append(_q(f"{npc.name} waits here. {npc.rationale[:240]}"))
        elif col == "Probability0":
            values.append("1")
        elif col.startswith("text") or col.startswith("em"):
            values.append("''" if col.startswith("text") else "0")
        else:
            values.append("0")
    names = ", ".join(f"`{c}`" for c in cols)
    return f"INSERT INTO npc_text ({names}) VALUES ({', '.join(values)});"


def _spawn(project, npc, movement, path_id) -> str:
    return _creature_row(
        guid=npc.guid, entry=npc.entry, project=project, x=npc.x, y=npc.y, z=npc.z,
        orientation=npc.orientation, respawn=120, wander=0, movement=movement,
        npcflag=npc.npcflag, comment=npc.name, path_id=path_id,
    )


def _enemy_spawn(project, spawn, movement, path_id) -> str:
    row = _creature_row(
        guid=spawn.guid, entry=spawn.catalog_entry, project=project,
        x=spawn.x, y=spawn.y, z=spawn.z, orientation=0,
        respawn=spawn.respawn_seconds, wander=spawn.wander, movement=movement,
        npcflag=0, comment=spawn.creature_name or spawn.id, path_id=path_id,
    )
    return row


def _creature_row(guid, entry, project, x, y, z, orientation, respawn, wander, movement, npcflag, comment, path_id) -> str:
    cols = [
        "guid", "id1", "id2", "id3", "map", "zoneId", "areaId", "spawnMask", "phaseMask",
        "equipment_id", "position_x", "position_y", "position_z", "orientation",
        "spawntimesecs", "wander_distance", "currentwaypoint", "curhealth", "curmana",
        "MovementType", "npcflag", "unit_flags", "dynamicflags", "ScriptName", "VerifiedBuild", "CreateObject", "Comment",
    ]
    require_columns("creature", cols)
    zone = project.map.zone_id or 0
    area = project.map.area_id or 0
    wx, wy, wz = design_to_world(x, y, z)
    values = {
        "guid": guid, "id1": entry, "id2": 0, "id3": 0, "map": project.map.map_id,
        "zoneId": zone, "areaId": area, "spawnMask": 1, "phaseMask": 1, "equipment_id": 0,
        "position_x": round(wx, 4), "position_y": round(wy, 4), "position_z": round(wz, 4),
        "orientation": round(orientation, 4), "spawntimesecs": int(respawn),
        "wander_distance": wander, "currentwaypoint": 0, "curhealth": 1, "curmana": 0,
        "MovementType": movement, "npcflag": npcflag, "unit_flags": 0, "dynamicflags": 0,
        "ScriptName": _q(""), "VerifiedBuild": 0, "CreateObject": 0, "Comment": _q(str(comment)[:80]),
    }
    sql = _insert("creature", cols, [values[c] if isinstance(values[c], str) else str(values[c]) for c in cols])
    if path_id:
        require_columns("creature_addon", ["guid", "path_id", "mount", "bytes1", "bytes2", "emote", "visibilityDistanceType", "auras"])
        sql += (
            "\nINSERT INTO creature_addon (guid, path_id, mount, bytes1, bytes2, emote, visibilityDistanceType, auras) VALUES ("
            f"{guid}, {path_id}, 0, 0, 0, 0, 0, '');"
        )
    return sql


def _waypoints(path_id: int, patrol, z: float) -> str:
    cols = ["id", "point", "position_x", "position_y", "position_z", "orientation", "delay", "move_type"]
    require_columns("waypoint_data", cols)
    rows = []
    for index, (x, y) in enumerate(patrol.points, start=1):
        delay = patrol.pauses[index - 1] if index - 1 < len(patrol.pauses) else 0
        wx, wy, wz = design_to_world(x, y, z)
        values = [str(path_id), str(index), str(round(wx, 4)), str(round(wy, 4)), str(round(wz, 4)), "0", str(int(delay)), "0"]
        rows.append(_insert("waypoint_data", cols, values))
    return "\n".join(rows)


def _quest(project, quest, starter, ender) -> str:
    prev_id = _quest_entry(project, quest.prev_quest)
    next_id = _quest_entry(project, quest.next_quest)
    creature = quest.required_creature_entry or 0
    count = quest.required_count if creature else 0
    cols = list(AC_COLUMNS["quest_template"])
    require_columns("quest_template", cols)
    text_columns = {
        "LogTitle", "LogDescription", "QuestDescription", "AreaDescription",
        "QuestCompletionLog", "ObjectiveText1", "ObjectiveText2", "ObjectiveText3", "ObjectiveText4",
    }
    values = {col: "''" if col in text_columns else "0" for col in cols}
    values.update({
        "ID": str(quest.entry),
        "QuestType": "0",
        "QuestLevel": str(quest.level),
        "MinLevel": str(quest.min_level),
        "QuestSortID": str(project.map.zone_id or 0),
        "RewardXPDifficulty": str(quest.xp_difficulty),
        "RewardMoney": str(quest.money_copper),
        "AllowableRaces": "0",
        "LogTitle": _q(quest.title[:200]),
        "LogDescription": _q(quest.objective[:400]),
        "QuestDescription": _q(quest.text[:2000]),
        "QuestCompletionLog": _q(quest.completion[:400]),
        "RequiredNpcOrGo1": str(creature),
        "RequiredNpcOrGoCount1": str(count),
        "ObjectiveText1": _q(quest.objective[:200]) if count else "''",
        "VerifiedBuild": "0",
    })
    quest_sql = _insert("quest_template", cols, [values[c] for c in cols])
    addon_cols = ["ID", "PrevQuestID", "NextQuestID", "ExclusiveGroup", "SpecialFlags"]
    require_columns("quest_template_addon", addon_cols)
    # The addon table has more required columns. Fill every verified column.
    addon_all = list(AC_COLUMNS["quest_template_addon"])
    addon_values = {col: "0" for col in addon_all}
    addon_values["ID"] = str(quest.entry)
    addon_values["PrevQuestID"] = str(prev_id)
    addon_values["NextQuestID"] = str(next_id)
    addon_sql = _insert("quest_template_addon", addon_all, [addon_values[c] for c in addon_all])
    return quest_sql + "\n" + addon_sql


def _follow_script(entry: int, quest_entry: int, seq: dict[int, int]) -> str:
    # Distance 3, angle 0, no end-creature credit. The player turns the quest in.
    return _smart(
        entry, _next(seq, entry), SMART_EVENT_ACCEPTED_QUEST, quest_entry,
        SMART_ACTION_FOLLOW, [3, 0, 0, 0, 0, 0], SMART_TARGET_ACTION_INVOKER,
        f"On accept of {quest_entry}, follow the player at 3 yards",
    )


def _teleport_script(project, entry: int, quest_entry: int, seq: dict[int, int]) -> str:
    city = _capital(project.race.destination_city)
    return _smart(
        entry, _next(seq, entry), SMART_EVENT_REWARD_QUEST, quest_entry,
        SMART_ACTION_TELEPORT, [city["map"], 0, 0, 0, 0, 0], SMART_TARGET_ACTION_INVOKER,
        f"On reward of {quest_entry}, teleport the player to {city['name']}",
        x=city["x"], y=city["y"], z=city["z"], o=city["o"],
    )


def _smart(entry, script_id, event, quest_entry, action, params, target, comment, x=0, y=0, z=0, o=0) -> str:
    cols = list(AC_COLUMNS["smart_scripts"])
    require_columns("smart_scripts", cols)
    values = {col: "0" for col in cols}
    values.update({
        "entryorguid": str(entry),
        "source_type": str(SMART_SCRIPT_TYPE_CREATURE),
        "id": str(script_id),
        "link": "0",
        "event_type": str(event),
        "event_phase_mask": "0",
        "event_chance": "100",
        "event_flags": "0",
        "event_param1": str(quest_entry),
        "action_type": str(action),
        "action_param1": str(params[0]),
        "action_param2": str(params[1]),
        "action_param3": str(params[2]),
        "action_param4": str(params[3]),
        "action_param5": str(params[4]),
        "action_param6": str(params[5]),
        "target_type": str(target),
        "target_x": str(x),
        "target_y": str(y),
        "target_z": str(z),
        "target_o": str(o),
        "comment": _q(comment[:200]),
    })
    return _insert("smart_scripts", cols, [values[c] for c in cols])


def _createinfo(project) -> str:
    city_note = project.race.destination_city
    start = next((r for r in project.layout.regions if r.id == "start"), None)
    if start is None:
        return "-- playercreateinfo omitted: no start region."
    race_id = int(project.race.race_id)
    map_id = int(project.map.map_id)
    if race_id <= 11:
        return (
            "-- playercreateinfo omitted. Races 1 through 11 already have a stock warrior start, "
            "and the primary key is race plus class, so a new row would replace it."
        )
    if race_id > 255 or map_id > 65535:
        return (
            "-- playercreateinfo omitted. AzerothCore master stores race as tinyint unsigned "
            "and map as smallint unsigned."
        )
    cols = list(AC_COLUMNS["playercreateinfo"])
    require_columns("playercreateinfo", cols)
    from .terrain import sample
    z, _ = sample(project.terrain, start.x, start.y)
    wx, wy, wz = design_to_world(start.x, start.y, z)
    # The primary key is race+class. Re-applying the file has to remove the previous row first.
    delete = f"DELETE FROM playercreateinfo WHERE race = {race_id} AND class = 1;"
    values = {
        "race": str(project.race.race_id),
        "class": "1",
        "map": str(project.map.map_id),
        "zone": str(project.map.zone_id),
        "position_x": str(round(wx, 4)),
        "position_y": str(round(wy, 4)),
        "position_z": str(round(wz, 4)),
        "orientation": "0",
    }
    sql = _insert("playercreateinfo", cols, [values[c] for c in cols])
    return (
        f"-- One warrior (class 1) create-info row. Other classes are omitted until you list ones that exist on 3.3.5.\n"
        f"-- Destination city {city_note} is a quest teleport, not this row.\n"
        f"-- race is a tinyint on AzerothCore master, so ids above 255 cannot be written.\n"
        + delete + "\n" + sql
    )


def _clone(table: str, key: str, source_id: int, overrides: dict[str, str]) -> str:
    cols = list(AC_COLUMNS[table])
    require_columns(table, cols)
    select = []
    for col in cols:
        if col in overrides:
            select.append(f"{overrides[col]} AS `{col}`")
        else:
            select.append(f"`{col}`")
    names = ", ".join(f"`{c}`" for c in cols)
    return (
        f"INSERT INTO {table} ({names}) SELECT {', '.join(select)} "
        f"FROM {table} WHERE {key} = {source_id};"
    )


def _insert(table: str, cols: list[str], values: list[str]) -> str:
    require_columns(table, cols)
    names = ", ".join(f"`{c}`" for c in cols)
    return f"INSERT INTO {table} ({names}) VALUES ({', '.join(values)});"


def _rollback(creatures, quests, guids, paths, project) -> str:
    lines = ["-- Deletes the rows inserted by world.sql. Does not touch any other id.", _deletes(creatures, quests, guids, paths)]
    if paths:
        lines.append(f"DELETE FROM waypoint_data WHERE id IN ({_in(paths)});")
    race_id = project.race.race_id
    if race_id and project.map.map_id and project.map.zone_id and 11 < int(race_id) <= 255 and int(project.map.map_id) <= 65535:
        lines.append(f"DELETE FROM playercreateinfo WHERE race = {int(race_id)} AND class = 1;")
    return "\n".join(lines) + "\n"


def _manifest(data: dict) -> str:
    import json
    return json.dumps(data, indent=2)


def _quest_entry(project, quest_id: str) -> int:
    if not quest_id:
        return 0
    quest = next((q for q in project.quests if q.id == quest_id), None)
    return quest.entry or 0 if quest else 0


def _patrol_for(project, spawn):
    if "patrol" not in spawn.category:
        return None
    return next((p for p in project.patrols if p.territory_id == spawn.territory_id and not p.deleted), None)


def _next(seq: dict[int, int], entry: int) -> int:
    seq[entry] = seq.get(entry, -1) + 1
    return seq[entry]


def _in(values) -> str:
    return ", ".join(str(int(v)) for v in values)


def _q(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def _capital(name: str) -> dict:
    key = (name or "").strip().lower().replace(" ", "-")
    if key in CAPITALS:
        return CAPITALS[key]
    for row in CAPITALS.values():
        if row["name"].lower() == (name or "").strip().lower():
            return row
    known = ", ".join(sorted(CAPITALS))
    raise ValueError(f"No game_tele coordinates are stored for {name!r}. Known capitals: {known}.")


def _map_dir(project: Project) -> str:
    raw = project.map.map_name or f"wzs{project.map.map_id or 0}"
    cleaned = "".join(ch for ch in raw if ch.isalnum() or ch in ("_",))
    return cleaned or "wzsmap"


def write_export(project: Project, folder: Path, bases: dict | None = None) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    files = build(project, bases)
    (folder / "world.sql").write_text(files["world.sql"], encoding="utf-8")
    (folder / "rollback.sql").write_text(files["rollback.sql"], encoding="utf-8")
    (folder / "manifest.json").write_text(files["manifest"], encoding="utf-8")
    client_files = write_client(project, folder / "client")
    report = {
        "sql": "world.sql",
        "rollback": "rollback.sql",
        "client_files": client_files,
        "manifest": files["manifest"],
    }
    (folder / "EXPORT.txt").write_text(
        "world.sql is the server export. rollback.sql removes only those ids.\n"
        "client/ holds structural map files. They are not a tested 12340 patch.\n"
        "Apply SQL on a copy of the world database.\n",
        encoding="utf-8",
    )
    return report
