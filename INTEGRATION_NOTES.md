# Integration notes

## Dev Menu

World Zone Studio reuses the outfit byte algorithm and the extracted option table. It does not embed the GM command menu, the client addon, or the bake script.

An appearance is an outfit string plus `coa_npc_outfit`, a cloned template with the mirror-image flag, and a model row copied from creature 68. That is the same mechanism the Dev Menu uses for a preview. It is not a baked `CreatureDisplayInfo` row. Players on a stock client see it only when the race model exists and the mirror-image flag is honored. Races that need the `extra=` tail need the CoA client or a bake. The appearance gate stays `manual_review` until someone marks a look as checked on a client. The studio does not have that flag-setting control yet, on purpose: there is nothing here that can honestly set it.

## RaceGuide

`raceguide_allocation.json` is a factual snapshot so the library can show the historical ids. Export does not copy DBC ranges from it into a patch. Display ids are taken only from an imported ChrRaces row (the 264-byte layout) or left null.

## Server cores

AzerothCore is the writer. TrinityCore 3.3.5 can be selected in settings and then export and SQL preview refuse, because pretending the same `INSERT` fits `modelid1`–`modelid4` would be worse than a clear error.

## Noggit and MPQ

A Noggit project imported as a directory is indexed file by file. ADT/WDT/WDL are parsed. There is no Noggit API call. MPQ files are copied, reported, and left sealed.

## Ids

Default bases, all settings: creature entry 9970001, quest 9960001, creature guid 19000001. They sit under the Dev Menu ranges (clones 9980001–9989999, quests 9990001–9999999). Change them in `data/settings.json` if your database already uses them. The SQL deletes only the ids it inserts.
