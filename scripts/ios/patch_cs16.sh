#!/bin/bash
# The iOS build's changes to cs16-client's source (its ReGameDLL_CS server
# and its copy of the menus), applied at build time so cs16-client stays as
# upstream has it. Used by build_trilogy.sh and by the Linux test rig
# (scripts/ios/rig/build.sh), so both play the same code. Each patch fails
# loudly if upstream code moved. Needs patch_mainui.sh sourced first.

CS16_FILES=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/cs16

# ReGameDLL_CS dlls/bot/cs_bot_manager.cpp: every map's CCSBotManager made
# a new BotPhraseManager and BotProfileManager (loading BotChatter.db and
# BotProfile.db again) and nothing freed the last ones: ~11 KB a map change
# (ASan at exit, 24 changes). Made once and kept, as the files don't change
# (freeing them could leave a bot's profile pointer dangling).
patch_cs_botmanagers() {
	local f="$1/3rdparty/ReGameDLL_CS/regamedll/dlls/bot/cs_bot_manager.cpp"
	perl -0pi -e 's/(\r?\n)(\tTheBotPhrases = new BotPhraseManager;)/$1\t\/\/ iOS port: once, not again every map (the last ones were never freed)$1\tif (!TheBotPhrases)$1\t{$1$2/; s/(\r?\n)(\r?\n#ifdef REGAMEDLL_FIXES\r?\n\tAddServerCommands\(\);\r?\n#endif\r?\n\})/$1\t}$1$2/' "$f"
	[ "$(grep -c 'if (!TheBotPhrases)' "$f")" = 1 ] && perl -0ne 'exit !/\t\}\r?\n\r?\n#ifdef REGAMEDLL_FIXES\r?\n\tAddServerCommands\(\);/' "$f" \
		|| { echo "ReGameDLL: bot managers patch didn't apply to $f"; return 1; }
}

# ReGameDLL_CS dlls/cbase.cpp OnFreeEntPrivateData: CHostage::Spawn new's a
# CLocalNav (3.2 KB) that nothing frees: every hostage leaked it at each map
# change (ASan at exit: 36 of them in one lap).
patch_cs_hostagenav() {
	local f="$1/3rdparty/ReGameDLL_CS/regamedll/dlls/cbase.cpp"
	perl -0pi -e 's/(\tpEntity->UpdateOnRemove\(\);(\r?\n))/$1$2\t\/\/ iOS port: a hostage\x27s local nav (new\x27d in CHostage::Spawn, never freed)$2\tif (CHostage *pHostage = dynamic_cast<CHostage *>(pEntity))$2\t{$2\t\tdelete pHostage->m_LocalNav;$2\t\tpHostage->m_LocalNav = nullptr;$2\t}$2/' "$f"
	grep -q 'delete pHostage->m_LocalNav;' "$f" || { echo "ReGameDLL: hostage local nav patch didn't apply to $f"; return 1; }
}

