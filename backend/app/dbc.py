"""WDBC reader for the two tables the studio knows how to check.

ChrRaces is accepted only when the record is 264 bytes (66 x uint32), which is
the public 3.3.5 layout. CharSections is accepted only at 40 bytes. Any other
record size is reported and not parsed into names or options.
"""

from __future__ import annotations

import struct
from pathlib import Path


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
