# Robin Expanded

A Stardew Valley Content Patcher pack by Bentley Playz.

The pack adds the **Grand Barn**, an upgrade from the vanilla Deluxe Barn. It uses a custom 9x4 exterior and an expanded 35x23 barn interior based on the supplied vanilla Barn3 map. It supports up to 20 barn animals, pregnancy, and 600 hay capacity. The feed hopper is placed inside the building.

## Requirements

- Stardew Valley 1.6
- SMAPI 4.0.0 or newer
- Content Patcher 2.5.0 or newer

## Install

Extract the `RobinExpanded` folder into the game's `Mods` folder.

## Map assets

The custom interior is packaged as `assets/maps/GrandBarn.tbin`. It references the game's existing `coopTiles` and `paths` tilesheets; those vanilla assets are not redistributed.

## Testing

GitHub Actions validates and packages the Content Patcher pack. Android/SMAPI in-game testing is still required before the building and interior are considered fully verified.

## Buildings

- **Grand Barn** — an upgrade from the Deluxe Barn with room for 20 barn animals.
- **Roosthaven Coop** — an upgrade from the Deluxe Coop with a 9×4-tile exterior, expanded 23×23 interior, and room for 20 coop animals. It retains the vanilla incubator, feed hopper, Coop animal type, and non-pregnancy behavior.

The Roosthaven Coop interior is expanded from the supplied vanilla Coop3 map reference. The installable pack uses the game's vanilla `coopTiles` and `paths` tilesheets rather than bundling duplicate game assets.