patch_cs16_source() {
	local cssrc=$1
	# The CS server opens the engine's filesystem_stdio itself, from the
	# current directory, which on iOS is Documents, not the app: without it
	# bot chatter loading reads a NULL filesystem (Training crashed). Also try
	# the app's own folder, where the engine loaded it from.
	local csmod="$cssrc/3rdparty/ReGameDLL_CS/regamedll/public/interface.cpp"
	perl -0pi -e 's|(_snprintf\(str, sizeof\(str\), "%s\.dylib", szAbsoluteModuleName\);\r?\n\t\thDLL = dlopen\(str, RTLD_NOW\);\r?\n)|$1\t\tif (!hDLL)\n\t\t{\n\t\t\t_snprintf(str, sizeof(str), "\@executable_path/%s", pModuleName);\n\t\t\thDLL = dlopen(str, RTLD_NOW);\n\t\t}\n|' "$csmod"
	grep -q '@executable_path/%s' "$csmod" || { echo "cs16-client: filesystem path patch didn't apply"; return 1; }
	# Every map makes a new bot manager, which made a new bot phrase and
	# profile manager without freeing the last map's: about 8 KB lost at
	# every map change (24 of each after 25 maps, LeakSanitizer).
	local botmgr="$cssrc/3rdparty/ReGameDLL_CS/regamedll/dlls/bot/cs_bot_manager.cpp"
	perl -pi -e 's/^\t(TheBot(Phrases|Profiles)) = new (BotPhraseManager|BotProfileManager);(\r?)$/\tdelete $1;$4\n\t$1 = new $3;$4/' "$botmgr"
	[ "$(grep -c -P '^\tdelete TheBot(Phrases|Profiles);\r?$' "$botmgr")" = 2 ] || { echo "cs16-client: bot manager leak patch didn't apply"; return 1; }
	# Each hostage's local nav (3 KB) was never freed: entities go without
	# their destructors. Freed with the hostage now.
	local cbase="$cssrc/3rdparty/ReGameDLL_CS/regamedll/dlls/cbase.cpp"
	perl -0pi -e 's/(\tpEntity->UpdateOnRemove\(\);\r?\n)/$1\n\tCHostage *pHostage = dynamic_cast<CHostage *>(pEntity);\n\tif (pHostage && pHostage->m_LocalNav)\n\t{\n\t\tdelete pHostage->m_LocalNav;\n\t\tpHostage->m_LocalNav = nullptr;\n\t}\n/' "$cbase"
	grep -q 'delete pHostage->m_LocalNav;' "$cbase" || { echo "cs16-client: hostage nav leak patch didn't apply"; return 1; }
	# The HUD's COM_FileBase reads one byte before its string when the name
	# has no slash (the game folder, "cstrike", at every start): an
	# out-of-bounds read, which AddressSanitizer stops the game for.
	local hud="$cssrc/cl_dll/hud.cpp"
	perl -0pi -e 's/\tif \( in\[start\] != \x27\/\x27 && in\[start\] != \x27\\\\\x27 \)\r?\n\t\tstart = 0;/\tif ( start < 0 || ( in[start] != \x27\/\x27 && in[start] != \x27\\\\\x27 ) )\n\t\tstart = 0;/' "$hud"
	grep -q 'if ( start < 0 || ( in\[start\]' "$hud" || { echo "cs16-client: COM_FileBase patch didn't apply"; return 1; }
	# The particle manager asks the renderer for the projection matrix with
	# GL_NORMALIZE's number (0x0BA1, not 0x0BA7): a GL error every frame and
	# a frustum made from an unfilled matrix.
	local fru="$cssrc/cl_dll/particleman/CFrustum.cpp"
	perl -pi -e 's/^#define GL_PROJECTION_MATRIX 0x0BA1$/#define GL_PROJECTION_MATRIX 0x0BA7/' "$fru"
	grep -q '^#define GL_PROJECTION_MATRIX 0x0BA7$' "$fru" || { echo "cs16-client: particle frustum patch didn't apply"; return 1; }
	# An empty text message (round start, with bots) makes the HUD's
	# StripEndNewlineFromString read the byte before it: index -1.
	local tm="$cssrc/cl_dll/text_message.cpp"
	perl -0pi -e 's/(int s = strlen\( str \) - 1;\r?\n\tif \( )(str\[s\] == \x27\\n\x27 \|\| str\[s\] == \x27\\r\x27 \))/$1s >= 0 \&\& ( $2 )/' "$tm"
	grep -q 'if ( s >= 0 && ( str\[s\]' "$tm" || { echo "cs16-client: StripEndNewlineFromString patch didn't apply"; return 1; }
	# Temporary entities that trace along their velocity (FTENT_BODYTRACE)
	# traced to a vector whose block had ended: the trace's end point was a
	# dead stack slot (AddressSanitizer: stack-use-after-scope). The vectors
	# now live as long as the trace.
	local ent="$cssrc/cl_dll/entity.cpp"
	perl -0pi -e 's/(\t+)(pmtrace_t pmtrace;\r?\n\t+Vector \*p_vEndPos;)(\r?\n)(.*?)\t+Vector vVel, vEndPos;\r?\n/$1$2$3$1Vector vVel, vEndPos;$3$4/s' "$ent"
	[ "$(grep -c 'Vector vVel, vEndPos;' "$ent")" = 1 ] && perl -0ne 'exit( /Vector \*p_vEndPos;\r?\n\t+Vector vVel, vEndPos;/ ? 0 : 1 )' "$ent" || { echo "cs16-client: temp entity trace patch didn't apply"; return 1; }
	# Hazard course (Training) only when its map is there: players' copies
	# from before Steam's 2013 update have no tr_1, and the button ended in a
	# Host_Error ("Could not load model maps/tr_1.bsp").
	local mm="$cssrc/3rdparty/mainui_cpp/menus/Main.cpp"
	perl -0pi -e 's/(if\( gMenu\.m_gameinfo\.trainmap\[0\] && stricmp\( gMenu\.m_gameinfo\.trainmap, gMenu\.m_gameinfo\.startmap \) != 0)( \))/$1\n\t\t&& []{ char path[96]; snprintf( path, sizeof( path ), "maps\/%s.bsp", gMenu.m_gameinfo.trainmap ); return EngFuncs::FileExists( path ) != 0; }( )$2/' "$mm"
	grep -q 'return EngFuncs::FileExists( path ) != 0; }( ) )' "$mm" || { echo "cs16-client: Hazard course patch didn't apply"; return 1; }
	# View readme's hint is a string no list has (upstream): the main menu
	# showed "StringsList_194"
	perl -pi -e 's/L\( "StringsList_194" \)/L( "Read the game\x27s readme file." )/' "$mm"
	grep -q "L( \"Read the game's readme file.\" )" "$mm" || { echo "cs16-client: readme hint patch didn't apply"; return 1; }
	# Radio and other numbered menus became a touch config to exec
	# (touch/radioa.cfg...), drawn only by the engine's touch buttons, which
	# iOS turns off for its own overlay: radio1 showed nothing. With the
	# engine's touch off they're drawn as text, as on PC.
	local menu="$cssrc/cl_dll/menu.cpp"
	perl -pi -e 's/^\tif\( _extended_menus->value != 0\.0f \)$/\tif( _extended_menus->value != 0.0f && CVAR_GET_FLOAT( "touch_enable" ) != 0.0f )/' "$menu"
	grep -q '_extended_menus->value != 0.0f && CVAR_GET_FLOAT( "touch_enable" )' "$menu" || { echo "cs16-client: text menus patch didn't apply"; return 1; }
	# ReGameDLL leaks at every map change (team/mp MP-16)
	patch_cs_botmanagers "$cssrc" || return 1
	patch_cs_hostagenav "$cssrc" || return 1
	patch_menu_buttons "$cssrc/3rdparty/mainui_cpp" || return 1
	patch_menu_text "$cssrc/3rdparty/mainui_cpp" || return 1
	# cs16-client has a second copy of the menus' text sizes, which the
	# items take theirs from (the fonts come from the first): patched alone,
	# glyphs were a quarter bigger than their lines, and multi-line text
	# (the team and class menus' descriptions) ran into itself.
	patch_menu_text "$cssrc/public/mainui" || return 1
	patch_cs_play_first "$cssrc/3rdparty/mainui_cpp" || return 1
}

