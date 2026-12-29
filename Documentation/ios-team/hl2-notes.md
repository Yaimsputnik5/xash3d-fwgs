# hl2 notes (Half-Life, Power Up .. Endgame: c2a1 .. c5a1)

Branch team/hl2 (from team/rig). Rig: /home/rig (w-asan, w-plain), my scripts in /home/rig/hl2
(copies kept out of the repo unless useful: bspinfo.py reads a BSP's entities and brush bounds).

## Map order (from each BSP's trigger_changelevel / info_landmark)
Real links (-> forward, <- back), first-visit order:
- c1a4j -> c2a1; c2a1 -> c2a1b (side) ; c2a1b <-> c2a1a (dead end) ; c2a1 -> c2a2.
  First-visit order: c2a1 c2a1b c2a1a (back through c2a1b, c2a1) c2a2. CHAIN has c2a1a before c2a1b.
- c2a2 c2a2a; c2a2a -> c2a2b1 and c2a2b2 (b2 dead end off c2a2a); c2a2b1 c2a2c c2a2d c2a2e c2a2f c2a2g;
  c2a2g -> c2a2h (use-only, c2a2gc2a2htrans; c2a2h dead end) and -> c2a3.
- c2a3 c2a3a c2a3b c2a3c c2a3d -> c2a3e (use-only "gotodrag": the capture) -> c2a4.
- c2a4 c2a4a c2a4b c2a4c c2a4d c2a4e; c2a4e -> c2a4f (two links, dead end) and -> c2a4g; c2a4g c2a5.
- c2a5 c2a5w c2a5x c2a5a c2a5b c2a5c c2a5d c2a5e c2a5f c2a5g c3a1.
- c3a1 -> c3a1a -> c3a1b (c3a1 also links c3a1b) -> c3a2e c3a2 c3a2a c3a2b c3a2c;
  c3a2c -> c3a2f (dead end, two links) and -> c3a2d -> c4a1. CHAIN has c3a2f after c3a2d.
- c4a1 c4a2 c4a2a c4a2b c4a1a c4a1b c4a1c c4a1d c4a1e c4a1f c4a3 c5a1 (as CHAIN).

## Bugs
- HL2-1 crash (ASan builds; out-of-bounds GPU-driver read in all builds) on c2a1 within seconds:
  gl2_shim's GL_QUADS path passed glDrawRangeElementsBaseVertex start=startindex; index values
  (before basevertex) start at startindex - startindex%4, so they fell below start and Mesa read
  before its buffer. Only in the shim's BUF_STOR/INC/VAO mode (Mesa has EXT_buffer_storage).
  Before 8/8 ASan runs crashed (CL_DrawTracers -> GL2_End -> FlushPrims:966), after 0/8.
  Plain build 0/3 crashes before (glibc heap readable before the buffer). Phone: unknown whether
  ANGLE-Metal exposes GL_EXT_buffer_storage (see "GL2_ShimInit: config:" in a phone log).
- HL2-2 leak (all builds, every map load, also every save load): ref/gl R_NewMap ->
  R_ClearDecals memsets gDecalPool without freeing each decal's mesh (polys, allocated in
  r_temppool on its first draw, gl_decals.c R_DecalCreatePoly). r_temppool ("Render Zone") lives
  as long as the renderer, so the meshes pile up; LeakSanitizer can't see it (freed at shutdown).
  Found by mem1: Render Zone 451 KB -> 905 KB -> 1363 KB at the end of laps 1-3 (+455 KB a lap,
  every other pool flat); memlist 0 shows the growth all at gl_decals.c:525 (+346 allocations,
  +49 KB over 8 map loads). Fix: R_FreeDecalPolys() before R_ClearDecals in R_NewMap (not in
  R_Init: after a renderer restart gDecalPool points into the freed pool). After: the same probe
  shows no change in Render Zone. ref/soft has the same pattern (not used on iOS; untouched).
  Bigger on the phone for players who shoot a lot: each decal on screen is one mesh.
- HL2-3 leak (all builds, every HUD init = every map load and save load; hlsdk client, so also
  on PC): CVoiceStatus::VidInit -> FreeBitmaps deletes its 9 voice icons, but VGUI1's Bitmap has
  no destructor (the ABI, which freevgui keeps; on iOS freevgui is linked into the client), so
  each image's pixels (Bitmap::setSize's new[]) stayed. ASan at exit: 3.2 MB in 1845 objects for
  one full route (205 loads x 9), 2.1 MB / 1215 for the shorter full7 (135 x 9). The speaker icon
  is held as an Image, so its delete also had the wrong size (ASan new-delete-type-mismatch, once
  per load). Fix: scripts/ios/patch_hlsdk.sh patch_hlsdk_voice_bitmaps (frees the pixels through
  a pointer-to-member of a derived class, deletes the icon as its BitmapTGA), called by
  build_trilogy.sh and the rig's build.sh; fails loudly if FreeBitmaps hasn't 9 deletes; skips a
  tree without cl_dll/voice_status.cpp. Applies to master, opfor, bshift (checked); the optional
  games' repo (ios-ag) is unchecked: if it differs, CI leaves that game out with a warning.
  After (full8, same route as full5): direct leaks 3.55 MB / 2184 objects -> 0.32 MB / 330, no
  Bitmap::setSize, no type mismatch; what's left is one-off (two blocks of 224 KB and 90 KB, and
  1.25 MB of indirect leaks the same for every route length) plus 16 bytes per load at
  VGui_Startup (vgui_int.cpp:90), not fixed.

