# hl1: Half-Life map checks on the Linux rig

Scripts the hl1 team member used for t0a0* and c0a0 .. c1a4j (notes and
results: Documentation/ios-team/hl1-checklist.md). They import `drive.py`'s
`Rig` from the directory above and run as the rig user under xvfb-run, like
drive.py (see ../README.md). They read the maps' BSPs from the rig's game
root only to find entities; nothing from the game data is written anywhere
but OUT, which stays outside the repository.

- `bspents.py`: a BSP's entities and brush model bounds; `entry_point()` finds
  where in a trigger_changelevel a walking player would land without touching
  the next map's way back.
- `hl1trans.py W OUT maps [+cvar value...]`: every trigger_changelevel of each
  map: impulse 101, health 73, player into the trigger (or, for a named one
  the map fires itself, at the landmark and `ent_fire <name> use`); checks the
  new map, the offset from the landmark, health and the carried weapons.
- `hl1map.py W OUT maps [soak]`: per map, soak, then save/load and
  quicksave/quickload with the game paused around them, comparing entities;
  then loads the previous map's save.
- `pickups.py W OUT maps`: puts the player on every item/weapon/ammo.
- `ride.py W OUT start stop seconds`: lets the game run, logs each level change
  it makes by itself (the tram ride).
- `scenario.py W OUT map seconds steps...`: scripted play (at:, use:, touch:,
  wait:, cmd:, mark:) watching for level changes: lifts, door rooms, the
  resonance cascade.
- `slprobe.py`, `trainwatch.py`: one entity's state across a save/load, a
  train's position over time.
- `sparks.py`, `sparks8.sh`: the c0a0b sparks crash check, 8 runs (needs
  `mkw2.sh`'s second game root for 2 at a time).

`XASH_RIG_SNDLOG=1` (the rig's soundlog.patch) prints every sound started as
`RIGSND <entity> <channel|amb> <name>`; sentences show as `!<index>`.
- trigwalk.py W OUT MAP[,MAP...]: god+notarget, player put inside every trigger_once/multiple
  in BSP order for DWELL (3) s; walk.tsv: sounds, sentences, suspicious console lines per trigger.
- poolgrow.py W OUT N MAP...: loads the maps N rounds, `memlist` after each (pools.txt).
  For leak stacks: XASH_RIG_KEEPLIBS=1 and ASAN_OPTIONS=...:fast_unwind_on_malloc=0.
