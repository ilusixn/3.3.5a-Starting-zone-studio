# Database compatibility

Target: AzerothCore world database, columns listed in `backend/app/schemas_ac.py`. The lists were copied from `data/sql/base/db_world` CREATE/INSERT headers, including the verified `npc_text` text0–text7 groups.

Every `INSERT` column list passes `require_columns` before it is written. A test parses the generated file and checks the same function.

## Rows the exporter writes

- `creature_template` and `creature_template_model`, cloned from entry 68.
- `coa_npc_outfit` (`entry`, `outfit`, `comment`), created if missing with `outfit` VARCHAR(600).
- `gossip_menu`, `npc_text`.
- `creature` and, for patrols, `creature_addon` plus `waypoint_data`.
- `quest_template`, `quest_template_addon`, `creature_queststarter`, `creature_questender`.
- `smart_scripts` for the escort follow (action 29, distance 3, angle 0, no end-credit) and the level-10 teleport (action 62, invoker target, `game_tele` coordinates).
- One `playercreateinfo` row, class 1 only, and only when race id, map id and zone id are all set.

## Rows it does not write

- Item ids, vendor rows, trainer spells, gameobject rows, loot tables.
- A custom faction. Friendly NPCs use faction 35.
- `AllowableRaces` as a mask of a race above 31. The column is 0, and the file says to confirm that 0 is unrestricted on your core.
- Any `DELETE` outside the ids inserted by that file. `rollback.sql` repeats those deletes and adds the waypoint ids and the single create-info row.

## TrinityCore 3.3.5

Not generated. The creature model lives on `creature_template.modelid1`–`modelid4` there, and `creature` uses `id` rather than `id1`. Selecting that core in settings makes export return an error.

## Applying

The studio never opens a MySQL connection. Load `world.sql` yourself on a copy. If entry 68 does not exist, the template inserts add nothing and the spawns will point at missing templates.
