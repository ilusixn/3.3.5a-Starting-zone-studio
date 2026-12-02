# Technical research

Sources were read from GitHub during this build. Nothing below is a guess about a file that was not opened.

## Dev Menu

Repository `ilusixn/ilusixn-dev-menu`, default branch `main`, commit `66feceeaa14fb1d4668c97a7185174a391b99a8c`. No SPDX license was found, so the Lua and C++ sources are not vendored.

`src/DevMenu.cpp`:

- `OUTFIT_BASE_ENTRY = 68`. New humanoid templates are clones of that creature.
- `PackOutfit` writes `race,gender,skin,face,hair,hairColor,facial`, then 11 armor ints and 3 weapon ints. When extra look bits exist it appends `;extra=<int>`.
- `UNIT_FLAG2_MIRROR_IMAGE = 0x10`. Stock clients only show a mirror-image race whose model is already on that client.
- The client message can carry a tail (`DMX1`) that stock clients ignore. Custom looks that need the adapter need the custom client, or a bake that produces real display rows.
- `tools/bake/bake.py` paints CharSections into BLP, writes `CreatureDisplayInfo` / `CreatureDisplayInfoExtra` into an MPQ, and skips races the client does not have. It needs the client Data MPQs, MySQL, and Pillow. It was not run here.

`client/DevMenu/DevMenu_CoA.lua` option tables were extracted into `backend/app/data/devmenu_coa_adapter.json` (25 race ids, 39 gender rows). The Lua file is not copied. Names are not in that file.

## Custom races

`ilusixn/CustomRacesCoa` tag `coa-custom-2.0.6`, commit `c317f57cd49931ab576d95a3e995eb8d114a595a`. License SPDX is `NOASSERTION`. The RaceGuide `allocation.json` snapshot is stored with that attribution. Its ids (naga 54, and the others in the file) are a historical retroport allocation. They are not ChrRaces rows and they are not the Dev Menu adapter ids. The Naga allocation also lists class 10, which is not a 3.3.5 class, so playercreateinfo never writes it.

## AzerothCore

Column lists come from `data/sql/base/db_world` on the master tree retrieved for this build. SmartAI ids were read from `SmartScriptMgr.h` and the teleport body from `SmartScript.cpp`:

- Follow action 29: distance, angle, end creature entry, credit, credit type, alive state.
- Teleport action 62: `action_param1` is map id. `SmartScript.cpp` teleports each resolved player target to `target_x/y/z/o`. The exporter therefore targets the quest-reward invoker and stores the capital coordinates on the row.
- Capitals are the `game_tele` coordinates named in `constants.py`.
- Experience to reach level 10 is the sum of `player_xp_for_level` rows 1 through 9: 27600. Quest XP itself is `RewardXPDifficulty` into `QuestXP.dbc`, which is not shipped here.

## Map chunks

Public wowdev descriptions of v18 (build 12340): magic reversed, MVER 18, MCNK header 128 bytes, MCVT 145 floats, WDT MAIN 64×64 of 8 bytes, WDL MAOF plus 545 int16 MARE samples. The writer round-trips through this repository's reader. That is the tested claim. Client load is not.

## Tools that were not bundled

Noggit3, Noggit Cinder, Noggit Crimson, Clanker, pywowlib, StormLib, WoW Asset Harvester, and the map asset parser were reviewed as existing tools. None are copied into this repository. MPQ extraction needs StormLib or an equivalent, and that dependency is not linked.
