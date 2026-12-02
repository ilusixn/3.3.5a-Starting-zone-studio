# Architecture

World Zone Studio is a FastAPI process and a React UI.

- `backend/app/main.py` is the HTTP API. When `frontend/dist` exists, the same process serves it.
- `backend/app/store.py` keeps an SQLite index and writes each project to `data/projects/<id>/project.wzsp.json`. Snapshots live beside it.
- WZSP is the studio file. It is not a WoW format. WoW files are produced only by the exporter.
- Generation order is fixed: terrain, world proposal, human approval, population, appearances, ecology, quests, props, validation, export. Batch jobs pause when the layout is not approved.
- Race ids from the Dev Menu adapter, the RaceGuide allocation snapshot, and an imported ChrRaces.dbc are stored as separate sources. Appearance code refuses to apply one source's options to another source's id.
- SQL names columns only through `schemas_ac.require_columns`. The lists were taken from AzerothCore `data/sql/base/db_world`.
- Friendly NPC templates are `INSERT … SELECT` from `creature_template` 68, the Dev Menu outfit base, with `unit_flags2` OR'd with the mirror-image flag `0x10`. If entry 68 is missing, that insert copies zero rows.
- Enemy spawns use catalog entries only. Unbound slots are omitted from SQL and named in `manifest.json`.
- Optional model calls live in `ai_orch.py`. They send one agent report, and only after a key and a model name exist. The designers do not call a model.

The UI sections map onto those modules. A control that cannot do its job is not shown as a success: TrinityCore export raises, MPQ files are reported instead of extracted, and client files carry an explicit unread-by-client warning.
