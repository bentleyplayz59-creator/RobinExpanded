# RobinExpanded development notes

## First usable Grand Barn milestone

The first release candidate is a Content Patcher-only upgrade from the vanilla Deluxe Barn.

- Building ID: `{{ModId}}_GrandBarn`.
- Exterior texture: original custom `GrandBarn.png`, 144x128 pixels. Its texture-sheet dimensions are distinct from the 9x4-tile building placement footprint.
- Upgrade source: `Deluxe Barn`.
- Interior: reuses the installed vanilla `Maps/Barn3` asset. No vanilla map or tilesheet is redistributed in this repository.
- Location type: `StardewValley.AnimalHouse`.
- Capacity: 20 occupants; `ValidOccupantTypes` includes `Barn`; pregnancy enabled.
- Hay capacity: 600.
- Feed hopper: `(BC)99` at interior tile (6,3), indestructible. The same vanilla Barn3 interior is used, so no interior coordinate migration is configured.
- Exterior animal door: 2x2 tiles, as required for barn animals.
- Construction: 40,000g, 600 wood, 350 stone, 100 hardwood, three days.

## Barn3.xnb inspection

The user supplied the original `Barn3.xnb`. It is an XNB v5 file with the MonoGame LZ4 compression flag (0x40). The payload was decompressed successfully in the development environment to exactly 7,493 bytes; it contains an `xTile.Pipeline.TideReader` / `tBIN10` map payload. The embedded map metadata includes `Warp`, `ProduceArea`, `AmbientLight`, `AutoFeed`, and `Trough` data. Its internal map label is `Barn1`; the game asset path remains `Maps/Barn3`.

This inspection does not mean the binary map is included in the pack. Content Patcher loads the game's own `Barn3` asset through the `IndoorMap` field.

## Deliberate first-version scope

The first usable tier reuses the vanilla Barn3 interior rather than shipping a larger custom interior. This avoids distributing vanilla game assets and avoids inventing map tilesheet data. A larger bespoke interior can be a later update after its map, trough zones, warp, and item migration are authored and tested.

## Android test checklist

1. Confirm SMAPI and Content Patcher load the pack without errors.
2. Confirm Robin offers Grand Barn as an upgrade from an existing Deluxe Barn.
3. Upgrade a disposable test-save barn; confirm the building footprint and exterior door positions.
4. Enter and leave the interior; confirm the player warp is correct.
5. Confirm the feed hopper is present and usable.
6. Confirm barn animals can leave and return through the 2x2 door.
7. Confirm 20-occupant capacity, hay storage, feeding, pregnancy, and animal preservation.
8. Save, quit, reload, and re-check the upgraded building and its animals.

The static validator and ZIP workflow do not prove runtime behavior. No Android in-game test has been performed by the developer environment.
