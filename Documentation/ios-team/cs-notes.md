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
- CS-3 (open, data): the owner's data has no BotProfile.db: bot_add says "All
  bot profiles at this difficulty level are in use" and adds nobody. The app
  doesn't ship one (Valve's). The rig uses scripts/ios/rig/cs/BotProfile.db,
  written here. Question for the lead: ship our own in extras.pk3?
- CS-4 (note): no maps/*.nav in the data: the first bot on each map builds
  the nav mesh (~60 s on the asan rig for de_dust2), saved to cstrike/maps.
