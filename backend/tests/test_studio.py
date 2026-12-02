import struct
from pathlib import Path

import pytest

from app.appearance import encode, load_adapter
from app.dbc import _string, read_chrraces, read_wdbc
from app.exporting import build, write_client
from app.importer import import_tree
from app.mapfmt import (
    CHUNKSIZE,
    TILESIZE,
    ZEROPOINT,
    design_to_world,
    iter_chunks,
    read_adt,
    read_wdt,
    read_wdl,
    write_flat_adt,
    write_wdt,
    write_wdl_from_heights,
)
from app.terrain import from_adts, sample
from app.pipeline import appearances, attach_terrain, campaign, check, dressing, enemies, people, propose
from app.schemas_ac import require_columns
from app.store import Store
from app.wzsp import Project, RaceRef


def _project(tmp_path: Path) -> Project:
    project = Project(
        id="t1",
        name="Tide test",
        race=RaceRef(
            race_id=75,
            name="Dev Menu race 75",
            faction="horde",
            biome="coastal",
            brief="Tideworn fishers hold the coves. Murkscale raiders press the outer road.",
            enemy_notes="Murkscale raiders",
            destination_city="orgrimmar",
            source="devmenu-adapter",
            genders=[0, 1],
            name_source="placeholder",
        ),
    )
    project.map.map_id = 901
    project.map.map_name = "TideTest"
    project.map.zone_id = 1
    project.map.area_id = 1
    project.map.mode = "new"
    return project


def test_appearance_matches_devmenu_packing():
    options = load_adapter()[75][0]
    look = encode(75, 0, {"o1": 3, "o2": 1, "o3": 2}, options)
    assert look.look_bytes == [3, 1, 2, 0, 0]
    assert look.extra == 0
    assert look.outfit.startswith("75,0,3,1,2,0,0,")


def test_adt_wdt_wdl_roundtrip():
    heights = [[float(y * 16 + x) for x in range(16)] for y in range(16)]
    blob = write_flat_adt(1, 2, base_z=10, heights=heights, area_id=42)
    info = read_adt(blob, "sample.adt")
    assert info.version == 18
    assert len(info.chunks) == 256
    center = next(chunk for chunk in info.chunks if chunk.index_x == 4 and chunk.index_y == 5)
    assert center.area_id == 42
    height = 10 + 5 * 16 + 4
    assert center.center_height == pytest.approx(height)
    xbase = 1 * TILESIZE + 4 * CHUNKSIZE
    zbase = 2 * TILESIZE + 5 * CHUNKSIZE
    assert center.position[0] == pytest.approx(ZEROPOINT - xbase)
    assert center.position[1] == pytest.approx(height)
    assert center.position[2] == pytest.approx(ZEROPOINT - zbase)
    tags = [(tag, body, pos) for tag, body, pos in iter_chunks(blob)]
    assert [tag for tag, _, _ in tags[:4]] == ["MVER", "MHDR", "MCIN", "MTEX"]
    mcin = tags[2][1]
    assert len(mcin) == 256 * 16
    offset, size, flags, _pad = struct.unpack_from("<IIII", mcin, (5 * 16 + 4) * 16)
    assert flags == 0
    assert blob[offset:offset + 4][::-1] == b"MCNK"
    assert b"ESCM" in blob[offset:offset + size]
    assert size == struct.unpack_from("<I", blob, offset + 4)[0] + 8
    mhdr = tags[1][1]
    mcin_rel = struct.unpack_from("<I", mhdr, 4)[0]
    assert blob[tags[1][2] + 8 + mcin_rel:tags[1][2] + 12 + mcin_rel][::-1] == b"MCIN"
    grid = from_adts([info], [(1, 2)])
    sampled, _wet = sample(grid, xbase, zbase)
    assert sampled == pytest.approx(height)
    wdt = read_wdt(write_wdt([(3, 4), (1, 0)]), "m.wdt")
    assert (3, 4) in wdt.present
    assert (1, 0) in wdt.present
    wdl = read_wdl(write_wdl_from_heights([(2, 3, 12)]), "m.wdl")
    assert wdl.version == 18
    assert wdl.tiles == 1


def test_map_and_area_dbc_match_335_layouts(tmp_path: Path):
    project = _project(tmp_path)
    project.map.area_id = 9011
    files = write_client(project, tmp_path / "client")
    assert "DBFilesClient/Map.dbc" in files
    assert "DBFilesClient/AreaTable.dbc" in files
    maps = read_wdbc(tmp_path / "client" / "DBFilesClient" / "Map.dbc")
    assert maps["ok"] is True
    assert maps["fields"] == 66
    assert maps["record_size"] == 264
    record = maps["records"][0]
    words = struct.unpack("<66I", record)
    assert words[0] == 901
    assert words[22] == 1
    assert words[57] == 0
    assert words[63] == 2
    assert _string(maps["strings"], words[1]) == "TideTest"
    assert _string(maps["strings"], words[5]) == "Tide test"
    assert struct.unpack_from("<f", record, 58 * 4)[0] == pytest.approx(1.0)
    assert struct.unpack_from("<i", record, 59 * 4)[0] == -1
    assert struct.unpack_from("<i", record, 62 * 4)[0] == -1
    areas = read_wdbc(tmp_path / "client" / "DBFilesClient" / "AreaTable.dbc")
    assert areas["fields"] == 36
    assert areas["record_size"] == 144
    ids = [struct.unpack_from("<I", row, 0)[0] for row in areas["records"]]
    assert ids == [1, 9011]
    sub = areas["records"][1]
    assert struct.unpack_from("<I", sub, 8)[0] == 1
    assert struct.unpack_from("<I", sub, 12)[0] == 9011
    assert struct.unpack_from("<I", areas["records"][0], 28 * 4)[0] == 4
    assert struct.unpack_from("<f", sub, 33 * 4)[0] == pytest.approx(-500.0)
    readme = (tmp_path / "client" / "CLIENT_README.txt").read_text(encoding="utf-8")
    assert "4095" in readme
    assert "loading screen id is 0" in readme