## Rig notes for the lead
- drive.py's ALERT regex misses the engine's crash line ("Crash: signal 11 ...") and the engine then
  hangs instead of exiting: a tour reports a crashed map as fine. Add "Crash:" to ALERT.
- build.sh: second run fails (git "dubious ownership" in build-*/hlsdk-* after its own chown -R rig);
  its error path's `tail -30 a b` fails ("option used in invalid context") so the real error is hidden;
  needs `apt-get update` first in a fresh container; needs submodules (libbacktrace) initialised.
- Rig's Mesa picks BUF_STOR COHERENT ASYNC INC VAO; -nobufstor gives "ASYNC MAP CYCLE=1".

## Method (rig scripts in /home/rig/hl2, not in the repo)
- chain.py: walks a route through each map's real trigger_changelevel: the player is moved into the
  trigger (`ent_fire 1 set origin`, then one physics frame so its bounds move), touch ones are
  touched by physics, use-only ones used with the player inside the landmark's trigger_transition.
  Checks: new map, landing offset from the landmark (BSP landmarks), health, owned weapons
  (weapon_* without a world model); then save/load and savequick/loadquick (position, health, weapons).
- nat.py: arrives by real transitions, then does what a player does (button, trigger, boss health 0)
  and checks the game changes level by itself.
- NEVER two rig instances on one game root: they share valve/save, and one's ClearSaveDir / quick.sav
  corrupts the other's level states (cost me two contaminated full runs: "missing .HL1", "doubled
  weapons", "load lands in another map" were all this). Probes now use w-asan-p (cp -al copy, own save/).

- Player placed inside the floor (leaf 0 = solid, outside every PVS): the game then carries no
  weapons (ChangeList uses the landmark's PVS; MOVETYPE_FOLLOW weapons are tested by the player's
  box). chain.py now picks a height where feet and head are in open leaves (open_z). Not a game bug.
- c2a3e (capture cutscene) freezes the player (trigger_camera, FL_FROZEN) for ~16 s; it ends by
  itself, also after a save/load in the middle (checked). Leaving earlier (only the rig can) keeps
  FL_FROZEN on every later map. chain.py waits 22 s there (SETTLE).
- c4a3 -> c5a1 is fired by the Nihilanth death sequence. Its trigger brush sits above head height,
  and c5a1 has a mirror trigger at the same landmark offset: putting the player in it directly
  ping-pongs c4a3 <-> c5a1 (5 changes). Unreachable in play; the chain uses the real sequence.
- c3a2f -> c3a2c has three exits; c3a2_cf is a ladder shaft (func_ladder z -1788..-1328 in both
  maps, a trigger sheet at the top in c3a2f and a mirror one lower in c3a2c). A teleported player
  is not on the ladder, falls through c3a2c's sheet and is back in c3a2f within a second. As on PC
  if you let go of the ladder; the chain takes the walk-through exit c3a2_fc (PREFER).
- Arrivals in c4a3 and c4a1a stand on an invisible func_breakable that a trigger_auto (delay 10)
  breaks: the player hangs ~10 s, then falls (1344 units into c4a3's pool, 240 in c4a1a). Map
  design. Save checks made during the fall "moved"; the chain now waits there (SETTLE).
- c2a3e drops the player into the compactor (z 680 -> 504) right after the cutscene: same.

## Final route (full8, ASan, engine f1467d0 + the hlsdk patch)
- c2a1 .. c5a1 through every map, 59 maps, side maps both ways: 194 checks, all OK (new map,
  landing, 14 weapons carried, save/load and quick save/load). 0 ASan errors, exit code 0.
  The table is in hl2-checklist.md.
- The natural sequences below: 8 runs of the 10 cases (natr2..natr8 on 2e8e666 plus the first),
  80/80 OK.

## Natural sequences (rig, ASan build, on 2e8e666)
- On A Rail blast doors (c2a2g): first button press opens them, second closes them; the close
  fires c2a2gc2a2htrans -> c2a2h by itself (door netname fires on close; doors start shut). OK.
- Apprehension capture (c2a3d): touching the ambush trigger -> ambush_mm -> gotodrag 11 s later ->
  c2a3e by itself, weapons stripped (player_weaponstrip gonebabygone), as on PC. OK.
- Surface Tension door (c2a5b): c2a5bexit trigger_multiple -> enddoor closes -> c2a5c. OK.
- Lambda Core teleport (c3a2d): trigger -> go -> c4a1 in 3 s. OK.
- Gonarch's portal (c4a2b) -> c4a1a; Xen portals c4a1a->b, c4a1e->f, c4a1f->c4a3: OK.
- Nihilanth (c4a3): health 0 -> death sequence -> c5a1 by itself after 31 s, weapons gone. OK.
- Endgame (c5a1), both endings: idling ("loser") runs to the end credits with no errors; accepting
  (win_cam, end_hired_title) runs end1..end3. OK.
- Saves from earlier maps: a c1a4k save loads from c3a2 (map, position, 14 weapons). A c2a1 save
  loaded after going on to c2a1a resets the later maps (c2a1b is fresh again: no .HL1), and the
  later save still loads in c2a1a and carries on. OK.

## Not bugs (checked)
- Health rising by itself after some loads (c2a2e/f): HL's drown recovery (CheckTimeBasedDamage
  itbd_DrownRecover) giving back drowning damage; god mode still counts it. Same on PC.
