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

## Per-map

| game | map | load clean | exit works | save/load | notes |
|------|-----|-----------|-----------|-----------|-------|
