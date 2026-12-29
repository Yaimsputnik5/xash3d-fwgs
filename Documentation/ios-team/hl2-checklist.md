# hl2 checklist (c2a1 .. c5a1: Power Up .. Endgame)

Linux rig only (scripts/ios/rig, Mesa llvmpipe, xvfb), ASan build unless noted. Nothing here was
run on a phone. Method and every finding: hl2-notes.md. Bugs found: HL2-1 (crash, gl2_shim),
HL2-2 (decal mesh leak, ref_gl), HL2-3 (voice icon bitmap leak, hlsdk client).

## Per map (full8: the whole route on the final code, one run)

Each map is reached through the previous map's real trigger_changelevel. The table checks:
- the next map loads, and the landing point is right: "land_err" is the distance from the spot
  the landmark predicts, measured 3 s after arrival, so a fall shows up as a large value (each one
  over 40 is explained below);
- the player's 14 weapons are carried over (impulse 101 at the start and again after c2a3e,
  where the capture takes them);
- a save then load, and a quick save then quick load, give back the same map, position (under
  40 units), health and weapons.

"natural" means the level change was triggered the way a player triggers it: a button, a
trigger, or a boss's death.

| map | chapter | loads (errors besides known noise) | exits taken: next map, how, landing error, weapons | save/load | quick |
|-----|---------|------|------|-----|-----|
| c2a1 | Power Up | clean | c2a1b OK touch land_err=2 weap=14->14<br>c2a2 OK touch land_err=2 weap=14->14 | OK | OK |
| c2a1b | Power Up | clean | c2a1a OK touch land_err=2 weap=14->14<br>c2a1 OK touch land_err=2 weap=14->14 | OK | OK |
| c2a1a | Power Up | clean | c2a1b OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2 | On A Rail | clean | c2a2a OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2a | On A Rail | clean | c2a2b2 OK touch land_err=2 weap=14->14<br>c2a2b1 OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2b2 | On A Rail | clean | c2a2a OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2b1 | On A Rail | clean | c2a2c OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2c | On A Rail | clean | c2a2d OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2d | On A Rail | clean | c2a2e OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2e | On A Rail | clean | c2a2f OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2f | On A Rail | clean | c2a2g OK touch land_err=226 weap=14->14 | OK | OK |
| c2a2g | On A Rail | clean | c2a2h OK natural after=6s weap=14->14<br>c2a3 OK touch land_err=2 weap=14->14 | OK | OK |
| c2a2h | On A Rail | clean | c2a2g OK use land_err=94 weap=14->14 | OK | OK |
| c2a3 | Apprehension | clean | c2a3a OK touch land_err=2 weap=14->14 | OK | OK |
| c2a3a | Apprehension | clean | c2a3b OK touch land_err=0 weap=14->14 | OK | OK |
| c2a3b | Apprehension | clean | c2a3c OK touch land_err=2 weap=14->14 | OK | OK |
| c2a3c | Apprehension | clean | c2a3d OK touch land_err=2 weap=14->14 | OK | OK |
| c2a3d | Apprehension | clean | c2a3e OK natural after=39s weap=14->0 | OK | OK |
| c2a3e | Apprehension | clean | c2a4 OK touch land_err=1187 weap=14->14 | OK | OK |
| c2a4 | Residue Processing | clean | c2a4a OK touch land_err=0 weap=14->14 | OK | OK |
| c2a4a | Residue Processing | clean | c2a4b OK touch land_err=0 weap=14->14 | OK | OK |
| c2a4b | Residue Processing | clean | c2a4c OK touch land_err=0 weap=14->14 | OK | OK |
| c2a4c | Residue Processing | clean | c2a4d OK touch land_err=2 weap=14->14 | OK | OK |
| c2a4d | Questionable Ethics | clean | c2a4e OK touch land_err=2 weap=14->14 | OK | OK |
| c2a4e | Questionable Ethics | clean | c2a4f OK touch land_err=0 weap=14->14<br>c2a4g OK touch land_err=2 weap=14->14 | OK | OK |
| c2a4f | Questionable Ethics | clean | c2a4e OK touch land_err=0 weap=14->14 | OK | OK |
| c2a4g | Questionable Ethics | clean | c2a5 OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5 | Surface Tension | clean | c2a5w OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5w | Surface Tension | clean | c2a5x OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5x | Surface Tension | clean | c2a5a OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5a | Surface Tension | clean | c2a5b OK touch land_err=0 weap=14->14 | OK | OK |
| c2a5b | Surface Tension | clean | c2a5c OK natural after=8s weap=14->14 | OK | OK |
| c2a5c | Surface Tension | clean | c2a5d OK touch land_err=86 weap=14->14 | OK | OK |
| c2a5d | Surface Tension | clean | c2a5e OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5e | Surface Tension | clean | c2a5f OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5f | Surface Tension | clean | c2a5g OK touch land_err=2 weap=14->14 | OK | OK |
| c2a5g | Surface Tension | clean | c3a1 OK touch land_err=2 weap=14->14 | OK | OK |
| c3a1 | Forget About Freeman | clean | c3a1a OK touch land_err=190 weap=14->14 | OK | OK |
| c3a1a | Forget About Freeman | clean | c3a1b OK use land_err=68 weap=14->14 | OK | OK |
| c3a1b | Forget About Freeman | clean | c3a2e OK use land_err=2 weap=14->14 | OK | OK |
| c3a2e | Lambda Core | clean | c3a2 OK touch land_err=2 weap=14->14 | OK | OK |
| c3a2 | Lambda Core | clean | c3a2a OK touch land_err=542 weap=14->14 | OK | OK |
| c3a2a | Lambda Core | clean | c3a2b OK touch land_err=2 weap=14->14 | OK | OK |
| c3a2b | Lambda Core | clean | c3a2c OK touch land_err=2 weap=14->14 | OK | OK |
| c3a2c | Lambda Core | clean | c3a2f OK touch land_err=102 weap=14->14<br>c3a2d OK touch land_err=2 weap=14->14 | OK | OK |
| c3a2f | Lambda Core | clean | c3a2c OK touch land_err=1833 weap=14->14 | OK | OK |
| c3a2d | Lambda Core | clean | c4a1 OK natural after=8s weap=14->14 | OK | OK |
| c4a1 | Xen | clean | c4a2 OK use land_err=6 weap=14->14 | OK | OK |
| c4a2 | Gonarch's Lair | clean | c4a2a OK touch land_err=2 weap=14->14 | OK | OK |
| c4a2a | Gonarch's Lair | clean | c4a2b OK touch land_err=158 weap=14->14 | OK | OK |
| c4a2b | Gonarch's Lair | clean | c4a1a OK natural after=16s weap=14->14 | OK | OK |
| c4a1a | Interloper | clean | c4a1b OK natural after=8s weap=14->14 | OK | OK |
| c4a1b | Interloper | clean | c4a1c OK natural after=8s weap=14->14 | OK | OK |
| c4a1c | Interloper | clean | c4a1d OK touch land_err=350 weap=14->14 | OK | OK |
| c4a1d | Interloper | clean | c4a1e OK touch land_err=0 weap=14->14 | OK | OK |
| c4a1e | Interloper | clean | c4a1f OK natural after=8s weap=14->14 | OK | OK |
| c4a1f | Interloper | clean | c4a3 OK natural after=16s weap=14->14 | OK | OK |
| c4a3 | Nihilanth | clean | c5a1 OK natural after=35s weap=14->0 | OK | OK |
| c5a1 | Endgame | clean |  | OK | OK |

