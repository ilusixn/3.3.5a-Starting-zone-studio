# Changelog

## 0.1.1

- ADT tiles now carry an MCIN index and store chunk height in the middle position float, with horizontal position in 3.3.5 world space.
- Creature, waypoint, and playercreateinfo coordinates are converted into that same world space. Capital teleports stay on the stored game_tele coordinates.

## 0.1.0

- First runnable World Zone Studio: FastAPI, WZSP, race library, importer, world-design approval, population, Dev Menu look encoding, enemy ecology, level 1–10 quest chain, AzerothCore SQL, structural map writer, validation gates, and the React studio.
- Dev Menu option tables and the RaceGuide allocation snapshot are included as data, with the source commit recorded. The Lua and C++ are not vendored.
- Client load, in-game play, MySQL apply, MPQ extraction, TrinityCore SQL, and Tauri are explicitly not done.