# Only these parts of cs16-client's 3rdparty/cs16client-extras go out, never
# the rest (it carries Valve's and YaPB's files): an extras.pk3 of its own
# touch layouts, icons and settings, plus our own bot profiles
# (scripts/ios/cs16/BotProfile.db). In the app the pk3 is in the bundle,
# the engine's read-only root, below the player's Documents/cstrike: their
# own BotProfile.db, if they have one, is used instead.
pack_cs16_extras() {
	python3 - "$1/3rdparty/cs16client-extras" "$2" "$CS16_FILES/BotProfile.db" <<'PY'
import os, sys, zipfile
src, out, bots = sys.argv[1], sys.argv[2], sys.argv[3]
keep = ("touch/", "touch_default/", "touch_presets/", "userconfig.d/", "touch.cfg")
banned = (".bsp", ".wav", ".mp3", ".mdl", ".spr", ".wad", ".db", ".pak")
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
    for d, dirs, files in os.walk(src):
        dirs.sort()
        for f in sorted(files):
            path = os.path.join(d, f)
            name = os.path.relpath(path, src).replace(os.sep, "/")
            if name.startswith(keep) and not name.lower().endswith(banned):
                z.write(path, name)
                n += 1
    z.write(bots, "BotProfile.db")
print(f"cstrike/extras.pk3: {n} files of cs16-client's own and our BotProfile.db")
sys.exit(0 if n else 1)
PY
}