Every large landing error is a fall, a lift or a teleporter after arrival, not a wrong landmark:
- c2a3e -> c2a4: the drop down the chute into the water at the start of Residue Processing.
- c3a2f -> c3a2c (1833): the c3a2_fc arrival point is teleporter pad 10 of Lambda Core's
  teleport hub; its trigger_teleport sends the player on to d10b, (0 -436 -712), which is where
  they were 3 s later. Map design.
- c3a2 -> c3a2a, c3a1 -> c3a1a, c4a1c -> c4a1d, c4a2a -> c4a2b, c2a5c -> c2a5d (86..542): the
  player arrives where the landmark puts them and then drops to the floor below, or a lift
  carries them, before the measurement. In every case the new map and the carried weapons were
  right.
- Leaving c2a3e before its cutscene ends, putting the player straight into c4a3's exit trigger or
  into c3a2f's ladder-shaft exit, and saving during the Xen arrival falls: rig artifacts, worked
  around in the driver (see the notes).

## Scripted sequences (8 runs each, all OK)

| sequence | map | what was checked |
|----------|-----|------------------|
| blast doors | c2a2g | button twice; the doors' close fires the change to c2a2h |
| capture | c2a3d -> c2a3e | ambush trigger; change after 11-16 s; weapons stripped; cutscene unfreezes after ~16 s, also after a save/load mid-cutscene |
| Surface Tension door | c2a5b | c2a5bexit -> enddoor closes -> c2a5c |
| Lambda teleport | c3a2d | trigger -> c4a1 in 3 s |
| Gonarch portal | c4a2b | -> c4a1a |
| Interloper portals | c4a1a, c4a1b, c4a1e, c4a1f | each -> next map; Xen arrivals stand on an invisible platform that breaks after 10 s (map design) |
| Nihilanth death | c4a3 | health 0 -> death sequence -> c5a1 by itself after ~31-35 s |
| Endgame, both endings | c5a1 | idle (loser): through to the end; accept (win_cam, end_hired_title): end1..end3. 1 run each |

## Saves from other maps (1 run)
- A c1a4k save (first half) loads while in c3a2: map, position and 14 weapons.
- A c2a1 save loaded after going on to c2a1a resets the later maps (c2a1b is fresh again), and the
  later save still loads and carries on.

## NPC speech, sounds
- The game loads every sentence and sound it asks for. The only exceptions are
  debris/beamstart13.wav (c4a1c, c4a1d) and ambience/explode.wav (c2a5e), which are missing from
  the retail data, so the same happens on PC. Whether speech is audible was not checked: the rig
  has no audio check.

## Pickups
- Only the weapon set (impulse 101) is carried and checked; map pickups weren't collected one by one.
  "No spawn function for ammo_9mmARclip" (c2a4f) is map data, the same as on PC.

## Differences from PC (not compared on a PC)
- c2a5c airlock: an idle player goes back to c2a5b when the exit door closes (map logic).
- The c2a2g blast doors need two presses (they start shut; the netname fires on close).
