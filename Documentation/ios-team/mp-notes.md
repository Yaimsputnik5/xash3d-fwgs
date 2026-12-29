# mp (Counter-Strike, Multiplayer Modes, Co-op): working notes

Branch team/mp (from team/rig). Rig: `bash scripts/ios/rig/build.sh asan /home/rig`
now also builds, for Linux: ios-ag -> ag (ag_amd64.so + client), ios-coop ->
valve/dlls/hlcoop_amd64.so (server only), cs16-client (client, menu with
stb fonts and the iOS menu patches, ReGameDLL_CS) -> cstrike, with
scripts/ios/patch_cs16.sh. Game libs built with -fsanitize-recover=address so
one run collects every report (ASAN_OPTIONS halt_on_error=0).
Start: -game cstrike -dll @cs ; -game ag -dll @ag ; -game valve -dll @hlcoop +coop 1 +maxplayers 4 +deathmatch 0.

## Data (owner's copy, /home/rig/data)
- cstrike: 25 maps (as_oilrig cs_* de_*), NO training maps (tr_1..tr_3), NO
  BotProfile.db / BotChatter.db / sound/radio/bot, no gfx/shell, no .nav files.
- ag: 27 maps (10 agctf_*, no agdom_* maps), gamemodes/ has AG's cfgs.

## Findings
- MP-1 cs16-client COM_FileBase reads in[-1] (hud.cpp:171) at HUD_Init: ASan
  global-buffer-overflow. Harmless on phone in practice. Fixed: patch_cs_filebase.
- MP-2 cs16-client StripEndNewlineFromString reads/may write str[-1] on an
  empty TextMsg argument (every connect). Fixed: patch_cs_stripnewline.
- MP-3 No BotProfile.db -> "All bot profiles at this difficulty level are in
  use": bot_add adds NO bots. A player whose CS folder lacks it (as this data)
  gets an empty game. Tested: a profile file of our own (original names) makes
  bots work. Fix to decide: ship/write our own BotProfile.db when missing.
- MP-4 Engine COM_FileSize didn't accept "maps\\x.bsp" (DOS slashes): CS bots
  stored bsp size -1 in .nav files. Fixed in engine/common/common.c; checked:
  2057288 bytes now.
- MP-5 GL_INVALID_ENUM every frame at gl_rmain.c:930 (after the client's
  DrawTransparentTriangles) in CS only. Open.
- MP-6 SIGSEGV in Mesa from GL2_FlushPrims (gl2_shim.c:966,
  DrawRangeElementsBaseVertex) via CL_DrawParticles at round start, de_dust2
  with 10 bots, spectating. Open, reproducing.
- Nav generation on first bot use: ~60 s per map on the rig (ASan). Normal CS.
- bot_join_after_player 1 (default): bots are kicked while the player has no
  team. Normal CS.
