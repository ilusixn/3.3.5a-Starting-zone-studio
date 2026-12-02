"""Directory importer.

Unknown files are listed. They are not dropped. MPQ archives are recognized
and left unextracted: this studio does not ship StormLib.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from .dbc import read_charsections, read_chrraces
from .mapfmt import read_adt, read_wdl, read_wdt
from .terrain import from_adts
from .wzsp import Project

KNOWN = {".adt", ".wdt", ".wdl", ".dbc", ".sql", ".csv", ".json", ".png", ".jpg", ".jpeg", ".mpq", ".txt", ".md"}


def import_tree(project: Project, source: Path, dest: Path) -> Project:
    source = Path(source)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    files = []
    adts = []
    coords = []
    wdt_tiles = []
    dbc_notes = []
    sql_tables = []
    unknown = []
    conflicts = []
    if source.is_file():
        paths = [source]
        root = source.parent
    else:
        paths = [p for p in source.rglob("*") if p.is_file()]
        root = source
    for path in paths:
        rel = str(path.relative_to(root)) if path != source else path.name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            conflicts.append(rel)
        shutil.copy2(path, target)
        record = {"path": rel, "bytes": path.stat().st_size, "sha256": digest, "format": _format(path)}
        files.append(record)
        suffix = path.suffix.lower()
        if suffix not in KNOWN and not _is_mpq(path):
            unknown.append(rel)
        try:
            if suffix == ".adt":
                info = read_adt(path.read_bytes(), rel)
                adts.append(info)
                coords.append(_adt_coord(path))
                record["chunks"] = len(info.chunks)
                record["warnings"] = info.warnings
            elif suffix == ".wdt":
                info = read_wdt(path.read_bytes(), rel)
                wdt_tiles = info.present
                record["tiles"] = len(info.present)
                record["global_wmo"] = info.uses_global_wmo
                record["warnings"] = info.warnings
            elif suffix == ".wdl":
                info = read_wdl(path.read_bytes(), rel)
                record["tiles"] = info.tiles
                record["warnings"] = info.warnings
            elif suffix == ".dbc":
                record["dbc"] = _dbc(path)
                dbc_notes.append(record["dbc"])
            elif suffix == ".sql":
                record["statements"] = _sql_kinds(path.read_text(encoding="utf-8", errors="replace"))
                sql_tables.extend(record["statements"])
            elif _is_mpq(path):
                record["format"] = "mpq"
                record["note"] = "MPQ detected. StormLib is not bundled, so the archive was not extracted. Unpack it and import the folder."
        except Exception as exc:  # noqa: BLE001 — one bad file must not drop the rest
            record["error"] = str(exc)
    if adts:
        project.terrain = from_adts(adts, coords)
        project.map.mode = project.map.mode or "existing"
        project.map.client_playable = False
        project.map.client_playable_reason = "Imported ADTs were read for height. They have not been loaded in a 12340 client from this studio."
    project.map.files = files
    project.import_report = {
        "files": len(files),
        "formats": sorted({row["format"] for row in files}),
        "unknown": unknown,
        "conflicts": conflicts,
        "wdt_tiles": len(wdt_tiles),
        "adt": len(adts),
        "dbc": dbc_notes,
        "sql": sql_tables[:40],
        "originals": "Copied into the project import folder. The source directory was not modified.",
    }
    return project


def _format(path: Path) -> str:
    if _is_mpq(path):
        return "mpq"
    suffix = path.suffix.lower().lstrip(".")
    if suffix:
        return suffix
    return "unknown"


def _is_mpq(path: Path) -> bool:
    try:
        return path.read_bytes()[:4] == b"MPQ\x1a"
    except OSError:
        return False


def _adt_coord(path: Path) -> tuple[int, int]:
    stem = path.stem
    parts = stem.split("_")
    if len(parts) >= 3 and parts[-1].isdigit() and parts[-2].isdigit():
        return int(parts[-2]), int(parts[-1])
    return 0, 0


def _dbc(path: Path) -> dict:
    name = path.name.lower()
    if "chrraces" in name:
        result = read_chrraces(path)
        return {"table": "ChrRaces", **{k: v for k, v in result.items() if k != "races"}, "races": result.get("races", [])}
    if "charsections" in name:
        result = read_charsections(path)
        return {"table": "CharSections", "ok": result.get("ok"), "error": result.get("error"), "count": result.get("count", 0), "rows": result.get("rows", [])}
    header = path.read_bytes()[:4]
    return {"table": path.name, "ok": header == b"WDBC", "error": "" if header == b"WDBC" else "Not a WDBC header. The file is kept and not parsed."}


def _sql_kinds(text: str) -> list[str]:
    found = []
    for line in text.splitlines():
        stripped = line.strip().lower()
        if stripped.startswith("insert into") or stripped.startswith("create table"):
            found.append(line.strip()[:120])
    return found
