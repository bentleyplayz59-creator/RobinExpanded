# RobinExpanded development notes

## Integrated SMAPI conversion

- The project remains one mod with one identity: `BentleyPlayz.RobinExpanded`.
- The mod now uses an `EntryDll` manifest and the SMAPI Content API. SMAPI manifests cannot declare both `EntryDll` and `ContentPackFor`, so the previous Content Patcher-only manifest was converted rather than adding a second companion mod.
- `RobinExpanded/content.json` remains the central content definition. The code mod reads its supported `Load` and `EditData Data/Buildings` entries and applies them through SMAPI.
- `tools/prepare_mod_data.py` extracts the building entries and resolves `{{ModId}}` into `assets/data/buildings.json`; the mod loads that typed data using SMAPI's game-aware content loader.
- The code mod loads the existing PNG and tBIN assets through `AssetRequested`, and adds both building definitions to the effective `Data/Buildings` dictionary.
- No Content Patcher dependency or companion mod is required.

## Automatic diagnostics

- Runs after `GameLoop.SaveLoaded`.
- Manual command: `robinexpanded diagnose`.
- Checks the content definition and referenced files, effective `Data/Buildings` and `Data/FarmAnimals`, both building registrations, upgrade targets, occupant types, AnimalHouse map types, capacities, map/texture loading, and animal purchase requirement chains.
- Exports effective `Data/Buildings` and `Data/FarmAnimals` snapshots plus JSON and text reports under `RobinExpanded/diagnostics/`.
- Diagnostics are read-only and do not mutate the save or game data.

## Grand Barn

- Building ID: `BentleyPlayz.RobinExpanded_GrandBarn`.
- Upgrade source: vanilla Deluxe Barn.
- Exterior: 9x4 placement footprint, 144x128 texture.
- Interior: custom 35x23 AnimalHouse map; the game’s vanilla `coopTiles` and `paths` sheets are referenced, not redistributed.
- Capacity: 20 Barn animals; pregnancy enabled; hay capacity 600.
- Animal door: 2x2 tiles.
- Construction: 40,000g, 600 wood, 350 stone, 100 hardwood, three days.

## Roosthaven Coop

- Building ID: `BentleyPlayz.RobinExpanded_RoosthavenCoop`.
- Upgrade source: vanilla Deluxe Coop.
- Exterior: 9x4 placement footprint, 144x128 texture.
- Interior: expanded 23x23 AnimalHouse map using the game’s vanilla `coopTiles` and `paths` sheets.
- Capacity: 20 Coop animals; pregnancy disabled; vanilla incubator and feed hopper retained.
- The CI asset generator and validator retain the existing Roosthaven Coop layout and door assets. No Coop gameplay behavior is intentionally changed by the diagnostics conversion.

## Build and validation

GitHub Actions compiles the checked-in C# source using `Pathoschild/SMAPI-ModBuildWorkflow/add-build-environment@v1`, packages the mod, verifies the DLL/manifest/content/assets inside the ZIP, and uploads the installable ZIP. The Android in-game test remains a separate validation stage.

## Roosthaven Coop exterior door and collision alignment

- The Roosthaven Coop placement footprint is 9x4, so its bottom footprint row is tile Y=3 (zero-based).
- The exterior human entrance and animal gate artwork are drawn on that bottom row. Keep HumanDoor at (2,3), AnimalDoor at (3,3) with size 2x1, and the two BuildingToggleAnimalDoor ActionTiles at (3,3) and (4,3).
- Keep every CollisionMap cell blocked (four rows of nine X characters). Do not create walkable O cells under the exterior door/gate artwork: that lets the farmer walk into the building footprint and behind the sprite instead of interacting from outside.
- The CI validator checks door/action coordinates, verifies the draw-layer pixel Y equals (Size.Y - 1) * 32, and requires the complete footprint to remain blocked. This catches regressions where a larger footprint is added but the door coordinates stay on the old 3-row layout.
- This is an exterior-only correction. Do not modify the Roosthaven interior map as part of this fix.

## Roosthaven Coop interior revision (0.1.9-alpha)

- The interior map is generated at build time by `tools/generate_roosthaven_coop.py` from the vanilla `Coop3.tbin` reference (23x10 stretched to 23x23). No tbin is committed; fix the generator, not a map file.
- Large line: vanilla Front layer row 8 is the original room's bottom wall edge. It stayed at row 8 after 13 rows were inserted below it, so it floated across the middle of the room with a gap at x=2. The generator now replaces Front row 8 with the plain side-wall row (copy of row 7).
- Vanilla doorway column: Back x=2 in the inserted rows carried the vanilla doorway's `NPCBarrier` property down the whole floor. It is now plain floor.
- Hay: the old scatter used tile 54, which is a plain plank-seam tile, not hay. Real hay tiles in `coopTiles` are 13,14,15,17,18,19,21,22,23 (16,20,24 are wall/window). The generator now places varied clumps (2x2, 3x2 copied from vanilla hay) and single tufts (tile 22) on plain floor only, avoiding the trough rows, the exit aisle (x9-13, y19-21) and the vanilla stack at the lower right. A placement that would overwrite a non-floor tile aborts generation.
- `tools/validate_pack.py` now fails if Front row 8 has a wall line, if real hay counts are too low, or if the NPCBarrier column returns. The previous hay check counted tile 54 and passed falsely.
- Room size is unchanged (23x23). Exterior data (doors, gate, CollisionMap) is untouched.
- Not yet tested in game on Android.
