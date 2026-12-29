# mp (Counter-Strike, Multiplayer Modes, Co-op): working notes

Branch team/mp (from team/rig). Rig: `bash scripts/ios/rig/build.sh asan /home/rig`
now also builds, for Linux: ios-ag -> ag (ag_amd64.so + client), ios-coop ->
valve/dlls/hlcoop_amd64.so (server only), cs16-client (client, menu with
stb fonts and the iOS menu patches, ReGameDLL_CS) -> cstrike, with
scripts/ios/patch_cs16.sh. Game libs built with -fsanitize-recover=address so
one run collects every report (ASAN_OPTIONS halt_on_error=0).
Start: -game cstrike -dll @cs ; -game ag -dll @ag ; -game valve -dll @hlcoop +coop 1 +maxplayers 4 +deathmatch 0.

Rig-only server commands (build.sh inserts them into ios-ag/ios-coop's
ClientCommand, never shipped): `rig_frag N [world]`, `rig_inv N` (alive,
health, armour, frags, deaths, gravity, origin, weapons and reserve ammo),
`rig_changelevel N` (into the N-th trigger_changelevel).
Drivers: mp.py (one process: cs / ag / coop tours), two.py (host + a second
client on 127.0.0.1: coopwalk, coopall), see their headers.

Tested on Linux only (Xvfb, Mesa llvmpipe, GL2 shim with -nobufstor, the
phone's path). Nothing here was run on a phone.

## Data (owner's copy, /home/rig/data)
- cstrike: 25 maps (as_oilrig cs_* de_*), NO training maps (tr_1..tr_3), NO
  BotProfile.db / BotChatter.db / sound/radio/bot, no gfx/shell, no .nav files.
- ag: 27 maps (10 agctf_*, no agdom_* maps), gamemodes/ has AG's cfgs.

## Findings
- MP-1 cs16-client COM_FileBase reads in[-1] (hud.cpp:171) at HUD_Init: ASan
  global-buffer-overflow. Fixed: patch_cs_filebase.
- MP-2 cs16-client StripEndNewlineFromString reads/may write str[-1] on an
  empty TextMsg argument (every connect). Fixed: patch_cs_stripnewline.
- MP-3 No BotProfile.db -> "All bot profiles at this difficulty level are in
  use": bot_add adds NO bots. A player whose CS folder lacks it (as this data)
  gets an empty game. Tested: a profile file of our own (original names) makes
  bots work. OPEN: the lead/owner to decide (ship/write our own when missing).
- MP-4 Engine COM_FileSize didn't accept "maps\\x.bsp" (DOS slashes): CS bots
  stored bsp size -1 in .nav files. Fixed in engine/common/common.c; checked:
  2057288 bytes now.
- MP-5 GL_INVALID_ENUM ~40/s in CS: the client's CFrustum asks
  glGetFloatv(GL_PROJECTION_MATRIX) with a wrong constant. Fixed:
  patch_cs_projmatrix; 0 errors after.
- MP-6 SIGSEGV in Mesa from GL2_FlushPrims (gl2_shim.c:966) via
  CL_DrawParticles: 3/3 runs crash on Mesa's buffer-storage path, 0/3 with
  -nobufstor (the phone's path: iOS GLES3 has no glBufferStorage). No
  out-of-range draw found with bounds checks. drive.py now defaults to
  -nobufstor (RIG_BUFSTOR=1 for the old path). Treated as Mesa-only; OPEN:
  confirm the phone logs "GL2_ShimInit: config ASYNC MAP CYCLE=1".
- MP-7 Multiplayer Modes: 5 of 12 modes never registered (AG drops a gamemode
  whose short name is 10+ characters). Fixed: shorter names in
  launcher_menu.m; all 12 now "Added gamemode" and their gametype applies.
- MP-8 AG's cheat checker disconnects a non-local client whose gl_max_size is
  outside 128..512; the engine reported the GPU's maximum. Fixed: gl_max_size
  at most 512 (ref/gl/gl_opengl.c). A second phone could not join before.
- MP-9 cs16-client HUD_TempEntUpdate: stack-use-after-scope (vEndPos used
  outside its block). Fixed: patch_cs_tentendpos.
- MP-10 Instagib / Crowbars / Snarks / Rockets gave no weapons: AG's bans
  also block start weapons. Fixed: the modes unban their own weapons; checked
  gauss(90), crowbar, crowbar+snark(10), crowbar+rpg(5), kills credited.
- MP-11 Co-op (ios-coop): every level change starts the next map afresh (the
  engine has no smooth transition with more than one player slot,
  sv_game.c "multiplayer doesn't support smooth transition"), so everyone
  arrived with no suit, weapons or armour; a fallen player respawned with
  nothing, too. Checked: 14 weapons + armour 15 before c1a0e->c1a0c, none
  after. Draft fix for ios-coop (patches/ios-coop-kit-and-unstick.patch):
  each player's kit (suit, long jump, weapons, clips, ammo, active weapon;
  health and armour on a level change) is kept by the game and given back on
  the next spawn on that map; a late joiner gets a teammate's weapons with
  their default ammo. Checked 3/3 runs: 14 weapons kept through
  c1a0e->c1a0c, a death each, c1a0c->c1a0e; ASan clean.
  Not fixed by it: map state is not kept either (going back to a map you
  left starts it afresh; env_global state is lost). Only seen to matter if a
  later map checks a global: not checked map by map.
- MP-12 Co-op: two players placed on one spot are stuck inside each other
  for good (c1a0c starts players in a box with a trigger_teleport to one
  destination; both landed at 1257 614 -348 and neither could move; alone,
  the host moves). Fixed in the same draft patch: a co-op player inside
  another steps to a free spot beside them (checked: "moved", 64 units
  apart, both move).
- MP-13 Co-op, maps meant to be entered only by a transition. Same cause as
  MP-11 (every map starts afresh). Found by walking every trigger_changelevel
  with two players (two.py coopall); all fixed in the draft patch unless said:
  - c1a2d's start spot is inside a crate: both players stuck for good. A
    player stuck for a second in the map or a brush entity now steps to a
    free spot with a floor (checked: "stuck in func_breakable, moved").
  - c2a2a: player 2 was put 64 units from the host on the live rail
    (trigger_hurt) and died. Spots in an active trigger_hurt /
    trigger_changelevel / trigger_teleport, or in water/slime/lava, are no
    longer used (checked: alive).
  - c1a4e has no info_player_start (the only one of the 96 valve maps): both
    fell through the void (z -36821 and falling). Now by the landmark that
    led there (checked: in the map).
  - c2a2c, c2a2f: the start spot is where the train is in single player;
    without it the first player stood on the live rail and died. Now a safe
    spot near it (c2a2f checked 100/100). c2a2c: still hurt by the train
    itself (health 4 after ~20 s). NOT FIXED: "On A Rail" (c2a2*) and the
    c0a0 tram ride need the train carried across the level change.
    Fixing that means smooth transitions in co-op in the engine
    (SV_QueueChangeLevel turns them off with more than one slot, and
    SV_PutClientInServer restores only the first client of a saved level).
    A design call for the lead.
  - Tried and dropped: placing arriving players relative to the landmark, as
    single player does. Players reconnect in any order, so they arrived
    1000+ units apart, and arrival inside the next map's trigger back caused a
    changelevel loop.
- MP-14 Multiplayer Modes: "Last Man Standing" and "Capture the Flag" abort
  every AG client. AG's HUD strcpy's the mode's name into 16 bytes
  (AgHudSettings::MsgFunc_Settings, aghudsettings.cpp:126). Caught by the
  plain build's _FORTIFY_SOURCE (__strcpy_chk), 2 of 2 runs; ASan misses it
  (the overflow stays inside the object). Fixed: launcher_menu.m writes such
  names as LMS / CTF; 3 of 3 clean. Patch for ios-ag (bounded copies):
  patches/ios-ag-settings-overflow.patch, checked with a 27-character name.
  On a phone: an abort if the iOS build has fortify on (Apple's headers do
  when optimising, as far as I know; not checked on a phone).
- MP-15 Engine/ref_gl: every map change leaked each decal's poly (Render
  Zone): R_ClearDecals zeroed the pool without freeing them. 82 per c1a1
  change, up to the whole pool (4096 bullet holes) after a fight. Fixed in
  ref/gl/gl_decals.c; Render Zone flat over 16 loads (was +112.6 KB).
  Note: the rig runs libref_gles3compat.so; swap both renderer libraries.
