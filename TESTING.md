# Testing

## Automated

From the repository root:

```bash
PYTHONPATH=backend python3 -m pytest backend/tests -q
```

Covered:

- Dev Menu packing for adapter race 75, gender 0, choices 3/1/2 → bytes `[3,1,2,0,0]`, extra 0.
- ADT height round-trip, MCIN offsets, world-space chunk positions, WDT tile flags, WDL tile count, and the 128-byte MCNK header (the writer raises otherwise).
- Spawn SQL uses world coordinates, and the Orgrimmar teleport stays on the stored game_tele point.
- The first quest insert keeps `QuestInfoID` numeric, and `playercreateinfo` deletes race 75's warrior row before inserting it.
- On a machine with MariaDB, that file was applied twice to the AzerothCore master table definitions and then rolled back. The outfit base row was the only creature template left.
- ChrRaces reader refusal when the record is not 264 bytes.
- Map.dbc is 264 bytes / 66 fields and AreaTable.dbc is 144 bytes / 36 fields, with the Horde faction mask, a sub-area parent, entrance map -1, and loading screen 0.
- Snapshot rollback.
- Importer retention of an unknown extension.
- Full generation with an empty catalog: enemy selection fails, appearance stays `manual_review`, in-game stays `not_started`.
- Catalog name binding, camp integrity, quest graph, and SQL that only names known columns.

Frontend: `npx tsc -b` in `frontend`.

## Not run

- 12340 client.
- AzerothCore worldserver or a MySQL apply.
- The Dev Menu bake script.
- A model API call. The endpoint exists; no key is shipped.

## How to record an in-game test

Play the zone, then write what happened in the validation center. The note is stored on the project and the in-game gate moves to `manual_review`. It does not flip to passed. Passing that gate is a later change, after a client and a server have actually been used.
