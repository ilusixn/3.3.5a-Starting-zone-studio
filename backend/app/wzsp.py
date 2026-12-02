"""WZSP — World Zone Studio Project.

This is the studio's own file. It is not a World of Warcraft format.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

FORMAT = "wzsp"
FORMAT_VERSION = 1


class Provenance(BaseModel):
    source: str = ""
    detail: str = ""


class RaceRef(BaseModel):
    race_id: int | None = None
    name: str = ""
    faction: Literal["alliance", "horde", "neutral"] = "neutral"
    biome: str = "plains"
    brief: str = ""
    enemy_notes: str = ""
    destination_city: str = ""
    source: str = ""
    display_male: int | None = None
    display_female: int | None = None
    model_male: int | None = None
    model_female: int | None = None
    genders: list[int] = Field(default_factory=lambda: [0, 1])
    name_source: str = ""


class MapInfo(BaseModel):
    mode: Literal["existing", "redesign", "new"] = "existing"
    map_id: int | None = None
    map_name: str = ""
    zone_id: int | None = None
    area_id: int | None = None
    client_playable: bool = False
    client_playable_reason: str = "No 3.3.5.12340 client has loaded this map from World Zone Studio."
    files: list[dict[str, Any]] = Field(default_factory=list)


class TerrainGrid(BaseModel):
    origin_x: float = 0
    origin_y: float = 0
    cell: float = 33.333
    width: int = 0
    height: int = 0
    heights: list[float] = Field(default_factory=list)
    water: list[int] = Field(default_factory=list)
    source: str = ""
    note: str = ""


class Region(BaseModel):
    id: str
    kind: str
    name: str
    x: float
    y: float
    radius: float = 40
    level_min: int = 1
    level_max: int = 2
    locked: bool = False
    deleted: bool = False
    rationale: str = ""
    biome: str = ""
    stage: str = ""
    polygon: list[list[float]] = Field(default_factory=list)


class Road(BaseModel):
    id: str
    name: str
    points: list[list[float]] = Field(default_factory=list)
    locked: bool = False
    deleted: bool = False
    rationale: str = ""


class Layout(BaseModel):
    status: Literal["empty", "proposed", "approved", "rejected"] = "empty"
    summary: str = ""
    regions: list[Region] = Field(default_factory=list)
    roads: list[Road] = Field(default_factory=list)
    rejected_reason: str = ""


class AppearanceRec(BaseModel):
    id: str
    npc_id: str
    race_id: int
    gender: int
    role: str
    choices: dict[str, int] = Field(default_factory=dict)
    look_bytes: list[int] = Field(default_factory=list)
    extra: int = 0
    outfit: str = ""
    armor: list[int] = Field(default_factory=list)
    weapons: list[int] = Field(default_factory=list)
    source: str = ""
    rationale: str = ""
    verified_on_client: bool = False


class NpcRec(BaseModel):
    id: str
    name: str
    title: str = ""
    role: str
    gender: int = 0
    x: float
    y: float
    z: float = 0
    orientation: float = 0
    level: int = 1
    settlement_id: str = ""
    locked: bool = False
    deleted: bool = False
    rationale: str = ""
    appearance_id: str = ""
    entry: int | None = None
    faction: int = 35
    npcflag: int = 0
    guid: int | None = None


class SpawnRec(BaseModel):
    id: str
    territory_id: str
    camp_id: str = ""
    catalog_entry: int | None = None
    creature_name: str = ""
    category: str
    level: int
    x: float
    y: float
    z: float = 0
    count: int = 1
    respawn_seconds: int = 120
    wander: float = 0
    reaction: str = ""
    aggro_range: float = 0
    locked: bool = False
    deleted: bool = False
    rationale: str = ""
    guid: int | None = None


class PatrolRec(BaseModel):
    id: str
    name: str
    kind: str
    territory_id: str
    spawn_id: str = ""
    points: list[list[float]] = Field(default_factory=list)
    pauses: list[int] = Field(default_factory=list)
    speed: str = "walk"
    locked: bool = False
    deleted: bool = False
    rationale: str = ""
    warnings: list[str] = Field(default_factory=list)


class CampRec(BaseModel):
    id: str
    name: str
    territory_id: str
    purpose: str
    archetype: str
    level_min: int
    level_max: int
    x: float
    y: float
    radius: float
    population: int
    locked: bool = False
    deleted: bool = False
    rationale: str = ""
    roles: list[dict[str, Any]] = Field(default_factory=list)


class TerritoryRec(BaseModel):
    id: str
    name: str
    category: str
    faction_note: str = ""
    level_min: int
    level_max: int
    x: float
    y: float
    radius: float
    creature_entry: int | None = None
    creature_name: str = ""
    reaction: str = ""
    aggro_range: float = 20
    density_per_1000: float = 0
    target_count: int = 0
    rationale: str = ""
    locked: bool = False


class EncounterRec(BaseModel):
    id: str
    name: str
    kind: str
    territory_id: str = ""
    camp_id: str = ""
    level: int
    objective: str
    composition: str
    success: str
    failure: str = ""
    quest_id: str = ""
    rationale: str = ""


class QuestRec(BaseModel):
    id: str
    entry: int | None = None
    title: str
    chapter: str
    level: int
    min_level: int
    kind: str
    text: str
    objective: str
    completion: str
    starter_npc: str
    ender_npc: str
    prev_quest: str = ""
    next_quest: str = ""
    required_creature_entry: int | None = None
    required_creature_name: str = ""
    required_count: int = 0
    xp_difficulty: int = 1
    money_copper: int = 0
    optional: bool = False
    locked: bool = False
    deleted: bool = False
    rationale: str = ""
    sort_index: int = 0


class PropRec(BaseModel):
    id: str
    kind: str
    name: str
    x: float
    y: float
    z: float = 0
    rotation: float = 0
    asset: str = ""
    gameobject_entry: int | None = None
    locked: bool = False
    deleted: bool = False
    rationale: str = ""


class GateResult(BaseModel):
    gate: str
    status: Literal["not_started", "in_progress", "passed", "warning", "failed", "manual_review"]
    messages: list[str] = Field(default_factory=list)


class Approval(BaseModel):
    what: str
    status: str
    note: str = ""
    at: str = ""


class Project(BaseModel):
    format: str = FORMAT
    format_version: int = FORMAT_VERSION
    id: str
    name: str
    revision: int = 1
    created_at: str = ""
    updated_at: str = ""
    tier: Literal[1, 2, 3] = 1
    race: RaceRef = Field(default_factory=RaceRef)
    map: MapInfo = Field(default_factory=MapInfo)
    terrain: TerrainGrid = Field(default_factory=TerrainGrid)
    layout: Layout = Field(default_factory=Layout)
    npcs: list[NpcRec] = Field(default_factory=list)
    appearances: list[AppearanceRec] = Field(default_factory=list)
    territories: list[TerritoryRec] = Field(default_factory=list)
    camps: list[CampRec] = Field(default_factory=list)
    spawns: list[SpawnRec] = Field(default_factory=list)
    patrols: list[PatrolRec] = Field(default_factory=list)
    encounters: list[EncounterRec] = Field(default_factory=list)
    quests: list[QuestRec] = Field(default_factory=list)
    props: list[PropRec] = Field(default_factory=list)
    gates: list[GateResult] = Field(default_factory=list)
    approvals: list[Approval] = Field(default_factory=list)
    import_report: dict[str, Any] = Field(default_factory=dict)
    reports: dict[str, Any] = Field(default_factory=dict)
    catalog_creature_ids: list[int] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

    def active(self, rows):
        return [row for row in rows if not getattr(row, "deleted", False)]
