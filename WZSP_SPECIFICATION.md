# WZSP specification

Format name `wzsp`, version 1. JSON, written by Pydantic. One file per project: `data/projects/<id>/project.wzsp.json`.

It holds the race snapshot, map info, terrain grid, layout (regions and roads), NPCs, appearances, territories, camps, spawns, patrols, encounters, quests, props, gate results, approvals, the import report, designer reports, and notes.

Each content row can be `locked` or `deleted`. Regeneration keeps locked rows and replaces the others. Approval of the layout is a status on the layout, not a guess from the presence of NPCs.

`map.client_playable` defaults false. The exporter does not set it true.

Snapshots are copies of the whole file. Rollback writes that copy back as a new revision. The source import directory is not modified.

WZSP is not loaded by a WoW client or by AzerothCore. `world.sql` is the server artifact. The `client/` folder is the client artifact, and it is structural only.
