# Development status

## Completed

- Backend modules for WZSP, storage, map chunks, terrain, world layout, population, looks, ecology, quests, props, validation, SQL export, import, race library, batch jobs, and an optional model call.
- Frontend studio with the nineteen sections wired to those endpoints.
- Pytest covering ADT/WDT/WDL round-trip, Dev Menu byte packing for race 75, snapshot rollback, unknown-file import, a full pipeline with unbound creatures, and a pipeline that binds catalog rows by name.

## In progress

The structural ADT writer includes MCIN and world-space chunk positions. The client folder also gets a Map.dbc row and AreaTable rows. A 12340 client still has not loaded any of it.

## Broken

No known failing test in `backend/tests`. The structural map writer is unproven against the client, which is a gap rather than a failing assertion.

## Tested here

- Python unit tests listed above.
- Frontend `tsc -b` succeeded.
- No MySQL server was contacted.
- No WoW client was launched.

## Not tested

- Client acceptance of ADT/WDT/WDL.
- Mirror-image or baked NPC display on a normal 3.3.5 client.
- SmartAI follow and teleport in a running worldserver.
- `playercreateinfo` for a custom race id, including ids above 31.
- MPQ read beyond the 4-byte header.
- ChrRaces name extraction against a real 12340 DBC file. The reader refuses any record that is not 264 bytes; a real file has not been supplied.

## Decisions

- AzerothCore column lists are the SQL target because the Dev Menu module targets AzerothCore.
- Id bases sit under the Dev Menu clone range and are settings, so they can move if they collide.
- `AllowableRaces` is written as 0, with a comment that a 32-bit mask cannot select race ids above 31.
- Faction 35 is used for friendly NPCs because `DevMenu.cpp` writes that faction on the outfit preview.
- Deterministic designers are the default path. Model output is never substituted for them.
