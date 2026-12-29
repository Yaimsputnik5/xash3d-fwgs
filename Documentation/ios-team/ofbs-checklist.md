# Opposing Force and Blue Shift: play-through checklist (team/ofbs)

Rig: scripts/ios/rig (Linux, Mesa llvmpipe GLES 3.2, ASan). Everything here is
Linux-only unless it says "phone". Game data stays in /home/rig/data.

## Map chains (from each BSP's trigger_changelevel entities)

Opposing Force, boot camp: ofboot0 ofboot1 ofboot2 ofboot3 ofboot4
Opposing Force, main (play order, side trips that come back marked *):
of0a0 of1a1 of1a2 of1a3 of1a4 of1a4b of1a5 of1a5b of1a6 of2a1 of2a1b of2a2
of2a3 of2a4 of2a5 of2a6 of3a1 of3a1b* of3a2 of3a4 of3a5 of3a6 of4a1 of4a2
of4a3 of4a4 of4a5* of5a1 of5a2 of5a3 of5a4 of6a1 of6a2 of6a3 of6a4 of6a4b
of6a5 of7a0
- drive.py's CHAIN lacks of2a3 and of3a1b (both real single-player maps).

Blue Shift, Hazard Course: ba_hazard1 .. ba_hazard6
Blue Shift, main: ba_tram1 ba_tram2 ba_tram3 ba_security1 ba_security2
ba_maint ba_elevator ba_canal1 ba_canal1b ba_canal2 ba_canal3* ba_yard1
ba_yard2 ba_yard3a ba_yard3b ba_yard3 ba_yard4 ba_yard4a ba_yard5 ba_yard5a
(back through ba_yard4 to ba_yard3) ba_teleport1 ba_xen1 .. ba_xen6
ba_teleport2 ba_power1 ba_power2 (back to ba_power1, ba_teleport2) ba_outro
- drive.py's CHAIN has every map but puts ba_yard3 before ba_yard3a/3b.
- Blue Shift BSPs swap the entity and plane lumps (a script reading
  entities must look at lump 1).

## Bugs

| id | game/map | what | status |
|----|----------|------|--------|
| OFBS-1 | OF of1a1 (after of0a0) | segfault in Mesa: CL_DrawTracers -> GL2_End -> glDrawRangeElementsBaseVertex with a wrong start/end range | fixed, ref/gl/gl2_shim |
| OFBS-3 | all games (renderer) | leak: every decal's polygon (bullet holes, blood, map decals) at every level change and load | fixed, ref/gl/gl_decals.c |
| OFBS-2 | all three games (client, hlsdk) | leak: the 9 voice icons' pixels (~15.7 KB) at every level load; ASan new-delete-type-mismatch | fixed, patch_hlsdk.sh patch_hlsdk_voicebitmaps |

### OFBS-1
Repro (before): map of0a0, 40 s, map of1a1: 5 crashes in 8 runs, ~1 s into
of1a1, signal 11 inside libgallium from GL2_FlushPrims (gl2_shim.c:966).
Cause: for GL_QUADS the shim draws through a fixed index buffer with
basevertex = startindex % 4 and start/end = startindex, startindex+count.
Per the GL spec start/end bound the indices before basevertex is added,
i.e. from startindex rounded down to 4. A diagnostic build showed every crash
at the first quad batch with startindex % 4 != 0 (starts 22109, 16813, 5887).
Fix: start = startindex & ~3, end = start + count - 1.
After: 0 crashes in 8 runs, same sequence.
Phone: ANGLE (Metal) or Apple GLES 3.0; whether either takes this path
(needs glDrawRangeElementsBaseVertex) is not known here. The rig runs the
shim as BUF_STOR COHERENT ASYNC INC VAO (Mesa has EXT_buffer_storage); the
phone very likely has no buffer storage, so the rig should also be tried
with -nobufstor to match.

