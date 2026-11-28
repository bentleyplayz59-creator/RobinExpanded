# References

Reference files and screenshots for the Coop3 building (Stardew Valley 1.6, Android).

- `Coop3.json` – the Coop3 building data
- `134336.jpg` – Coop3 exterior on the farm
- `134333.jpg` – Coop3 interior (bug area circled in red)

## Bugs found (tested in-game with a no-clip mod)

1. **The door can't be opened or closed.** It doesn't behave like the vanilla Coop door. The animated door is not working at all.
2. **The door is too small.** Its sprite/animation does not span the whole doorway spot on the building. It should cover the full width of the opening.
3. **There is no way to get inside the building normally.** I could only enter with the no-clip mod. The entrance warp/action tile needs to line up with the doorway so a player can walk in.
4. **The red-circled area in the interior screenshot is a hole.** Floor at the bottom-left of the interior sticks out past the wall, so the player can walk under the map and get lost. Close it off (add walls or remove those tiles).
5. **The black line at the top of the interior is in the wrong place.** It should be moved all the way down to the correct wall/floor boundary.
6. **Hay is missing.** Add hay all around the interior floor.

## Fix checklist

- [ ] Make the door open and close like the vanilla Coop door
- [ ] Make the door cover the full doorway width
- [ ] Make the building enterable by walking in
- [ ] Close the gap at the bottom-left so the player can't leave the map
- [ ] Move the black line at the top all the way down
- [ ] Add hay all around the interior
