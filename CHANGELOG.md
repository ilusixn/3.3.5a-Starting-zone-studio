# Changelog

## 0.1.3

- Quest rows no longer write an empty string into `QuestInfoID`. The full `world.sql` applies to the AzerothCore master table definitions, applies a second time, and the rollback leaves the outfit base creature in place.
- `playercreateinfo` is written only for race ids 12 through 255, and the file deletes that race's warrior row first. The primary key is race plus class, so races 1 through 11 are left on their stock start.
- Each ADT chunk ends with an empty MCSE chunk so the sound-emitter offset points at a real chunk.

## 0.1.2

- A new map export writes `DBFilesClient/Map.dbc` and `DBFilesClient/AreaTable.dbc` using the 3.3.5 field counts. Loading screen, sound, music, liquid and light ids stay 0. The area bit is the area id, and the readme says it has to be free.

## 0.1.1

- ADT tiles now carry an MCIN index and store chunk height in the middle position float, with horizontal position in 3.3.5 world space.
- Creature, waypoint, and playercreateinfo coordinates are converted into that same world space. Capital teleports stay on the stored game_tele coordinates.

## 0.1.0

- First runnable World Zone Studio: FastAPI, WZSP, race library, importer, world-design approval, population, Dev Menu look encoding, enemy ecology, level 1–10 quest chain, AzerothCore SQL, structural map writer, validation gates, and the React studio.
- Dev Menu option tables and the RaceGuide allocation snapshot are included as data, with the source commit recorded. The Lua and C++ are not vendored.
- Client load, in-game play, MySQL apply, MPQ extraction, TrinityCore SQL, and Tauri are explicitly not done.