def test_chrraces_rejects_unexpected_record_size(tmp_path: Path):
    data = b"WDBC" + struct.pack("<4I", 1, 4, 16, 1) + (b"\x00" * 16) + b"\x00"
    path = tmp_path / "ChrRaces.dbc"
    path.write_bytes(data)
    result = read_chrraces(path)
    assert result["ok"] is False
    assert "will not guess" in result["error"]


def test_store_rollback(tmp_path: Path):
    store = Store(tmp_path)
    project = Project(id="p", name="One", race=RaceRef(race_id=75, name="Dev Menu race 75"))
    store.create(project)
    snap = store.snapshot("p", "first")
    project.name = "Two"
    store.save(project)
    restored = store.rollback("p", snap["id"])
    assert restored.name == "One"
    assert restored.revision > 1


def test_importer_keeps_unknown_files(tmp_path: Path):
    source = tmp_path / "in"
    source.mkdir()
    (source / "notes.xyz").write_text("keep me", encoding="utf-8")
    (source / "map.wdt").write_bytes(write_wdt([(0, 0)]))
    project = Project(id="imp", name="Import")
    import_tree(project, source, tmp_path / "copy")
    assert "notes.xyz" in project.import_report["unknown"]
    assert any(row["format"] == "wdt" for row in project.map.files)
    assert (tmp_path / "copy" / "notes.xyz").exists()


def test_pipeline_without_catalog_refuses_enemies(tmp_path: Path):
    project = _project(tmp_path)
    attach_terrain(project, seed=2)
    propose(project, seed=2)
    project.layout.status = "approved"
    people(project, seed=2)
    appearances(project, [], seed=2)
    assert len(project.appearances) >= 20
    keys = {(tuple(row.look_bytes), row.extra, row.gender) for row in project.appearances}
    assert len(keys) == len(project.appearances)
    enemies(project, [], seed=2)
    campaign(project)
    dressing(project, seed=2)
    check(project)
    by_gate = {gate.gate: gate.status for gate in project.gates}
    assert by_gate["world_design_approval"] == "passed"
    assert by_gate["enemy_selection"] == "failed"
    assert by_gate["npc_appearance"] == "manual_review"
    assert by_gate["ingame_test"] == "not_started"
    assert by_gate["client_export"] == "manual_review"
    files = build(project)
    assert "INSERT INTO quest_template" in files["world.sql"]
    assert "9960001, 0, 1, 1, 1, 0," in files["world.sql"]
    assert "DELETE FROM playercreateinfo WHERE race = 75 AND class = 1;" in files["world.sql"]
    start = next(region for region in project.layout.regions if region.id == "start")
    z, _wet = sample(project.terrain, start.x, start.y)
    wx, wy, wz = design_to_world(start.x, start.y, z)
    assert f"{round(wx, 4)}" in files["world.sql"]
    assert f"{round(wy, 4)}" in files["world.sql"]
    assert f"{round(wz, 4)}" in files["world.sql"]
    assert "1629.85" in files["world.sql"]
    assert "AllowableRaces" in files["world.sql"]
    _assert_sql_columns(files["world.sql"])
    assert "9970001" in files["world.sql"]


def test_pipeline_binds_catalog_creature():
    project = _project(Path("."))
    attach_terrain(project, seed=4)
    propose(project, seed=4)
    project.layout.status = "approved"
    people(project, seed=4)
    appearances(project, [], seed=4)
    catalog = [
        {"entry": 42001, "name": "Tideworn Crab", "minlevel": 1, "maxlevel": 3, "detection_range": 15, "reaction": "neutral", "biome": "coastal"},
        {"entry": 42002, "name": "Murkscale Raider", "minlevel": 4, "maxlevel": 10, "detection_range": 18, "reaction": "hostile", "biome": "coastal"},
    ]
    enemies(project, catalog, seed=4)
    campaign(project)
    check(project)
    by_gate = {gate.gate: gate.status for gate in project.gates}
    assert by_gate["enemy_selection"] == "passed"
    assert by_gate["quest_validation"] == "passed"
    assert by_gate["enemy_camps"] == "passed"
    bound = {row.creature_entry for row in project.territories}
    assert bound == {42001, 42002}
    sql = build(project)["world.sql"]
    assert "42002" in sql
    assert "Murkscale" in sql or "42002" in sql
    assert "SMART_ACTION" not in sql
    assert "29," in sql or ",29," in sql


def _assert_sql_columns(sql: str):
    import re
    for match in re.finditer(r"INSERT INTO ([a-z_]+) \(([^)]+)\)", sql):
        table, cols = match.group(1), match.group(2)
        names = [part.strip().strip("`") for part in cols.split(",")]
        require_columns(table, names)
