"""Verified constants. Each value names the file it came from."""

from __future__ import annotations

# AzerothCore data/sql/base/db_world/player_xp_for_level.sql
# Experience required to gain the NEXT level while you are at `level`.
XP_TO_NEXT: dict[int, int] = {
    1: 400, 2: 900, 3: 1400, 4: 2100, 5: 2800, 6: 3600, 7: 4500, 8: 5400, 9: 6500, 10: 7600,
}

def xp_to_reach_level(target: int) -> int:
    return sum(XP_TO_NEXT[level] for level in range(1, target))

# AzerothCore data/sql/base/db_world/game_tele.sql
# Tuple is (map, x, y, z, orientation) from columns position_x, position_y, position_z, orientation, map.
CAPITALS: dict[str, dict] = {
    "stormwind": {"name": "Stormwind", "faction": "alliance", "map": 0, "x": -8833.38, "y": 628.628, "z": 94.0066, "o": 1.06535, "tele_name": "Stormwind"},
    "ironforge": {"name": "Ironforge", "faction": "alliance", "map": 0, "x": -4918.88, "y": -940.406, "z": 501.564, "o": 5.42347, "tele_name": "Ironforge"},
    "darnassus": {"name": "Darnassus", "faction": "alliance", "map": 1, "x": 9949.56, "y": 2284.21, "z": 1341.4, "o": 1.59587, "tele_name": "Darnassus"},
    "exodar": {"name": "The Exodar", "faction": "alliance", "map": 530, "x": -3965.7, "y": -11653.6, "z": -138.844, "o": 0.852154, "tele_name": "TheExodar"},
    "orgrimmar": {"name": "Orgrimmar", "faction": "horde", "map": 1, "x": 1629.85, "y": -4373.64, "z": 31.5573, "o": 3.69762, "tele_name": "Orgrimmar"},
    "undercity": {"name": "Undercity", "faction": "horde", "map": 0, "x": 1584.14, "y": 240.308, "z": -52.1534, "o": 0.041793, "tele_name": "Undercity"},
    "thunder-bluff": {"name": "Thunder Bluff", "faction": "horde", "map": 1, "x": -1277.37, "y": 124.804, "z": 131.287, "o": 5.22274, "tele_name": "ThunderBluff"},
    "silvermoon": {"name": "Silvermoon City", "faction": "horde", "map": 530, "x": 9487.69, "y": -7279.2, "z": 14.2866, "o": 6.16478, "tele_name": "SilvermoonCity"},
}

# src/server/game/Entities/Unit/UnitDefines.h
UNIT_NPC_FLAG_GOSSIP = 0x00000001
UNIT_NPC_FLAG_QUESTGIVER = 0x00000002
UNIT_NPC_FLAG_TRAINER = 0x00000010
UNIT_NPC_FLAG_VENDOR = 0x00000080
UNIT_NPC_FLAG_REPAIR = 0x00001000
UNIT_NPC_FLAG_FLIGHTMASTER = 0x00002000
UNIT_NPC_FLAG_INNKEEPER = 0x00010000
UNIT_FLAG2_MIRROR_IMAGE = 0x00000010

# src/server/game/AI/SmartScripts/SmartScriptMgr.h
SMART_EVENT_AGGRO = 4
SMART_EVENT_ACCEPTED_QUEST = 19
SMART_EVENT_REWARD_QUEST = 20
SMART_EVENT_GOSSIP_SELECT = 62
SMART_EVENT_FOLLOW_COMPLETED = 65
SMART_ACTION_TALK = 1
SMART_ACTION_FOLLOW = 29
SMART_ACTION_TELEPORT = 62
# SmartScriptMgr.h: FOLLOW params are distance, angle, end creature entry, credit, credit type, alive state.
# TELEPORT action_param1 is mapID. SmartScript.cpp sends the player to target_x/y/z/o.
SMART_ACTION_CLOSE_GOSSIP = 72
SMART_TARGET_SELF = 1
SMART_TARGET_ACTION_INVOKER = 7
SMART_TARGET_POSITION = 8
SMART_SCRIPT_TYPE_CREATURE = 0

# Dev Menu src/DevMenu.cpp
# CLONE_FIRST = 9980001. Quest ids used by the menu are 9990001-9999999.
# World Zone Studio stays underneath those ranges. All of these are settings, not schema.
DEFAULT_ID_BASES = {
    "creature_entry": 9_970_001,
    "quest": 9_960_001,
    "gossip_menu": 9_960_001,
    "npc_text": 9_960_001,
    "creature_text": 17_000_001,
    "creature_guid": 19_000_001,
    "gameobject_guid": 19_000_001,
}

# DevMenu.cpp: constexpr uint32 OUTFIT_BASE_ENTRY = 68;
OUTFIT_BASE_ENTRY = 68
OUTFIT_ARMOR_SLOTS = (
    "head", "shoulders", "body", "chest", "waist", "legs", "feet", "wrists", "hands", "back", "tabard",
)
OUTFIT_WEAPON_SLOTS = ("mainhand", "offhand", "ranged")

# Faction template 35 is what DevMenu.cpp writes onto the outfit preview
# ("faction = 35"). It is the stock friendly-to-all template, not a custom faction.
FRIENDLY_FACTION = 35

ROLE_NPC_FLAGS = {
    "leader": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_QUESTGIVER,
    "quest-giver": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_QUESTGIVER,
    "guard": UNIT_NPC_FLAG_GOSSIP,
    "civilian": UNIT_NPC_FLAG_GOSSIP,
    "merchant": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_VENDOR,
    "blacksmith": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_REPAIR | UNIT_NPC_FLAG_VENDOR,
    "hunter": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_QUESTGIVER,
    "scout": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_QUESTGIVER,
    "warrior": UNIT_NPC_FLAG_GOSSIP,
    "priest": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_TRAINER | UNIT_NPC_FLAG_QUESTGIVER,
    "trainer": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_TRAINER,
    "worker": UNIT_NPC_FLAG_GOSSIP,
    "innkeeper": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_INNKEEPER | UNIT_NPC_FLAG_VENDOR,
    "flight-master": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_FLIGHTMASTER,
    "story": UNIT_NPC_FLAG_GOSSIP | UNIT_NPC_FLAG_QUESTGIVER,
}

GATES = (
    "project_integrity",
    "map_integrity",
    "terrain_integrity",
    "world_design_approval",
    "asset_dependencies",
    "racial_population",
    "npc_appearance",
    "npc_placement",
    "enemy_selection",
    "enemy_biome",
    "enemy_density",
    "enemy_camps",
    "patrol_paths",
    "aggro_assist",
    "encounter_balance",
    "quest_validation",
    "quest_progression",
    "database_validation",
    "client_export",
    "server_export",
    "gameplay_1_10",
    "city_transition",
    "ingame_test",
)

BIOMES = (
    "coastal", "forest", "plains", "mountain", "wetland", "cave", "tundra",
    "volcanic", "ruins", "jungle", "desert", "lake",
)
