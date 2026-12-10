# Robin Expanded

<p align="center">
  <img src="https://img.shields.io/badge/BentleyPlayz-Creator-8B5CF6?style=for-the-badge" alt="BentleyPlayz Creator" />
  <img src="https://img.shields.io/badge/Stardew%20Valley-1.6-2EA44F?style=for-the-badge" alt="Stardew Valley 1.6" />
  <img src="https://img.shields.io/badge/SMAPI-4.x-2563EB?style=for-the-badge" alt="SMAPI 4.x" />
  <img src="https://img.shields.io/github/actions/workflow/status/bentleyplayz59-creator/RobinExpanded/build.yml?branch=main&style=for-the-badge&label=build" alt="Build status" />
</p>

<p align="center">
  <a href="https://nightly.link/bentleyplayz59-creator/RobinExpanded/workflows/build/main/RobinExpanded-Integrated-SMAPI-Mod.zip"><img src="https://img.shields.io/badge/DOWNLOAD-Latest%20Build-16A34A?style=for-the-badge&logo=githubactions" alt="Download latest successful build artifact" /></a>
  <a href="https://github.com/bentleyplayz59-creator/RobinExpanded/releases"><img src="https://img.shields.io/badge/ALPHA%20DOWNLOAD-GitHub%20Releases-7C3AED?style=for-the-badge&logo=github" alt="Alpha releases" /></a>
  &nbsp; <a href="https://discord.gg/g88sJZpdq9">Discord Support</a>
</p>


A single-folder Stardew Valley SMAPI mod by Bentley Playz.

Robin Expanded adds two animal-building upgrades:
- **Grand Barn**, an upgrade from the vanilla Deluxe Barn with a 9x4 exterior, expanded 35x23 AnimalHouse interior, 20 Barn occupants, pregnancy support, and 600 hay capacity.
- **Roosthaven Coop**, an upgrade from the vanilla Deluxe Coop with a 9x4 exterior, expanded 23x23 AnimalHouse interior, and 20 Coop occupants.

<p align="center"><strong>Development status: Alpha — version 0.1.10-alpha.</strong> Back up your save before testing development builds.</p>

## Requirements

- Stardew Valley 1.6
- SMAPI 4.0.0 or newer

Content Patcher is no longer required. Robin Expanded is one integrated SMAPI code mod; its C# entry point uses SMAPI's Content API to load the existing maps and textures and apply the building definitions from `content.json`. There is no separate companion mod or separately installed content pack.

## Install

Extract the single `RobinExpanded` folder into the game's `Mods` folder. The folder contains the manifest, compiled `RobinExpanded.dll`, content definition, translations, and assets.

## Automatic diagnostics

When a save finishes loading, Robin Expanded automatically:
- checks its manifest, `content.json`, generated building data, maps, and textures;
- reads the effective loaded `Data/Buildings` and `Data/FarmAnimals` assets;
- checks the Grand Barn and Roosthaven Coop upgrade chains, occupant types, AnimalHouse map types, and animal purchase requirements;
- exports the effective data and a diagnostic report into `RobinExpanded/diagnostics/`.

Run `robinexpanded diagnose` in the SMAPI console to repeat the inspection manually.

The report files are:
- `diagnostics/latest_report.txt`
- `diagnostics/latest_report.json`
- `diagnostics/Data_Buildings.json`
- `diagnostics/Data_FarmAnimals.json`

Diagnostics are read-only. They do not edit the save or silently rewrite game data. Static CI validation and a successful DLL build do not replace Android in-game testing.


## Support

Join the [BentleyPlayz Discord Support Server](https://discord.gg/g88sJZpdq9) for help and feedback. Static CI checks and a successful build do not replace in-game testing.
