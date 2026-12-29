# Counter-Strike (team/cs) notes

Working notes of the Counter-Strike team member: cs16-client's client and
menus, ReGameDLL_CS server and its bots, game folder cstrike, as the iOS app
plays them, on the Linux rig (scripts/ios/rig). Nothing here is taken from
the game data beyond file names and counts.

## Rig
- `scripts/ios/patch_cs16.sh`: the iOS build's cs16-client patches (moved out
  of build_trilogy.sh so the rig applies the very same ones).
- `scripts/ios/rig/build.sh` builds cs16-client (client, menu, regamedll) for
  Linux with those patches (ASan in the asan kind), into w-*/cstrike, plus the
  same extras.pk3 subset the IPA ships. `CS16=0` skips it; `CS16_REV` pins.
- Needs `git submodule update --init --recursive` in the engine tree first
  (libbacktrace), and `apt-get update` before build.sh's apt line on a fresh
  container.

## The owner's cstrike data (file names only)
- steam.inf PatchVersion 1.1.2.7 (an old, pre-2013 Steam copy).
- 25 maps: as_oilrig cs_747 cs_assault cs_backalley cs_estate cs_havana
  cs_italy cs_militia cs_office cs_siege de_airstrip de_aztec de_cbble
  de_chateau de_dust de_dust2 de_inferno de_nuke de_piranesi de_prodigy
  de_storm de_survivor de_torn de_train de_vertigo.
- No Training maps (tr_*), no BotProfile.db / BotChatter.db, no
  sound/radio/bot: the 2013 Steam update added those. liblist.gam has
  trainmap tr_1.

## Bugs
- CS-1 (fixed, patch_cs16.sh): cl_dll/hud.cpp COM_FileBase reads one byte
  before the game folder name ("cstrike" has no slash) at every start.
  ASan global-buffer-overflow in HUD_IsGame at HUD_Init: the asan rig could
  not even start CS. Harmless-looking on the phone but out of bounds.
- CS-2 (fixed, patch_cs16.sh): cl_dll/particleman/CFrustum.cpp defines
  GL_PROJECTION_MATRIX as 0x0BA1 (GL_NORMALIZE). Every frame: TriAPI
  GetMatrix passes it to glGetFloatv, GL_INVALID_ENUM (gles3compat's shim only
  knows 0x0BA7), proj[] left unfilled. Before: 2430 "GL_INVALID_ENUM at
  gl_rmain.c:930" in 3 s of de_dust2; after: 0. CS's own weather particles
  cull by PVS only, so nothing was visibly wrong. The frustum's matrix
  product itself is also garbled (upstream), unused by CS's particles: left.
