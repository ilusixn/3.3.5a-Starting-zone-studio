# Roadmap

Done in this build:

- Research notes for the Dev Menu outfit protocol, the CoA look adapter, the RaceGuide allocation, AzerothCore columns, SmartAI follow and teleport, capital coordinates, and the v18 ADT/WDT/WDL chunk layout.
- WZSP save, snapshot and rollback.
- Race library with the two id spaces kept apart, plus a ChrRaces/CharSections reader that refuses unexpected record sizes.
- Importer for mixed files, including unknown files and MPQ detection without extraction.
- Terrain from ADT chunk centers or a labeled synthetic heightfield.
- World proposal, approval, rejection, region move and lock.
- Population, Dev Menu look encoding, enemy territories, camps, patrols, pull warnings, quest chain, prop notes.
- AzerothCore SQL and rollback limited to the inserted ids. Structural ADT/WDT/WDL writer.
- Twenty-three validation gates, batch step/pause/resume/cancel, similarity report.
- React studio covering the requested sections.

Not done, and not pretended:

- A 12340 client load of any generated ADT, DBC patch, or baked display.
- An in-game playthrough from level 1 to a capital.
- Applying SQL to MySQL. The file is the deliverable.
- StormLib extraction, Noggit remote control, VMap/MMap generation.
- A TrinityCore 3.3.5 column adapter (`modelid` instead of `creature_template_model`).
- A Tauri shell. Rust is not available here.
- Quest XP totals. `QuestXP.dbc` is not in this repository, so the progression gate stays a warning.
- Creature binding by verified lore. Binding is a name match against the brief you wrote.

Next work, in order: load one generated structural ADT in a 12340 client and record the result; bake one Dev Menu outfit with the existing bake tool and view it on a client that has the race model; apply `world.sql` to a disposable AzerothCore database and fix whatever the core rejects; only then play the 1–10 chain.
