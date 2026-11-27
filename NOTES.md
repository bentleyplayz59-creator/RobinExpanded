# Dev notes

## Approach
Stardew 1.6 `Data/Buildings` supports `BuildingToUpgrade`, so a Content Patcher pack can add a real upgrade level without C#.
Reference ZIP only contains vanilla art (Barn/Big Barn 112x128 used area) and no maps. Vanilla art is NOT committed (public repo).

## Unverified (must check in game / against unpacked Data/Buildings)
- Vanilla Deluxe Barn BuildCost/materials/Size/AnimalDoor values
- Whether upgrade with a different Size keeps animals/hay and the human door
- Interior map: step 1 reuses Barn3; a larger map is the next step
