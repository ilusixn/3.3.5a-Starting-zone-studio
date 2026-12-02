# Enemy ecology specification

The director runs after the layout is approved.

## Selection

Keywords are the distinctive words in the race brief and the enemy notes. A catalog row scores when its name contains one of those words. Reaction and biome adjust the score. A row whose level band is far from the territory is penalized. The winner must score at least 5, which means at least one name match. Otherwise the territory stays unbound and the enemy-selection gate fails. No creature is chosen merely because it exists.

Wildlife territories ask for a neutral or passive reaction. Hostile territories ask for a hostile reaction. The same catalog can therefore bind a crab to the near wilds and a raider to the border when both names are in the brief.

## Density

Wildlife slots are rejected when they fall on a steep cell, on water the biome cannot use, on a road, or within `max(14, aggro * 1.5)` yards of another slot. Camps are not circles of identical NPCs: two entrance guards, a leader inset from the entrance, a worker, a patrol, and a lookout on the stronghold. Population is the sum of those roles, and the camp gate fails if the spawn count disagrees.

## Pull risk

A hostile spawn warns when the neighbors inside its detection range (default 20 yards when the creature is unbound) exceed the level limit: 2 through level 3, 3 through level 6, 4 through level 10. The map can draw those radii.

## Patrols

Perimeter loops sit on the camp radius, not on the player road. A waypoint on a steep cell is a warning, not a silent path. MovementType 2 and `waypoint_data` are written only for the patrol-role spawn, and only when a map id exists.

## What this is not

It is not a navmesh. Roads are a greedy low-slope walk. Patrols are not checked against WMO collision. Respawn seconds are written as numbers the core already understands (`spawntimesecs`); they were not timed in game.
