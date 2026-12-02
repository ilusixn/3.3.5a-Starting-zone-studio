# Known limitations

- No 3.3.5.12340 client has loaded an ADT, WDT or WDL from this studio. The files round-trip in our reader, and the ADT now has the MCIN table and world positions the client parser is documented to use. That is still not a client load.
- VMaps and MMaps are not produced. A server cannot path a map from the SQL alone.
- NPC looks are Dev Menu outfit strings plus the mirror-image flag. They are not baked display ids. Stock clients will not show a race model they do not have. The `extra=` tail is ignored by stock clients.
- Race 54 and the other RaceGuide ids have no Dev Menu adapter row. Looks for those ids fail until CharSections for that exact id are imported. The library warning says they are a different namespace.
- Creature choice is a name match against your brief. It is not a lore database and it is not a Blizzard faction.
- Patrols and roads do not use a navmesh or WMO collision.
- Quest XP is not computed. `RewardXPDifficulty` is written; `QuestXP.dbc` is absent, so the progression gate stays a warning.
- Collection and exploration objectives are omitted. There is no explore column on `quest_template`, and no item id is invented.
- `AllowableRaces` cannot express race ids above 31. The export writes 0 and tells you to confirm the meaning on your core.
- Class 10 from the Naga allocation is not written. Only class 1 (warrior) is written, and only when map and zone ids exist.
- MPQ contents are not extracted. StormLib is not linked.
- TrinityCore 3.3.5 SQL is not generated.
- Tauri is not built. Rust is not installed in this environment.
- The in-game acceptance test (play level 1–10 and arrive in a capital) has not been run. A project with SQL is not a finished zone.
- Similarity detection is a word and layout-shape comparison. It flags copies; it does not rewrite them.
- Generated personal names are not from `NameGen.dbc`.
