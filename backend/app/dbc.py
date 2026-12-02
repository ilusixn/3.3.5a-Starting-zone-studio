"""WDBC reader and the two registration files a new map needs.

ChrRaces is accepted only when the record is 264 bytes (66 x uint32), which is
the public 3.3.5 layout. CharSections is accepted only at 40 bytes. Any other
record size is reported and not parsed into names or options.

Map.dbc is also 66 fields on this build, from MapEntry in
ilusixn/azerothcore-wotlk-coa src/server/shared/DataStores/DBCStructure.h
(fields 0 through 65). That is a different table from ChrRaces; the shared
size is a coincidence. AreaTable.dbc is 36 fields, the 3.3.5.12340 column
list on wowdev.wiki DB/AreaTable. Sound, music, liquid and light ids are
left 0. They are references, and none is invented here.
"""

from __future__ import annotations

import struct
from pathlib import Path


# MapEntry field indexes. 58, 60 and 61 are floats. 59 and 62 are signed.
MAP_FIELDS = 66
AREA_FIELDS = 36
# wowdev AREATABLE_FLAGS: used for starting areas whose level is at most 15.
AREA_FLAG_LOWLEVEL = 0x00100000
FACTION_MASK = {"alliance": 2, "horde": 4, "neutral": 0}


def write_wdbc(records: list[bytes], strings: bytes) -> bytes:
    if not records:
        raise ValueError("A WDBC file needs at least one record.")
    size = len(records[0])
    if size % 4 or any(len(record) != size for record in records):
        raise ValueError("WDBC records must share one length, and that length must be a multiple of 4.")
    header = struct.pack("<4s4I", b"WDBC", len(records), size // 4, size, len(strings))
    return header + b"".join(records) + strings


def _strings(values: list[str]) -> tuple[bytes, list[int]]:
    """Offset 0 is an empty string, which is how an unused locale is written."""
    blob = bytearray(b"\x00")
    offsets = []
    for value in values:
        offsets.append(len(blob))
        blob.extend(value.encode("utf-8"))
        blob.append(0)
    return bytes(blob), offsets


def _words(count: int) -> list[bytes]:
    return [struct.pack("<I", 0) for _ in range(count)]


def write_map_dbc(map_id: int, directory: str, display_name: str, zone_id: int) -> bytes:
    """One Map.dbc row. Loading screen id stays 0. Entrance map is -1."""
    strings, (directory_at, name_at) = _strings([directory, display_name])
    words = _words(MAP_FIELDS)
    words[0] = struct.pack("<I", map_id)
    words[1] = struct.pack("<I", directory_at)
    words[5] = struct.pack("<I", name_at)
    words[22] = struct.pack("<I", zone_id)
    words[58] = struct.pack("<f", 1.0)
    words[59] = struct.pack("<i", -1)
    words[62] = struct.pack("<i", -1)
    words[63] = struct.pack("<I", 2)
    record = b"".join(words)
    if len(record) != MAP_FIELDS * 4:
        raise RuntimeError(f"Map.dbc record is {len(record)} bytes")
    return write_wdbc([record], strings)


def write_area_dbc(rows: list[tuple[int, int, int, str, str]]) -> bytes:
    """AreaTable rows.

    Each tuple is (area id, map id, parent id, name, faction).
    A parent of 0 marks a zone. The area bit is the area id itself.
    """
    strings, offsets = _strings([row[3] for row in rows])
    records = []
    for (area_id, map_id, parent, _name, faction), name_at in zip(rows, offsets):
        words = _words(AREA_FIELDS)
        words[0] = struct.pack("<I", area_id)
        words[1] = struct.pack("<I", map_id)
        words[2] = struct.pack("<I", parent)
        words[3] = struct.pack("<I", area_id)
        words[4] = struct.pack("<I", AREA_FLAG_LOWLEVEL)
        words[10] = struct.pack("<I", 1)
        words[11] = struct.pack("<I", name_at)
        words[28] = struct.pack("<I", FACTION_MASK.get(faction, 0))
        words[33] = struct.pack("<f", -500.0)
        words[34] = struct.pack("<f", 1.0)
        record = b"".join(words)
        if len(record) != AREA_FIELDS * 4:
            raise RuntimeError(f"AreaTable.dbc record is {len(record)} bytes")
        records.append(record)
    return write_wdbc(records, strings)


def area_rows(project) -> list[tuple[int, int, int, str, str]]:
    """Zone row first, then a sub-area when its id differs."""
    if project.map.map_id is None:
        return []
    name = project.name or project.map.map_name or f"Map {project.map.map_id}"
    faction = project.race.faction
    rows = []
    zone_id = project.map.zone_id or 0
    area_id = project.map.area_id or 0
    if zone_id:
        rows.append((zone_id, project.map.map_id, 0, name, faction))
    if area_id and area_id != zone_id:
        parent = zone_id
        rows.append((area_id, project.map.map_id, parent, f"{name} wilds", faction))
    return rows


def read_wdbc(path: Path) -> dict:
    data = Path(path).read_bytes()
    if data[:4] != b"WDBC":
        return {"ok": False, "error": f"{path} is not a WDBC file."}
    count, fields, record_size, string_size = struct.unpack_from("<4I", data, 4)
    records_at = 20
    strings_at = records_at + count * record_size
    if strings_at + string_size > len(data):
        return {"ok": False, "error": "The WDBC string block is shorter than the header claims."}
    blob = data[strings_at:strings_at + string_size]
    records = [data[records_at + i * record_size: records_at + (i + 1) * record_size] for i in range(count)]
    return {
        "ok": True,
        "fields": fields,
        "record_size": record_size,
        "records": records,
        "strings": blob,
    }


def _string(blob: bytes, offset: int) -> str:
    if offset < 0 or offset >= len(blob):
        return ""
    end = blob.find(b"\x00", offset)
    raw = blob[offset:] if end < 0 else blob[offset:end]
    text = raw.decode("utf-8", "replace")
    if not text or any(ord(ch) < 32 for ch in text):
        return ""
    return text


def read_chrraces(path: Path) -> dict:
    parsed = read_wdbc(path)
    if not parsed.get("ok"):
        return parsed
    if parsed["record_size"] != 264 or parsed["fields"] != 66:
        return {
            "ok": False,
            "error": (
                f"ChrRaces record is {parsed['record_size']} bytes / {parsed['fields']} fields. "
                "This reader only accepts the 264-byte 3.3.5 layout and will not guess names from another size."
            ),
        }
    races = []
    for record in parsed["records"]:
        words = struct.unpack("<66I", record)
        name = _string(parsed["strings"], words[14])
        if not name:
            continue
        races.append({
            "race_id": words[0],
            "name": name,
            "name_source": "chrraces-dbc",
            "source": "chrraces-dbc",
            "faction": "alliance" if words[13] == 0 else "horde" if words[13] == 1 else "neutral",
            "display_male": words[4],
            "display_female": words[5],
            "client_file": _string(parsed["strings"], words[11]),
            "namespace_warning": "Imported from a ChrRaces.dbc using the 264-byte field map. Confirm the file is build 12340.",
        })
    return {"ok": True, "races": races, "count": len(races)}


def read_charsections(path: Path) -> dict:
    parsed = read_wdbc(path)
    if not parsed.get("ok"):
        return parsed
    if parsed["record_size"] != 40 or parsed["fields"] != 10:
        return {
            "ok": False,
            "error": (
                f"CharSections record is {parsed['record_size']} bytes. "
                "This reader only accepts the 40-byte 3.3.5 layout."
            ),
        }
    rows = []
    for record in parsed["records"]:
        ident, race_id, gender, gen_type, _s1, _s2, _s3, flags, type_, color = struct.unpack("<10I", record)
        rows.append({
            "id": ident, "race": race_id, "gender": gender, "gen_type": gen_type,
            "flags": flags, "type": type_, "color": color,
        })
    return {"ok": True, "rows": rows, "count": len(rows)}
