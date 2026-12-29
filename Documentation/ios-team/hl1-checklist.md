# hl1: Hazard Course and Half-Life c0a0 .. c1a4j

Member hl1, branch team/hl1. Linux rig only (scripts/ios/rig, ASan build,
gles3compat under Xvfb); nothing here is proven on a phone unless it says so.
No game data, screenshots or text from it in this file: map and entity names only.

## Tools (in /home/rig/tools, outside the repo; copies to be committed under scripts/ios/rig/ once stable)

- bspents.py: reads a BSP's entity lump (trigger_changelevel targets, landmarks).
- hl1trans.py W OUT maps: for each trigger_changelevel of each map: map, impulse 101,
  health 73, player moved into the trigger (`ent_fire 1 set origin`), the game changes
  level by itself (or `ent_fire <name> use` after 6 s for named, use-fired ones);
  checks new map, offset from landmark, health, carried weapon_* count.

## Map order (task 1)

From the BSPs' trigger_changelevel: fixed drive.py CHAIN (b325cc5): c1a0e before c1a0c,
c1a3d before c1a3a, c1a2d after c1a2; added `--chain hazard` (t0a0 t0a0a t0a0b1 t0a0b2 t0a0c t0a0d;
t0a0b is an older copy nothing leads to). Data quirks (same on PC, not bugs):
c1a0b->c1a0c changelevel names landmark c1a0btoc that c1a0c lacks (named, never fired);
sprites/hud.txt says 257 sprites, has 247.

## Bugs

- HL1-1 (fixed aae3512) crash: gl2_shim GL2_FlushPrims base-vertex quad draw passed the
  wrong index range; Mesa read outside what it fetched, SIGSEGV in CL_DrawTracers.
  Repro: `map c0a0b`, ~30 s, the sparks under the tram (also hit on c1a1a). Before 8/8 crash,
  after 8/8 alive (Linux rig, sparks.py / sparks8.sh). Phone path: probably not taken
  (GLES 3.0 has no base-vertex draw) - open question to lead.
- HL1-2 (not fixed, hlsdk client) ASan new-delete-type-mismatch every level load:
  CVoiceStatus::FreeBitmaps deletes vgui_LoadTGANoInvertAlpha's 64-byte bitmaps as 48-byte.
- HL1-3 (reported, not mine) crash handler never exits on Linux (SDL message box waits);
  on iOS same MessageBox from inside the signal handler - check on a phone.

## Transitions (hl1trans.py, every trigger_changelevel of every map, ASan rig)

First sweep, after HL1-1: every walk-in (touch) transition lands on the right map, dxy 0-12 from
the landmark offset, health 73 and 14/14 weapons carried. Failures were all use-only triggers
(tiny brushes in elevator ceilings / tram, fired by multi_manager, doors or lifts) that the
harness had teleported the player into: in the new map the twin brush sits at the same place
and the level bounced back and forth. Rerun fires those as the map does (player at the landmark,
`ent_fire <name> use`). t0a0b2->t0a0b1 is USEONLY (spawnflags 2) and nothing fires it: expected.

## Checklist

| map | checked | result | bugs |
|-----|---------|--------|------|
