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
- HL1-2 (fixed 6f77505, build-time hlsdk patch patch_hlsdk_voice) leak + ASan
  new-delete-type-mismatch at every level load: CVoiceStatus::VidInit frees and reloads ten
  VGUI bitmaps, VGUI's Bitmap never frees its pixels, and the speaker icon (an Image*) was
  deleted as an Image. ~14 KB of malloc a map load. Before: LSan (XASH_RIG_KEEPLIBS=1) 9
  setSize blocks a load + 1 mismatch a load; after: none, no mismatch; 16 loads vs 4 loads
  differ by 192 bytes (the 16-byte BorderLayout VGui_Startup news each load, not fixed:
  ~1.6 KB per 100 loads). PC's VGUI leaks the same.
- HL1-4 (fixed 8a96cd9, ref/gl + ref/soft) leak at every map load: R_ClearDecals zeroed the
  decal pool without freeing each decal's poly (Render Zone pool). Before: Render Zone
  +11.2 KB per round of c1a0+c1a1 (6 rounds), pools +0.57 MB per 43-map lap (3 laps, plain
  build); after: Render Zone flat 11.50 KB over 6 rounds, pools 20.42 -> 20.42 MB lap end.
  ref_gl also clears the pool before freeing r_temppool at shutdown (no double free on a
  renderer restart; restart itself not exercised: no vid_restart command on the rig).
- HL1-3 (reported, not mine) crash handler never exits on Linux (SDL message box waits);
  on iOS same MessageBox from inside the signal handler - check on a phone.

## Transitions (hl1trans.py, every trigger_changelevel of every map, ASan rig)

First sweep, after HL1-1: every walk-in (touch) transition lands on the right map, dxy 0-12 from
the landmark offset, health 73 and 14/14 weapons carried. Failures were all use-only triggers
(tiny brushes in elevator ceilings / tram, fired by multi_manager, doors or lifts) that the
harness had teleported the player into: in the new map the twin brush sits at the same place
and the level bounced back and forth. Rerun fires those as the map does (player at the landmark,
`ent_fire <name> use`). t0a0b2->t0a0b1 is USEONLY (spawnflags 2) and nothing fires it: expected.

## Scripted play (trigwalk.py: god+notarget, player put inside every trigger_once/multiple in BSP order, 3 s each)

NPC speech and scripts fire in every map with scripted triggers (sentence counts in the
table). Console complaints seen are all developer-2 AI notes from the out-of-order walk
(script can't find monster / Schedule Failed / Failed to move: the monster is busy, dead or
elsewhere), the same messages as PC; no engine errors, no ASan errors apart from HL1-2.
Not proven: that each scripted sequence plays as a player walking the map in order sees it.

## Memory (plain build, drive.py 3 laps of these 43 maps, dwell 5 s, /home/rig/mem*/memory.tsv)

Before HL1-4: RSS 258 -> 280 MB, flat from lap 2; pools +0.57 MB a lap (every map).
After HL1-4: pools flat (lap ends 20.42, 20.42, 20.42 MB); RSS lap 3 - lap 2 within +-4 MB.
After HL1-4 + HL1-2 (6f77505): pools 20.42 MB at all three lap ends, per map lap 3 - lap 1
within +-0.12 MB; RSS lap ends 265.9 / 266.7 / 265.9 MB; no errors in the console.

## Checklist

Checked on the ASan rig (Linux), 8a96cd9 or earlier. "exits": every trigger_changelevel
(hl1trans.py) plus the real routes in Transitions. "save/load+quick": hl1map.py (pause,
save, load, quicksave, quickload, entity compare; prev-map save loaded here).

| map | checked | result | bugs |
|-----|---------|--------|------|
| t0a0 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload n/a (first map); 10 sentences in trigger walk; start map; hologram scripts speak | - |
| t0a0a | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 6 sentences in trigger walk | - |
| t0a0b1 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 4 sentences in trigger walk | - |
| t0a0b2 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 4 sentences in trigger walk; way to t0a0b1 is USEONLY, nothing fires it (data) | - |
| t0a0c | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 3 sentences in trigger walk | - |
| t0a0d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 2 sentences in trigger walk; trigger_endsection ends the course (back to menu), as on PC | - |
| c0a0 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk; tram ride c0a0..c0a0e by itself 292 s | - |
| c0a0a | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; tram map (not walked) | - |
| c0a0b | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; tram map (not walked); HL1-1 crash here (sparks), fixed | HL1-1 |
| c0a0c | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; tram map (not walked); tram moving: transition dxy 48 (moving train) | - |
| c0a0d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; tram map (not walked) | - |
| c0a0e | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 1 sentences in trigger walk; walk-out trigger -> c1a0 after ~4 s | - |
| c1a0 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 11 sentences in trigger walk | - |
| c1a0d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 6 sentences in trigger walk | - |
| c1a0a | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 1 sentences in trigger walk | - |
| c1a0b | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 6 sentences in trigger walk; c1a0b->c1a0c changelevel names a landmark c1a0c lacks (data, never fired) | - |
| c1a0e | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 9 sentences in trigger walk; resonance cascade: motor button, cart push -> c1a0c in 64 s, teleports/sentences, no errors | - |
| c1a0c | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 4 sentences in trigger walk | - |
| c1a1 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 1 sentences in trigger walk | - |
| c1a1a | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 0 sentences in trigger walk; HL1-1 crash also hit here, fixed | HL1-1 |
| c1a1f | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 1 sentences in trigger walk; ambient_generic sound file missing (data, PC same) | - |
| c1a1b | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk | - |
| c1a1c | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 0 sentences in trigger walk | - |
| c1a1d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 0 sentences in trigger walk | - |
| c1a2 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 4 sentences in trigger walk | - |
| c1a2d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 0 sentences in trigger walk | - |
| c1a2a | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 18 sentences in trigger walk | - |
| c1a2b | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 2 sentences in trigger walk | - |
| c1a2c | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 3 sentences in trigger walk | - |
| c1a3 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 16 sentences in trigger walk | - |
| c1a3d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 4 sentences in trigger walk | - |
| c1a3a | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 5 sentences in trigger walk | - |
| c1a3b | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 6 sentences in trigger walk; osprey flies (moved during save frames) | - |
| c1a3c | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 3 sentences in trigger walk; osprey flies | - |
| c1a4 | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk | - |
| c1a4k | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk; lift (use *26) -> c1a4b in 16 s | - |
| c1a4b | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk; door rooms one-way by design (door1 START_OPEN) | - |
| c1a4f | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 2 sentences in trigger walk; rocket scientists speak | - |
| c1a4d | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 0 sentences in trigger walk | - |
| c1a4e | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk; no info_player_start: `map c1a4e` drops the player (PC same); reached via c1a4d | - |
| c1a4i | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 2 sentences in trigger walk; door3/door5 -> c1a4b; barneys speak | - |
| c1a4g | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: movers/gibs only; prevload ok; 0 sentences in trigger walk; func_pushables moved during save frames | - |
| c1a4j | load, exits, save/load+quick, prev-map save, trigger walk | OK; save/load diffs: 0; prevload ok; 0 sentences in trigger walk | - |
