# RobinExpanded development notes

## Current implementation status

- The project is a pure Content Patcher pack; it does not need a custom DLL for its current feature set.
- The Grand Barn currently upgrades from the vanilla Deluxe Barn and defines a 9x4 exterior, 20 animal capacity, and 600 hay capacity.
- The current IndoorMap is still Barn3. The promised larger custom interior is NOT implemented yet.
- The current building entry does not define IndoorItems for a hay hopper or IndoorItemMoves for upgrade migration. These must be addressed as part of the custom interior milestone.
- The exterior door coordinates and sprite alignment have not been validated in-game.
- No Android/SMAPI in-game test has been completed.

## Verified Stardew 1.6 map/building requirements

References checked 2026-11-27:
- https://stardewvalleywiki.com/Modding:Buildings
- https://stardewvalleywiki.com/Modding:Maps
- https://stardewmodding.wiki.gg/wiki/Tutorial:Adding_a_New_Farm_Building
- https://github.com/Pathoschild/StardewMods/blob/develop/ContentPatcher/docs/author-guide/action-load.md

Important implementation details:

1. IndoorMap is the map asset name under Maps/; IndoorMapType must use a supported vanilla location class. Animal housing uses StardewValley.AnimalHouse.
2. The custom map must be loaded as a unique asset, for example Maps/{{ModId}}_GrandBarn, with a Content Patcher Load change whose FromFile points to the TMX in this pack.
3. Animal-house maps need suitable Back-layer Trough tile properties and produce zones. Barn animal doors are 2x2 tiles; verify the map's exit warp and the building's exterior AnimalDoor coordinates together.
4. Since Stardew Valley 1.6, the hay hopper is an IndoorItems entry using (BC)99; the old map-level Feed property is deprecated.
5. Use IndoorItemMoves to migrate existing interior items during the Deluxe Barn upgrade. Determine the source hopper/furniture coordinates from the actual vanilla Deluxe Barn map before defining moves; do not guess.
6. Start map authoring from a verified vanilla animal-house map rather than a blank TMX, so required layers, tile data, tilesheets, and map properties are preserved. Keep vanilla game art out of this public repository; use the game's installed assets as references and only include original custom art where needed.
7. The player's entry position is one tile north of the first warp in the interior map's warp list. Ensure the first warp and door landing are deliberate.
8. A successful static validator and ZIP build do not prove the interior works in game. Verify map load, player entry/exit, animal pathing, trough feeding, hopper, animal capacity, upgrade item migration, and existing animal preservation in SMAPI.

## Automated packaging

.github/workflows/build.yml runs on push to main, pull requests to main, and manual dispatch. It runs python tools/validate_pack.py, creates dist/RobinExpanded.zip containing the RobinExpanded/ install folder, checks required ZIP entries and unsafe paths, and uploads the RobinExpanded-Content-Patcher-Pack Actions artifact.

The first successful run was 46050928904 on commit 8358969ed63a9854d9f1a4afc0c6d5879086b60d. The artifact expires after 30 days.

## Unverified values and tests

- Vanilla Deluxe Barn construction data, exact interior hopper coordinate, and map-specific tile/warp data still need verification against the actual Stardew 1.6.15 game data.
- HumanDoor, AnimalDoor, and the widened 9x4 sprite need in-game alignment testing.
- The 9x4 footprint change on upgrade may affect placement/collision; test on a disposable save before treating it as safe.