- Memory (plain build, Linux): co-op 18 chapter maps x 3 laps, RSS 312.1 ->
  315.4 -> 315.4 MB at lap ends; AG 12 modes x 3, RSS 291.7 flat, pools
  86.10 / 86.15 / 86.20 (decal leak still in, MP-15); CS 8 maps x 3: see
  checklist. FileSystem Pool +8.5 KB over 16 loads remains (not chased).
- MP-16 ReGameDLL leaked ~15 KB every CS map change: each map's
  CCSBotManager made a new BotPhraseManager and BotProfileManager (BotChatter
  and BotProfile parsed again) and never freed the last; each hostage's
  CLocalNav (3.2 KB) was never freed. ASan at exit: 382 KB over a 25-map lap
  before; 3.9 KB, all one-time, over 6 maps after. Fixed: patch_cs_botmanagers
  (made once and kept: freeing could leave bots' profile pointers dangling),
  patch_cs_hostagenav (freed in OnFreeEntPrivateData). Checked: bots,
  rounds, rescues on cs_italy, cs_office, cs_747, cs_havana, de_dust2,
  de_aztec; no ASan errors.
- Memory after MP-15 (decals), CS 8 maps x 3 laps (plain): pools 135.24 /
  135.23 / 135.30 (were 135.29 / 135.41 / 135.59). RSS 524.7 / 531.3 / 533.5
  MB at lap ends: +2.2 MB lap 2 -> 3 with the engine's pools flat. The game
  DLL leaks of MP-16 were still in that run (~0.1 MB a lap); the rest is not
  explained. Mesa / malloc on the rig? Not proven either way. Phone needed.
- AG upstream (not ours, not fixed): s_Bans maps "weapon_shotgun" to
  ag_ban_357 (aggamerules.cpp:662) before its own entry.
- AG ASan: new-delete-type-mismatch in CVoiceStatus::FreeBitmaps
  (voice_status.cpp:782, vgui); ~500-600 KB vgui Panel/BitmapTGA at exit,
  one-time. Not phone-relevant (freevgui).
- Map data, same on PC: AG missing overviews/locs, agctf_omen ammo_556,
  ambience/mechwine.wav; de_cbble decal "{arrow2cBLACK" in no wad.
- Nav generation on first bot use: ~60 s per map on the rig (ASan). Normal CS.
- bot_join_after_player 1 (default): bots are kicked while the player has no
  team. Normal CS.
