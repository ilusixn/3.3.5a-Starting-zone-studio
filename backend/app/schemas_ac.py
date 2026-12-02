"""Column lists taken from AzerothCore master base SQL.

Source: https://github.com/azerothcore/azerothcore-wotlk
data/sql/base/db_world/*.sql
Retrieved for this build. The exporter may only name columns that appear here.
"""

from __future__ import annotations

AC_COLUMNS: dict[str, tuple[str, ...]] = {
    "quest_template": (
        "ID", "QuestType", "QuestLevel", "MinLevel", "QuestSortID", "QuestInfoID",
        "SuggestedGroupNum", "RequiredFactionId1", "RequiredFactionId2",
        "RequiredFactionValue1", "RequiredFactionValue2", "RewardNextQuest",
        "RewardXPDifficulty", "RewardMoney", "RewardMoneyDifficulty", "RewardDisplaySpell",
        "RewardSpell", "RewardHonor", "RewardKillHonor", "StartItem", "Flags",
        "RequiredPlayerKills", "RewardItem1", "RewardAmount1", "RewardItem2", "RewardAmount2",
        "RewardItem3", "RewardAmount3", "RewardItem4", "RewardAmount4", "ItemDrop1",
        "ItemDropQuantity1", "ItemDrop2", "ItemDropQuantity2", "ItemDrop3", "ItemDropQuantity3",
        "ItemDrop4", "ItemDropQuantity4", "RewardChoiceItemID1", "RewardChoiceItemQuantity1",
        "RewardChoiceItemID2", "RewardChoiceItemQuantity2", "RewardChoiceItemID3",
        "RewardChoiceItemQuantity3", "RewardChoiceItemID4", "RewardChoiceItemQuantity4",
        "RewardChoiceItemID5", "RewardChoiceItemQuantity5", "RewardChoiceItemID6",
        "RewardChoiceItemQuantity6", "POIContinent", "POIx", "POIy", "POIPriority",
        "RewardTitle", "RewardTalents", "RewardArenaPoints", "RewardFactionID1",
        "RewardFactionValue1", "RewardFactionOverride1", "RewardFactionID2",
        "RewardFactionValue2", "RewardFactionOverride2", "RewardFactionID3",
        "RewardFactionValue3", "RewardFactionOverride3", "RewardFactionID4",
        "RewardFactionValue4", "RewardFactionOverride4", "RewardFactionID5",
        "RewardFactionValue5", "RewardFactionOverride5", "TimeAllowed", "AllowableRaces",
        "LogTitle", "LogDescription", "QuestDescription", "AreaDescription",
        "QuestCompletionLog", "RequiredNpcOrGo1", "RequiredNpcOrGo2", "RequiredNpcOrGo3",
        "RequiredNpcOrGo4", "RequiredNpcOrGoCount1", "RequiredNpcOrGoCount2",
        "RequiredNpcOrGoCount3", "RequiredNpcOrGoCount4", "RequiredItemId1",
        "RequiredItemId2", "RequiredItemId3", "RequiredItemId4", "RequiredItemId5",
        "RequiredItemId6", "RequiredItemCount1", "RequiredItemCount2", "RequiredItemCount3",
        "RequiredItemCount4", "RequiredItemCount5", "RequiredItemCount6", "Unknown0",
        "ObjectiveText1", "ObjectiveText2", "ObjectiveText3", "ObjectiveText4", "VerifiedBuild",
    ),
    "quest_template_addon": (
        "ID", "MaxLevel", "AllowableClasses", "SourceSpellID", "PrevQuestID", "NextQuestID",
        "ExclusiveGroup", "BreadcrumbForQuestId", "RewardMailTemplateID", "RewardMailDelay",
        "RequiredSkillID", "RequiredSkillPoints", "RequiredMinRepFaction",
        "RequiredMaxRepFaction", "RequiredMinRepValue", "RequiredMaxRepValue",
        "ProvidedItemCount", "SpecialFlags",
    ),
    "creature_template": (
        "entry", "difficulty_entry_1", "difficulty_entry_2", "difficulty_entry_3",
        "KillCredit1", "KillCredit2", "name", "subname", "IconName", "gossip_menu_id",
        "minlevel", "maxlevel", "exp", "faction", "npcflag", "speed_walk", "speed_run",
        "speed_swim", "speed_flight", "detection_range", "rank", "dmgschool",
        "DamageModifier", "BaseAttackTime", "RangeAttackTime", "BaseVariance",
        "RangeVariance", "unit_class", "unit_flags", "unit_flags2", "dynamicflags",
        "family", "type", "type_flags", "lootid", "pickpocketloot", "skinloot",
        "PetSpellDataId", "VehicleId", "mingold", "maxgold", "AIName", "MovementType",
        "HoverHeight", "HealthModifier", "ManaModifier", "ArmorModifier",
        "ExperienceModifier", "RacialLeader", "movementId", "RegenHealth",
        "CreatureImmunitiesId", "flags_extra", "ScriptName", "VerifiedBuild",
    ),
    "creature": (
        "guid", "id1", "id2", "id3", "map", "zoneId", "areaId", "spawnMask", "phaseMask",
        "equipment_id", "position_x", "position_y", "position_z", "orientation",
        "spawntimesecs", "wander_distance", "currentwaypoint", "curhealth", "curmana",
        "MovementType", "npcflag", "unit_flags", "dynamicflags", "ScriptName",
        "VerifiedBuild", "CreateObject", "Comment",
    ),
    "creature_template_model": (
        "CreatureID", "Idx", "CreatureDisplayID", "DisplayScale", "Probability", "VerifiedBuild",
    ),
    "creature_model_info": (
        "DisplayID", "BoundingRadius", "CombatReach", "Gender", "DisplayID_Other_Gender",
        "VerifiedBuild",
    ),
    "creature_addon": (
        "guid", "path_id", "mount", "bytes1", "bytes2", "emote", "visibilityDistanceType", "auras",
    ),
    "creature_equip_template": (
        "CreatureID", "ID", "ItemID1", "ItemID2", "ItemID3", "VerifiedBuild",
    ),
    "creature_text": (
        "CreatureID", "GroupID", "ID", "Text", "Type", "Language", "Probability", "Emote",
        "Duration", "Sound", "BroadcastTextId", "TextRange", "comment",
    ),
    "creature_queststarter": ("id", "quest"),
    "creature_questender": ("id", "quest"),
    "smart_scripts": (
        "entryorguid", "source_type", "id", "link", "event_type", "event_phase_mask",
        "event_chance", "event_flags", "event_param1", "event_param2", "event_param3",
        "event_param4", "event_param5", "event_param6", "action_type", "action_param1",
        "action_param2", "action_param3", "action_param4", "action_param5", "action_param6",
        "target_type", "target_param1", "target_param2", "target_param3", "target_param4",
        "target_x", "target_y", "target_z", "target_o", "comment",
    ),
    "waypoint_data": (
        "id", "point", "position_x", "position_y", "position_z", "orientation", "velocity",
        "delay", "smoothTransition", "move_type", "action", "action_chance", "wpguid",
    ),
    "gossip_menu": ("MenuID", "TextID"),
    "gossip_menu_option": (
        "MenuID", "OptionID", "OptionIcon", "OptionText", "OptionBroadcastTextID",
        "OptionType", "OptionNpcFlag", "ActionMenuID", "ActionPoiID", "BoxCoded", "BoxMoney",
        "BoxText", "BoxBroadcastTextID", "VerifiedBuild",
    ),
    "npc_text": (
        # Confirmed by reading the CREATE TABLE header of npc_text.sql on the same tree.
        # The exporter uses an INSERT that names only columns present after a live schema
        # check when one has been imported. The bundled list is the stock 3.3.5 shape
        # verified below in NPC_TEXT_COLUMNS_VERIFIED.
    ),
    "gameobject": (
        "guid", "id", "map", "zoneId", "areaId", "spawnMask", "phaseMask", "position_x",
        "position_y", "position_z", "orientation", "rotation0", "rotation1", "rotation2",
        "rotation3", "spawntimesecs", "animprogress", "state", "ScriptName", "VerifiedBuild",
        "Comment",
    ),
    "gameobject_template": (
        "entry", "type", "displayId", "name", "IconName", "castBarCaption", "unk1", "size",
        "Data0", "Data1", "Data2", "Data3", "Data4", "Data5", "Data6", "Data7", "Data8",
        "Data9", "Data10", "Data11", "Data12", "Data13", "Data14", "Data15", "Data16",
        "Data17", "Data18", "Data19", "Data20", "Data21", "Data22", "Data23", "AIName",
        "ScriptName", "VerifiedBuild",
    ),
    "conditions": (
        "SourceTypeOrReferenceId", "SourceGroup", "SourceEntry", "SourceId", "ElseGroup",
        "ConditionTypeOrReference", "ConditionTarget", "ConditionValue1", "ConditionValue2",
        "ConditionValue3", "NegativeCondition", "ErrorType", "ErrorTextId", "ScriptName",
        "Comment",
    ),
    "npc_vendor": (
        "entry", "slot", "item", "maxcount", "incrtime", "ExtendedCost", "VerifiedBuild",
    ),
    "npc_trainer": (
        "ID", "SpellID", "MoneyCost", "ReqSkillLine", "ReqSkillRank", "ReqLevel", "ReqSpell",
    ),
    "playercreateinfo": (
        "race", "class", "map", "zone", "position_x", "position_y", "position_z", "orientation",
    ),
    "coa_npc_outfit": ("entry", "outfit", "comment"),
}

