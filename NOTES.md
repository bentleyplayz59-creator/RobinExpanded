# RobinExpanded development notes

## Grand Barn custom interior milestone

- Building ID: `{{ModId}}_GrandBarn`.
- Exterior texture: original custom `GrandBarn.png`, 144x128 pixels; placement footprint is 9x4 tiles.
- Upgrade source: vanilla Deluxe Barn.
- Interior asset: `Maps/{{ModId}}_GrandBarn`, loaded from `assets/maps/GrandBarn.tbin`.
- Custom interior: 35x23 tiles, expanded from the user-supplied vanilla `Barn3.xnb` map (25x15).
- Preserved map layers: `Back`, `Buildings`, `Front`, and `Paths`.
- Preserved vanilla tile properties and interior structure; extended the outer boundary around the larger room.
- Vanilla tilesheets referenced: `coopTiles` and `paths`. They are not redistributed; Content Patcher resolves map tilesheets from the game's `Content/Maps` folder.
- Location type: `StardewValley.AnimalHouse`.
- Capacity: 20 barn animals; pregnancy enabled.
- Hay capacity: 600.
- Feed hopper: `(BC)99` at accessible floor tile `(8,7)`, indestructible and functional for hay storage/animal feeding.
- Lower feeding trough/bar moved to row 21, directly above the bottom doorway threshold.
- Lower hay patches extended downward through rows 1720; doorway and warp row remain unchanged.
- Exterior animal door: 2x2 tiles.
- Construction: 40,000g, 600 wood, 350 stone, 100 hardwood, three days.

## Source map inspection

The supplied `Barn3.xnb` is an XNB v5 asset containing a MonoGame LZ4-compressed `tBIN10` map payload. The map was decoded, parsed, and expanded into a raw `.tbin` asset. The source map uses the `coopTiles` and `paths` tilesheets. The repository stores a zlib-compressed copy to keep the source compact; GitHub Actions expands it to `GrandBarn.tbin` in the installable ZIP.

No vanilla map or tilesheet images are included in the mod.

## Android test checklist

1. Confirm SMAPI and Content Patcher load the pack without errors.
2. Confirm Robin offers Grand Barn as an upgrade from a Deluxe Barn.
3. Upgrade a disposable test-save barn; confirm the 9x4 footprint and exterior doors.
4. Enter the building and confirm the expanded 35x23 interior renders correctly.
5. Confirm the player exit warp returns to the Farm.
6. Confirm the feed hopper appears at `(17,3)` and is usable.
7. Confirm animals can move through the barn and access troughs.
8. Confirm 20-animal capacity, hay storage, feeding, and pregnancy.
9. Save, quit, reload, and re-check the building and animals.

Static validation and GitHub Actions packaging do not prove runtime behavior. Android in-game testing is still required.

## Roosthaven Coop upgrade

- Building ID: `{{ModId}}_RoosthavenCoop`; display name: **Roosthaven Coop**.
- Upgrade source: vanilla `Deluxe Coop`.
- Exterior: custom 144×128 texture; 9×4 placement footprint. Main source rectangle is 144×112; the final 16px strip contains closed/open animal-door sprites. The generator checks the supplied `Coop.png` and vanilla `Buildings.json` exterior conventions.
- Interior source: uploaded `References/Coop3.json` and `References/Coop3.tbin`. Original 23×10 Coop3 room retained at top; thirteen additional floor rows inserted above the original bottom threshold, producing a 23×23 room.
- Vanilla interior sheets retained: `coopTiles` (4×19) and `paths` (4×6), both 16×16. The pack doesn't redistribute game tilesheets.
- Original Back, Buildings, Front, and Paths layers, tile IDs, wall details, fixtures, tile properties, and path tiles are preserved. New rows extend floor and side walls; original bottom doorway remains at the bottom.
- Interior warp: `4 23 Farm 21 11`; produce area: `2 4 19 18`.
- Capacity: 20 Coop animals; `ValidOccupantTypes` remains `["Coop"]`; pregnancy remains disabled.
- Preserved Deluxe Coop features: incubator `(BC)101` at [2,3], feed hopper `(BC)99` at [3,3], incubator mail unlock, and all three `IndoorItemMoves` rules.
- HayCapacity remains the vanilla Coop value (0). Construction: 30,000g, 600 wood, 300 stone, 100 hardwood, three days.
- `tools/generate_roosthaven_coop.py` creates the sprite and expanded map on GitHub Actions from the uploaded references. Android in-game testing remains required.