### OFBS-2
CVoiceStatus::VidInit (every map load) deletes its nine VGUI bitmaps and
loads them again. VGUI's Bitmap has no destructor (the API's headers), so
FreeVGUI's pixel buffer (new[] in Bitmap::setSize) is never freed; one icon is
also deleted through an Image pointer. The iOS client links FreeVGUI
statically (hlsdk CMakeLists: USE_STATIC_FREEVGUI on non-x86), so the phone
has it too (not measured on a phone). Same voice_status.cpp in master, opfor
and bshift.
Check: 8 OF maps by `map`, LSan at exit with dlclose made a no-op
(LD_PRELOAD, so the client's frames are named): before 125,952 bytes in 72
blocks from vgui::Bitmap::setSize (8 x 9), 16 type-mismatch reports; after
none of either. Other client leaks are one-time (VGUI startup, same count in
2-map and 8-map runs).

### OFBS-3
R_ClearDecals (R_NewMap, every level change and load) memset the decal
array without freeing the polygons each decal had in r_temppool ("Render
Zone"). Fix: free them there (their surfaces may be gone, so no unlink), and
clear the decals before R_Shutdown frees the pool, so none points into a
freed pool at the next R_Init. Check: drive.py, 8 OF maps, 3 laps, save+load
each: before, engine pools +0.1 MB a lap at every map and Render Zone 0.3 KB
-> 236 KB; after, pools identical every lap (of1a1 42.20 MB x3) and Render
Zone a few KB (the current level's decals). The tour has only the maps' own
decals; real play adds every bullet hole and blood splat, all of which
leaked at each change. ref/soft has the same code (not used on iOS, not
changed). Phone: not measured.

## Exits (scripts kept in /home/rig/ofbs on the rig, not committed)

exit.py: per map, `map`, god, notarget, impulse 101, health 77, then stand
where a walker first touches the forward trigger_changelevel (hull overlaps
the trigger and its trigger_transition, not the next map's return trigger),
or, for use-only ones, stand in the transition volume / at the landmark and
fire it. Checks: level changes by itself, health 77, inventory weapons
(weapon_* entities with no model) the same, place relative to the landmark.

Results (Linux, ASan): every forward exit of OF (boot camp and main) and
BS (Hazard Course and main) changes level by itself with health and weapons
carried, except:
- of3a1b -> of3a1: use-only, no name: of3a1b is the bad-teleport trap
  (of3a1's tele_bad_mgr), no way out by design (game data, same on PC).
- of6a5 -> of7a0, ba_teleport2 -> ba_outro: no weapons after: the endings.
- of1a5 -> of1a5b: weapons left behind when fired by my script, because
  the player was 349 units from the landmark (moved after my teleport); HL
  only carries what is in the landmark's PVS. A real player rides the train
  to it. Test artefact, not a bug (not proven by a real ride).
- big "landmark offset" moves (of1a4b, of3a2, of5a4, of6a4/4b, trams,
  teleports): arrivals inside scripted rides or falls after my placement;
  not checked one by one yet.

## Cheat ammo (ios_cheat_ammo 1), OF, of1a2, all 23 weapons
HUD messages (CurWeapon clip, AmmoX reserve) logged by a rig-only engine
print. Fire 3 s, alt-fire 2 s (not the displacer's: it goes to Xen),
reload: every clip stays at max (max-1 for the frame of each shot, then
max), every reserve full, reload does nothing, nothing breaks: displacer
(uranium 80..100 per shot, refilled), shock rifle, spore launcher (both
fire modes), grapple, M249, sniper, Desert Eagle, penguins (not given by
impulse 101). Phone: not checked.

## Missing files (same data on PC as far as I can tell)
- of6a5 ambient_generic genearrivesound: "ambience/port_suckout1" without
  .wav (silent; another one in the map has the .wav).
- gonome/gonome_step1.wav (gonome.mdl events), ambience/wood2.wav: not in
  the data.

## Save and load (saveload.py), every map
Per map: `map`, god, notarget, impulse 101, health 66; save + load; then
savequick + loadquick; then load the previous map's save from here.
Compared: player place, health, inventory weapons, entity count. All 80
maps: same, except where time passes on a moving train (of1a5, ba_tram1,
ba_tram2: the player rides on, expected) or entities change by a few
(gibs, never saved by HL: of6a5 32 gibs -> 4, checked class by class).
Every previous-map save loads. Riding the tram: save + load 40 s into
ba_tram1, the ride resumes and still changes to ba_tram2 by itself (90 s
vs 88 s without).
- OF "gonomeguts": CGonomeGuts has no LINK_ENTITY_TO_CLASS, so a save
  holding a Gonome guts projectile drops it on load ("No spawn function
  for gonomeguts"). The Gonome's raw m_pGonomeGuts isn't saved (comes back
  NULL), so nothing dangles. Upstream hlsdk, minor; not patched (a plain
  link would leave a held guts sprite floating after a load).

## Scripted sequences seen working (Linux)
- of0a0: osprey intro plays and changes to of1a1 by itself (157 s);
  frames look right (red osprey interior, crash fade).
- ba_tram1 -> ba_tram2 (88 s) -> ba_tram3 (145 s) by themselves.
- OF allies: Use (as a player) then walk ~300-500 units off: of1a6 grunts
  184 and 185 and the medic, of5a1 grunt 227 follow (down to ~131 units in
  20 s). Others there and in of2a5 (engineer, medic) don't move at all:
  held by the maps' scripts at that point, I think (not proven).
- OF night vision (impulse 100) on/off: green amplified view. The HUD
  numbers are not visible under it; whether PC draws them on top I can't
  tell here (compare on a phone).
- Boss and big fights, god on, monsters awake (fight.py, 120-150 s each):
  of5a2, of6a3, of4a4 (Pit Worm), of6a5 (Gene Worm): no engine errors,
  0 ASan errors. of6a5 logs only the missing port_suckout1 sound (above).
  This only shows the fights run without faults; nobody killed a boss.
- BS Rosenberg: only in ba_yard5a, as a scripted NPC with no navigation
  node within 6000 units, so he is not a follower there; the follow test
  doesn't apply. ba_yard5a for 90 s hands-off: no errors, no ASan errors
  (with the patched bshift client too, see OFBS-2).
- BS teleports (tele.py: touch each trigger_teleport as the player):
  ba_xen3's secret teleport lands 37 units from its destination. The
  teleports in ba_teleport1, ba_teleport2 and ba_xen6 sit behind
  multisource masters and do nothing until their scripts unlock them, as
  the maps intend. With ba_teleport1's relay switch_teleporter1 fired, its
  teleport puts the player at the Xen holding spot (36 units off); in
  ba_teleport2 the same leads on to ba_outro. Xen level-to-level changes
  are in the exits above. Not done: Rosenberg's whole teleporter sequence
  played through by hand.

## Per-map (errors from the save/load run: a map's line also shows the
previous map's sounds when its save is loaded there)

| game | map | errors/warnings | exit | save+load / quick |
|------|-----|-----------------|------|-------------------|
| OF | ofboot0 | clean | -> ofboot1 by itself weapons 0->0 | same / same |
| OF | ofboot1 | clean | -> ofboot2 by itself weapons 23->23 | same / same |
| OF | ofboot2 | clean | -> ofboot3 by itself weapons 23->23 | same / same |
| OF | ofboot3 | clean | -> ofboot4 by itself weapons 23->23 | same / same |
| OF | ofboot4 | clean | (end of chain) | same / same |
| OF | of0a0 | clean | -> of1a1 by itself weapons 0->0 | same / same |
| OF | of1a1 | clean | -> of1a2 by itself weapons 23->23 | same / same |
| OF | of1a2 | clean | -> of1a3 by itself weapons 23->23 | same / same |
| OF | of1a3 | clean | -> of1a4 by itself weapons 23->23 | same / same |
| OF | of1a4 | clean | -> of1a4b by itself weapons 23->23 | same / DIFF entities 234->230 |
| OF | of1a4b | Error: Could not load sound sound/ambience/wood2.wav | -> of1a5 by itself weapons 23->23 | same / same |
| OF | of1a5 | Error: Could not load sound sound/ambience/wood2.wav | -> of1a5b by itself weapons 23->0 | DIFF moved 739 / DIFF moved 722 |
| OF | of1a5b | clean | -> of1a6 by itself weapons 23->23 | same / same |
| OF | of1a6 | clean | -> of2a1 by itself weapons 23->23 | same / same |
| OF | of2a1 | clean | -> of2a1b by itself weapons 23->23 | same / same |
| OF | of2a1b | clean | -> of2a2 by itself weapons 23->23 | same / same |
| OF | of2a2 | clean | -> of2a3 by itself weapons 23->23 | same / same |
| OF | of2a3 | clean | -> of2a4 by itself weapons 23->23 | same / same |
| OF | of2a4 | clean | -> of2a5 by itself weapons 23->23 | same / same |
| OF | of2a5 | clean | -> of2a6 by itself weapons 23->23 | same / same |
| OF | of2a6 | clean | -> of3a1 by itself weapons 23->23 | same / same |
| OF | of3a1 | clean | -> of3a2 by itself weapons 23->23 | same / same |
| OF | of3a1b | Error: Item item_battery fell out of level at -872.000000,1640.000000,1156.295044; Error: Item item_suit fell out of lev | -> of3a1: NO CHANGE | same / no player info |
| OF | of3a2 | clean | -> of3a4 by itself weapons 23->23 | same / same |
| OF | of3a4 | clean | -> of3a5 by itself weapons 23->23 | same / same |
| OF | of3a5 | clean | -> of3a6 by itself weapons 23->23 | same / same |
| OF | of3a6 | clean | -> of4a1 by itself weapons 23->23 | same / same |
| OF | of4a1 | clean | -> of4a2 by itself weapons 23->23 | same / same |
| OF | of4a2 | Error: Could not load sound sound/gonome/gonome_step1.wav; Error: Could not load sound sound/gonome/gonome_step2.wav; Er | -> of4a3 by itself weapons 23->23 | same / same |
| OF | of4a3 | Error: Could not load sound sound/gonome/gonome_step1.wav; Error: Could not load sound sound/gonome/gonome_step2.wav; Er | -> of4a4 by itself weapons 23->23 | same / same |
| OF | of4a4 | clean | -> of5a1 by itself weapons 23->23 | same / same |
| OF | of4a5 | clean | -> of4a4 by itself weapons 23->23 | same / same |
| OF | of5a1 | clean | -> of5a2 by itself weapons 23->23 | same / same |
| OF | of5a2 | clean | -> of5a3 by itself weapons 23->23 | same / same |
| OF | of5a3 | clean | -> of5a4 by itself weapons 23->23 | same / same |
| OF | of5a4 | clean | -> of6a1 by itself weapons 23->23 | same / DIFF entities 397->422 |
| OF | of6a1 | clean | -> of6a2 by itself weapons 23->23 | DIFF moved 351 / same |
| OF | of6a2 | clean | -> of6a3 by itself weapons 23->23 | same / same |
| OF | of6a3 | clean | -> of6a4 by itself weapons 23->23 | same / same |
| OF | of6a4 | clean | -> of6a4b by itself weapons 23->23 | same / same |
| OF | of6a4b | clean | -> of6a5 by itself weapons 23->23 | same / same |
| OF | of6a5 | Error: Could not load sound sound/ambience/port_suckout1 | -> of7a0 by itself weapons 23->0 | DIFF entities 595->568 / same |
| OF | of7a0 | Error: Could not load sound sound/ambience/port_suckout1 | (end of chain) | same / same |
| BS | ba_hazard1 | clean | -> ba_hazard2 by itself weapons 0->0 | same / same |
| BS | ba_hazard2 | clean | -> ba_hazard3 by itself weapons 14->14 | same / same |
| BS | ba_hazard3 | clean | -> ba_hazard4 by itself weapons 14->14 | same / same |
| BS | ba_hazard4 | clean | -> ba_hazard5 by itself weapons 14->14 | same / same |
| BS | ba_hazard5 | clean | -> ba_hazard6 by itself weapons 0->0 | same / same |
| BS | ba_hazard6 | clean | (end of chain) | same / same |
| BS | ba_tram1 | Error: Could not load sound sound/ambience/videogame.wav | -> ba_tram2 by itself weapons 14->14 | DIFF moved 891 / DIFF moved 834 |
| BS | ba_tram2 | Error: Could not load sound sound/ambience/videogame.wav | -> ba_tram3 by itself weapons 14->14 | DIFF moved 596 / DIFF moved 909, entities 213->209 |
| BS | ba_tram3 | clean | -> ba_security1 by itself weapons 14->14 | same / same |
| BS | ba_security1 | Error: Could not load sound sound/tram/tr_door.wav | -> ba_security2 by itself weapons 14->14 | same / same |
| BS | ba_security2 | Error: Could not load sound sound/tram/tr_door.wav | -> ba_maint by itself weapons 14->14 | same / same |
| BS | ba_maint | clean | -> ba_elevator by itself weapons 14->14 | same / same |
| BS | ba_elevator | clean | -> ba_canal1 by itself weapons 14->14 | same / same |
| BS | ba_canal1 | clean | -> ba_canal1b by itself weapons 0->0 | same / same |
| BS | ba_canal1b | clean | -> ba_canal2 by itself weapons 14->14 | same / same |
| BS | ba_canal2 | clean | -> ba_yard1 by itself weapons 14->14 | same / same |
| BS | ba_canal3 | clean | -> ba_canal2 by itself weapons 14->14 | same / same |
| BS | ba_yard1 | clean | -> ba_yard2 by itself weapons 14->14 | same / same |
| BS | ba_yard2 | clean | -> ba_yard3a by itself weapons 14->14 | same / same |
| BS | ba_yard3a | clean | -> ba_yard3b by itself weapons 14->14 | same / same |
| BS | ba_yard3b | clean | -> ba_yard3 by itself weapons 14->14 | same / same |
| BS | ba_yard3 | clean | -> ba_teleport1 by itself weapons 14->14 | same / same |
| BS | ba_yard4 | clean | -> ba_yard3 by itself weapons 14->14 | same / same |
| BS | ba_yard4a | clean | -> ba_yard5 by itself weapons 14->14 | same / same |
| BS | ba_yard5 | clean | -> ba_yard5a by itself weapons 14->14 | same / same |
| BS | ba_yard5a | clean | -> ba_yard4 by itself weapons 14->14 | same / same |
| BS | ba_teleport1 | clean | -> ba_xen1 by itself weapons 14->14 | same / same |
| BS | ba_xen1 | clean | -> ba_xen2 by itself weapons 14->14 | same / same |
| BS | ba_xen2 | clean | -> ba_xen3 by itself weapons 14->14 | same / same |
| BS | ba_xen3 | clean | -> ba_xen4 by itself weapons 14->14 | same / same |
| BS | ba_xen4 | clean | -> ba_xen5 by itself weapons 14->14 | same / same |
| BS | ba_xen5 | Error: Could not load sound sound/debris/debris1.wav | -> ba_xen6 by itself weapons 14->14 | same / same |
| BS | ba_xen6 | Error: Could not load sound sound/debris/debris1.wav | -> ba_teleport2 by itself weapons 14->14 | same / same |
| BS | ba_teleport2 | clean | -> ba_outro by itself weapons 0->0 | same / same |
| BS | ba_power1 | clean | -> ba_teleport2 by itself weapons 14->14 | same / same |
| BS | ba_power2 | clean | -> ba_power1 by itself weapons 14->14 | same / same |
| BS | ba_outro | clean | (end of chain) | same / same |