- "Global entity found X, wrong class worldspawn": engine returns world for not-found (GoldSrc does too).
- "ENTITY IS NOT A PLAYER: 1" on re-entering a map next to an older one: the old level's player slot
  was patched out (FENTTABLE_REMOVED); GoldSrc's code path, benign.
- "Error: Couldn't open save data file save/X.HL1" on the first visit to each map: normal, the level
  has no state yet (noise in events.log; it is Con_Printf S_ERROR upstream).
- "No spawn function for ammo_9mmARclip" (c2a4f) and "Can't instance func_breakable": map data /
  dormant breakables, same on PC.
- "unexpected end of sprites/hud.txt (257 should be 247)": the data file's header count; harmless.
- "Could not load sound debris/beamstart13.wav" (c4a1c, c4a1d), "ambience/explode.wav" (c2a5e):
  the maps name sounds that the retail data does not have. Same on PC.
- "RestoreDecal: couldn't restore entity index N" (c2a5e -> c2a5f): a decal on a brush entity that
  is not carried; the engine re-traces it onto the world (upstream code path).
- "OpenGL Error: GL_INVALID_ENUM while uploading *default" at every start: left over from
  glGetIntegerv(GL_MAX_TEXTURE_UNITS), which GLES doesn't have (MESA_DEBUG shows it); the engine
  falls back to GL_MAX_TEXTURE_IMAGE_UNITS (32). Harmless; expect it on the phone too.
- On A Rail blast doors need two presses; c2a5c's airlock sends an idle player back to c2a5b
  (exit door opens 2 s after arrival, its close fires the change back): map logic. Not compared
  with PC.

## Memory (plain build, mem1: drive.py tour of c2a1..c5a1, 59 maps x 3 laps, dwell 3 s)
- RSS: 268 MB at the first map, 288 MB by the end of lap 1, then flat: lap 2 287.6 -> 288.3,
  lap 3 288.7 -> 285.9 (at the time of writing). Engine pools 22-33 MB, no trend across laps.
  Growth found in one pool: Render Zone, +455 KB a lap = HL2-2 (decal meshes). Fixed in f1467d0.
- mem2 (same tour, f1467d0): pools at the end of laps 1-3: 30.31, 30.31, 30.31 MB (mem1: 30.83,
  31.39, 31.95); c2a1 on arrival 29.57, 29.50, 29.49 MB (mem1: 29.57, 30.05, 30.61).
  RSS at the lap ends 282.6, 284.5, 290.5 MB (mem1 287.6, 288.7, 291.3): still a little rise
  outside the engine's pools; a 5-lap probe (7 maps a lap) gave 270.8 -> 272.9 MB with no pool
  and no texture growing (texture count 1059 every lap). Not explained: glibc fragmentation, Mesa
  (llvmpipe keeps textures in process memory) or game-DLL mallocs. Needs a longer run / heaptrack.
- mem3 (same tour, both fixes: f1467d0 + the hlsdk patch): RSS at the lap ends 278.6, 278.6,
  283.0 MB (mem2 282.6, 284.5, 290.5; mem1 287.6, 288.7, 291.3); c2a1 on arrival 267.1, 278.6,
  278.6 MB (mem2 265.0, 282.5, 285.3); pools 30.31 MB at every lap end. The last lap's +4.4 MB
  is a single step at c5a1's save load; 3 laps can't show whether that is growth.
- texturelist's total grows ~0.37 MB a lap: only *dlight's size counter (GL_UploadTexture adds to
  tex->size on every update of the dlight atlas without resetting it); the texture is re-specified
  in place, 128x128. Cosmetic, not fixed.
- ASan build: RSS 743 -> 837 MB over the chain (ASan quarantine), pools flat.