- CS-3 (fixed): the owner's data has no BotProfile.db: bot_add said "All
  bot profiles at this difficulty level are in use" and added nobody.
  scripts/ios/cs16/BotProfile.db (ours: tree names, our own templates) goes
  into cstrike/extras.pk3 (pack_cs16_extras). On iOS the bundle is the
  engine's -rodir, mounted below Documents/cstrike, so a player's own file
  wins. Checked on the rig with that layout: own file loose -> its names;
  none -> ours. check_no_game_data.py allows exactly that file, by its first
  line (tested: passes with ours, fails with Valve's in its place).
  No BotChatter.db: bots don't talk or use the radio (as without it on PC).
- CS-4 (note, as on PC): no maps/*.nav in the data: the first bot on each
  map builds the nav mesh (22-100 s on the asan rig), saved to cstrike/maps.
- Merged team/mp (2ad93b1): its patch_cs16.sh fixes were CS-1 and CS-5;
  one patch_cs16.sh now. Its COM_FileSize slash fix (MP-4) is in. Also
  cherry-picked hl2's gl2_shim GL_QUADS fix (2e8e666), the Mesa crash at
  round start (MP-6), for clean runs.
- CS-5 (fixed, patch_cs16.sh): text_message.cpp StripEndNewlineFromString
  reads str[-1] for an empty message (round start with bots): ASan
  heap-buffer-overflow, every round.
- CS-6 (fixed, patch_cs16.sh): entity.cpp HUD_TempEntUpdate traces
  FTENT_BODYTRACE temp entities to `vEndPos`, a vector whose block had ended
  (ASan stack-use-after-scope, caught in the engine's PM_PlayerTraceExt; the
  engine isn't built to recover, so the game stopped). Both de_dust2 runs at
  the first round.
- CS-7 (fixed, patch_cs16.sh): with the iOS menu text patch, multi-line
  text in CS's team and class menus ran into itself. cs16-client has a
  second copy of the sizes (public/mainui/font/FontRenderer.h) that the
  items use, while the fonts come from 3rdparty/mainui_cpp's: measured
  charH 8 against a 10 px font. Both copies are patched now; screenshots
  clean. (The engine's own mainui has one copy: HL's menus unaffected.)
- CS-8 (fixed, patch_mainui.sh): patch_cs_play_first no longer fit upstream
  (New Game's place is now inside `if( bShowNewGame )`, never true in CS):
  Multiplayer got no position and sat at the screen's top left corner, over
  the title, under a notch on a phone. The check passed anyway. The patch now
  places it just before the topmost items and checks the resulting order.
- CS-9 (fixed, patch_cs16.sh): "Hazard course" was shown with no tr_1 map
  (pre-2013 data) and ended in Host_Error "Could not load model
  maps/tr_1.bsp". Shown only when the map exists (Load game goes with it).
- Note: `newgame` in cstrike starts c0a0 (no startmap in CS's liblist, the
  engine's default) from the valve folder: not reachable from CS's menus.
- CS-11 (fixed, ios_weapons.c): the weapon wheel named CS weapons from
  their class names (Hegrenade, Mp5navy, Deagle); CS's names added.
- CS-12 (fixed, patch_cs16.sh): View readme's hint showed "StringsList_194".
- Checked: buy menu by its commands (de_dust2, CT, $16000): m4a1 deagle
  vesthelm hegren flash sgren defuser nvgs = $7000 off, $9000 left, as the
  prices say; ak47 refused for CT. Radar, money, timer, armor, weapon slots
  drawn; gles3compat's radar matches the desktop GL renderer within 4 levels.
- Note: on iOS touch_enable is forced 0 (ios_touch_glue.c: the app's overlay
  replaces the engine's touch buttons), so cs16-client's own touch layout
  (buy/team/radio/numbered-menu buttons, extras.pk3's touch/) is never shown.
  Team, class and buy menus are mainui windows (tappable); the team menu
  opens by itself on joining, but nothing on the overlay opens the buy menu
  (`buy`), the scoreboard (+showscores), radio, drop or nightvision: only
  the console. touch.cfg also names touch_profiles/phone_ahsim.cfg, which
  doesn't exist (the presets are in touch_presets/).
- Note: the data's sprites/hud.txt says 215 entries and has 190 (Valve's
  file); "d_trigger_hurt sprite not found" falls back to the skull, as on PC.
- CS-13 (fixed, patch_cs16.sh): radio menus (radio1-3) and the server's
  other numbered menus never appeared. cs16-client with _extended_menus 1
  (its default) turns them into `exec touch/radioa.cfg` etc., which only the
  engine's touch buttons draw, and those are off on iOS (and on PC without
  touch). Now they're drawn as the HUD's text menu when touch_enable is 0.
  Rig, de_dust2: before, radio1 printed "execing touch/radioa.cfg" and the
  screen showed no menu; after, "Radio Commands" with its 6 items, slot1
  sent "Player (RADIO): Cover Me!", slot10 closed it. Picking an item still
  needs number keys (an iPad keyboard works through SDL); a phone has none
  on the overlay: part of CS-10.
- CS-10 (partly done, a46752b, needs a phone): in CS the overlay had no way
  to buy or see the scores, and SAVE/LOAD did nothing (a listen server can't
  save). The owner approved BUY and SCORES in SAVE and LOAD's spots, only
  when the game folder is cstrike (IOS_GameIsCS): BUY taps `buy`, SCORES
  holds +showscores. They keep SAVE/LOAD's moves, size and opacity, and have
  no hold actions. ios_touch_glue.c also drops any quick or menu save/load
  action in CS. The C glue compiles against the engine's headers on Linux;
  ios_touch.m is unchecked (no macOS here). Check on a phone: the labels
  read BUY/SCORES in CS and SAVE/LOAD in HL after switching games; BUY opens
  the buy window; SCORES shows while held and goes on release, also when
  the finger slides off; holding either does nothing more.
  Not approved yet: radio, drop, nightvision, menu numbers. The smallest
  version I'd suggest: a row of number buttons (1-9, 0) along the left edge,
  shown only while the HUD's text menu is open (radio, server votes), each
  sending slotN. The client would need to say when its text menu is open
  (cs16-client's CHudMenu::m_fMenuDisplayed, through a cvar or a patched
  call). RADIO could then be one button: a tap sends radio1, and each tap
  after that, while the menu is open, moves on to radio2, radio3, then off.
- Checked: the buy window by `buy` (what BUY sends), T on de_dust2 at
  $16000. It's mainui's tappable window, with all 8 categories, auto-buy,
  re-buy and "Auto buy ammo". `autobuy` bought the AK-47, armor and ammo:
  $16000 down to $12200, with the HUD showing -1000 for the last item.
  `cancelselect` doesn't close the window; its own 0 CANCEL does (by touch,
  with the overlay hidden while it's open).
- Rig note: tour2's cs_backalley had no bots (12 rounds, 0 kills, no nav).
  I had removed the loose BotProfile.db and replaced w-asan's extras.pk3
  while the game ran, so it was reading the old pk3, which has no profiles
  ("Cannot access bot profile database"). That's an artifact of the run, not
  a game bug: it's re-run alone. From now on every parallel run gets its own
  `cp -al` copy of the game folder, and data isn't changed under a running
  game.
- CS-14 (fixed; the same as mp's MP-16, and the join keeps mp's patch:
  patch_cs_botmanagers makes the phrase and profile managers once, rather
  than freeing the old ones as fb683f2 did): leaks that grew with every map change, in
  ReGameDLL. (a) Each map's CCSBotManager made a new BotPhraseManager and
  BotProfileManager without freeing the last map's: about 8 KB a map.
  (b) Each hostage's CLocalNav (3.2 KB) was never freed, because entities
  are freed without their destructors; it's now deleted in
  OnFreeEntPrivateData. Tour2 (25 maps, ASan) exit LeakSanitizer: 319 KB in
  2634 allocations, mostly these. After, leak2 (cs_italy plus 7
  changelevels through hostage and bomb maps, 6 bots): 7.4 KB, no
  CCSBotManager/CLocalNav entries, no ASan errors. Bots reconnect at every
  map (new "connected" lines), so no profile pointer outlives its manager.
  Left: profile names (BotProfile has no destructor, and profiles copy
  templates by assignment, so freeing them is not safe without more work),
  about 200 bytes a map; and pending bot chatter statements of a kicked
  bot, about 2.5 KB over the whole tour.
- Rig note: leak1 crashed on its first map in GL2_FlushPrims
  (CL_DrawParticles): w-asan's engine predates hl2's cherry-picked fix.
  Runs from here on use -nobufstor (the join's drive.py), the phone's path.
- CS-15 (fixed, engine/client/dll_int/cl_game.c): on every visit to a map
  played before, its radar overview (cs16-client's LoadMapSprite of
  overviews/<map>.bmp) was loaded again into the same model, with a new
  pool, and the old one was left behind: +25 pools and +0.10 MB of pools a
  lap over 25 maps. pfnLoadMapSprite now returns the model it already has.
  Plain build, 25 maps a lap, 10 bots kicked and re-added every lap:
  before, at 8115514, 5 laps: pools at lap ends 160.53 / 160.63 / 160.73 /
  160.84 / 160.94 MB, with 293 / 318 / 343 / 368 / 393 pools. After, 3 laps:
  160.43 / 160.43 / 160.43 MB, 268 pools every lap. RSS at lap ends shows no
  trend in either: 594 / 604 / 589 / 590 / 591 before, 590 / 600 / 601 after
  (it moves ±15 MB from map to map). The radar draws as before on the
  second visit (de_dust2 → cs_office → de_dust2, screenshot).
- Long sessions summary: on the engine from before the join's decal fixes,
  8 laps grew 0.17 MB of pools a lap ("Render Zone" plus the overviews).
  With the join (8115514) Render Zone is flat. With CS-15, every pool is
  flat from lap 1 to lap 3. No crash, Host_Error or failed map load in 16
  laps × 25 maps over these runs.
