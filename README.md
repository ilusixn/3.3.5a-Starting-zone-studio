# World Zone Studio

World Zone Studio designs a level 1–10 starting zone for a custom race on World of Warcraft 3.3.5a (client 12340), then writes AzerothCore world SQL and a structural map folder.

The designers place settlements, roads, people, enemy territories, camps, patrols and a quest chain from a height grid and from the story brief you write. They do not scatter objects, and they do not invent creature entries, display ids, item ids or database columns.

## What you do

1. Open the app. The race library lists two separate id spaces: Dev Menu adapter ids (unnamed in the Lua, so they appear as "Dev Menu race N") and historical RaceGuide allocation ids from CustomRacesCoa `coa-custom-2.0.6`. Those numbers are not interchangeable.
2. Edit a race: name, faction, biome, brief, enemy notes, and a destination city. The brief is the source of quest text and of the words used to bind creatures.
3. Create a project. Set a numeric map id and zone id yourself. A map folder name is not a map id.
4. Import ADT, WDT, WDL, DBC or SQL if you have them. Unknown files are listed and kept. MPQ archives are recognized and not extracted.
5. Propose a layout, move regions, lock the ones you accept, then approve. Population, enemies, quests and props wait for that approval.
6. Import a creature CSV (`entry,name,minlevel,maxlevel,detection_range,reaction,biome`) whose names contain words from your brief. Then design the ecology.
7. Generate looks. This encodes the Dev Menu outfit string for that exact race id. It does not mean a stock client can display it.
8. Run the validation gates. Read the failures. Export `world.sql` and `rollback.sql`. Apply them to a copy of the world database, never a live realm.

## Run locally

```bash
python3 -m pip install -r backend/requirements.txt
cd frontend && npm install && npm run build && cd ..
python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8091
```

The API is served on port 8091. The built UI is served by the same process. For UI work, run `npm run dev` in `frontend` (port 4178). It proxies `/api` to 8091.

Tests:

```bash
PYTHONPATH=backend python3 -m pytest backend/tests -q
```

## Desktop shell

The suggested shell was Tauri. This environment has no Rust toolchain, so the runnable studio is the web UI plus FastAPI. A Tauri wrapper can sit on the same API later. It is not claimed to be present.

## What is not claimed

No 3.3.5.12340 client in this workspace has loaded a map, a mirror-image NPC, or a quest from this studio. The in-game gate stays "not started" until you record a test note, and a note is not a pass. See `KNOWN_LIMITATIONS.md`.