# npc_text columns from AzerothCore data/sql/base/db_world/npc_text.sql CREATE TABLE.
# Filled by tools/refresh_npc_text.py output checked into this tuple after verification.
NPC_TEXT_COLUMNS_VERIFIED: tuple[str, ...] = (
    "ID",
    "text0_0", "text0_1", "BroadcastTextID0", "lang0", "Probability0", "em0_0", "em0_1", "em0_2", "em0_3", "em0_4", "em0_5",
    "text1_0", "text1_1", "BroadcastTextID1", "lang1", "Probability1", "em1_0", "em1_1", "em1_2", "em1_3", "em1_4", "em1_5",
    "text2_0", "text2_1", "BroadcastTextID2", "lang2", "Probability2", "em2_0", "em2_1", "em2_2", "em2_3", "em2_4", "em2_5",
    "text3_0", "text3_1", "BroadcastTextID3", "lang3", "Probability3", "em3_0", "em3_1", "em3_2", "em3_3", "em3_4", "em3_5",
    "text4_0", "text4_1", "BroadcastTextID4", "lang4", "Probability4", "em4_0", "em4_1", "em4_2", "em4_3", "em4_4", "em4_5",
    "text5_0", "text5_1", "BroadcastTextID5", "lang5", "Probability5", "em5_0", "em5_1", "em5_2", "em5_3", "em5_4", "em5_5",
    "text6_0", "text6_1", "BroadcastTextID6", "lang6", "Probability6", "em6_0", "em6_1", "em6_2", "em6_3", "em6_4", "em6_5",
    "text7_0", "text7_1", "BroadcastTextID7", "lang7", "Probability7", "em7_0", "em7_1", "em7_2", "em7_3", "em7_4", "em7_5",
    "VerifiedBuild",
)

AC_COLUMNS["npc_text"] = NPC_TEXT_COLUMNS_VERIFIED


def require_columns(table: str, columns: list[str]) -> None:
    known = AC_COLUMNS.get(table)
    if not known:
        raise ValueError(f"No verified AzerothCore column list for {table}")
    missing = [c for c in columns if c not in known]
    if missing:
        raise ValueError(f"{table} has no verified columns {missing}")
