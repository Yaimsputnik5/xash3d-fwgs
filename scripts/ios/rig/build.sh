#!/bin/bash
# The Linux test rig for the iOS port: the engine with the phone's renderer
# (gles3compat), the games' code as CI builds it for iOS (the cheat ammo
# patch included), the owner's game data, run as an ordinary user under Xvfb.
#
#   bash scripts/ios/rig/build.sh [asan|plain] [RIGDIR]
#
# asan (default): AddressSanitizer + LeakSanitizer, for leaks and memory
# errors. plain: optimised, no sanitizer, for long sessions (memory in use
# is then what the phone would see, give or take the GL driver).
#
# GAME DATA is the owner's own copy, a private release of their private repo
# sithewok13-dev/jk-files (halflife-all.zip). It is unpacked into RIGDIR,
# outside every repository. Never commit it, upload it, put it in a CI log or
# artifact, or publish screenshots or text taken from it.
set -euo pipefail
KIND=${1:-asan}
RIG=${2:-/home/rig}
SRC=$(cd "$(dirname "$0")/../../.." && pwd)
W=$RIG/w-$KIND
B=$RIG/build-$KIND
mkdir -p "$RIG"

apt-get install -y -q libsdl2-dev libegl-dev libgles-dev libfreetype-dev libfontconfig-dev xvfb >/dev/null
id rig >/dev/null 2>&1 || useradd -m rig

# the data, once per container
if [ ! -d "$RIG/data/valve/maps" ]; then
	if [ ! -f "$RIG/halflife-all.zip" ]; then
		ID=$(gh api "repos/sithewok13-dev/jk-files/releases/tags/halflife-data" --jq '.assets[] | select(.name=="halflife-all.zip") | .id')
		gh api -H "Accept: application/octet-stream" "repos/sithewok13-dev/jk-files/releases/assets/$ID" > "$RIG/halflife-all.zip"
	fi
	mkdir -p "$RIG/data"
	unzip -q -o "$RIG/halflife-all.zip" -d "$RIG/data"
fi

# the engine: a copy of this tree with the rig's stdin patch (the iOS build
# never has it), so console commands can come in through stdin
rm -rf "$B/src"; mkdir -p "$B"
git -C "$SRC" worktree prune
cp -a "$SRC" "$B/src"
( cd "$B/src" && git apply scripts/ios/rig/stdin.patch )
T=asan; [ "$KIND" = plain ] && T=fast
( cd "$B/src" && ./waf configure -8 -T "$T" --enable-gles3compat -o "$B/out" >"$B/configure.log" 2>&1 \
	&& ./waf build install -o "$B/out" --destdir="$W" -j"$(nproc)" >"$B/build.log" 2>&1 ) \
	|| { tail -n 30 "$B/configure.log" "$B/build.log"; exit 1; }

# the games' code: the branches CI builds, with the iOS patches
. "$SRC/scripts/ios/patch_hlsdk.sh"
for pair in master:valve opfor:gearbox bshift:bshift; do
	br=${pair%%:*}; dir=${pair##*:}; hs="$B/hlsdk-$br"
	[ -d "$hs" ] || git clone -q --depth 1 --recursive --shallow-submodules -b "$br" https://github.com/FWGS/hlsdk-portable "$hs"
	git -C "$hs" checkout -q -- . ; patch_hlsdk_ammo "$hs"
	( cd "$hs" && ./waf configure -8 -T "$T" -o build >/dev/null && ./waf build -o build -j"$(nproc)" >"$hs.log" 2>&1 ) || { tail -n 30 "$hs.log"; exit 1; }
	mkdir -p "$W/$dir/dlls" "$W/$dir/cl_dlls"
	cp "$hs"/build/dlls/*_amd64.so "$W/$dir/dlls/"; cp "$hs"/build/cl_dll/client_amd64.so "$W/$dir/cl_dlls/"
done

# the fork's branches, as build_trilogy.sh's HLSDK_OPTIONAL_GAMES: ios-ag
# (Multiplayer Modes, "ag") and ios-coop's server library hlcoop in valve.
# cmake as on iOS (Debug with asserts off), with the sanitizer for asan.
SAN=""; [ "$KIND" = asan ] && SAN="-fsanitize=address -fsanitize-recover=address -fno-omit-frame-pointer"
CFL="-g -DNDEBUG $SAN"; [ "$KIND" = plain ] && CFL="-O2 -g -DNDEBUG"
for entry in ios-ag:ag ios-coop:valve:hlcoop; do
	IFS=: read -r br dir lib <<< "$entry"; hs="$B/hlsdk-$br"
	[ -d "$hs" ] || git clone -q --depth 1 --recursive --shallow-submodules -b "$br" https://github.com/sithewok13-dev/hlsdk-portable "$hs"
	git -C "$hs" checkout -q -- . ; patch_hlsdk_ammo "$hs"
	# the rig's own test hook (never in the iOS build): "rig_frag N [world]"
	# has the player issuing it (or the world) kill player N through the
	# normal damage path, so kill-driven rules (Gun Game, LMS, co-op
	# respawns) can be checked without bots
	perl -0pi -e 's/(void ClientCommand\( edict_t \*pEntity \)\r?\n\{.*?\tentvars_t \*pev = &pEntity->v;\r?\n)/$1\n\tif( FStrEq( pcmd, "rig_frag" ))\n\t{\n\t\tCBaseEntity *pVictim = UTIL_PlayerByIndex( atoi( CMD_ARGV( 1 )));\n\t\tALERT( at_console, "rig_frag %s: %s\\n", CMD_ARGV( 1 ), pVictim ? ( pVictim->IsAlive( ) ? "killed" : "not alive" ) : "no such player" );\n\t\tif( pVictim && pVictim->IsAlive( ))\n\t\t\tpVictim->TakeDamage( pev, CMD_ARGC( ) > 2 ? VARS( INDEXENT( 0 )) : pev, 10000, DMG_BULLET | DMG_NEVERGIB );\n\t\treturn;\n\t}\n/s' "$hs/dlls/client.cpp"
	# "rig_inv N": player N's health, armour, frags, gravity and weapons
	perl -0pi -e 's/(\tif\( FStrEq\( pcmd, "rig_frag" \)\)\r?\n)/\tif( FStrEq( pcmd, "rig_inv" ))\n\t{\n\t\tCBasePlayer *pl = (CBasePlayer *)UTIL_PlayerByIndex( atoi( CMD_ARGV( 1 )));\n\t\tif( !pl ) return;\n\t\tALERT( at_console, "rig_inv %s: alive %d health %d armor %d frags %d deaths %d gravity %g:", CMD_ARGV( 1 ), pl->IsAlive( ), (int)pl->pev->health, (int)pl->pev->armorvalue, (int)pl->pev->frags, pl->m_iDeaths, CVAR_GET_FLOAT( "sv_gravity" ));\n\t\tfor( int i = 0; i < MAX_ITEM_TYPES; i++ )\n\t\t\tfor( CBasePlayerItem *it = pl->m_rgpPlayerItems[i]; it; it = it->m_pNext )\n\t\t\t\tALERT( at_console, " %s(%d)", STRING( it->pev->classname ), it->PrimaryAmmoIndex( ) >= 0 ? pl->m_rgAmmo[it->PrimaryAmmoIndex( )] : -1 );\n\t\tALERT( at_console, "\\n" );\n\t\treturn;\n\t}\n$1/' "$hs/dlls/client.cpp"
	# "rig_changelevel N [centre]": into the N-th trigger_changelevel, as if
	# walked in: at its point nearest the player (or its centre)
	perl -0pi -e 's/(\tif\( FStrEq\( pcmd, "rig_frag" \)\)\r?\n)/\tif( FStrEq( pcmd, "rig_changelevel" ))\n\t{\n\t\tint n = atoi( CMD_ARGV( 1 ));\n\t\tCBaseEntity *t = NULL;\n\t\twhile(( t = UTIL_FindEntityByClassname( t, "trigger_changelevel" )) \&\& n-- > 0 );\n\t\tif( !t ) { ALERT( at_console, "rig_changelevel: none\\n" ); return; }\n\t\tCBaseEntity *pl = CBaseEntity::Instance( pEntity );\n\t\tVector o = ( t->pev->absmin + t->pev->absmax ) * 0.5f;\n\t\tif( CMD_ARGC( ) < 3 ) for( int k = 0; k < 3; k++ ) o[k] = Q_max( t->pev->absmin[k] + 1.0f, Q_min( pev->origin[k], t->pev->absmax[k] - 1.0f ));\n\t\tUTIL_SetOrigin( pev, o );\n\t\tALERT( at_console, "rig_changelevel %s: at %g %g %g\\n", CMD_ARGV( 1 ), pev->origin.x, pev->origin.y, pev->origin.z );\n\t\tt->Touch( pl );\n\t\tt->Use( pl, pl, USE_TOGGLE, 0 );\n\t\treturn;\n\t}\n$1/' "$hs/dlls/client.cpp"
	perl -0pi -e 's/("rig_inv %s: alive %d health %d armor %d frags %d deaths %d gravity %g)(:", CMD_ARGV\( 1 \), pl->IsAlive\( \), \(int\)pl->pev->health, \(int\)pl->pev->armorvalue, \(int\)pl->pev->frags, pl->m_iDeaths, CVAR_GET_FLOAT\( "sv_gravity" \))/$1 origin %g %g %g$2, pl->pev->origin.x, pl->pev->origin.y, pl->pev->origin.z/' "$hs/dlls/client.cpp"
	grep -q '"rig_frag"' "$hs/dlls/client.cpp" && grep -q '"rig_inv"' "$hs/dlls/client.cpp" && grep -q '"rig_changelevel"' "$hs/dlls/client.cpp" \
		&& grep -q 'gravity %g origin %g' "$hs/dlls/client.cpp" || { echo "rig hooks didn't apply to $hs"; exit 1; }
	extra=""; [ -n "$lib" ] && extra="-DSERVER_LIBRARY_NAME=$lib -DBUILD_CLIENT=OFF"
	rm -rf "$hs/build" "$hs/stage"
	( cmake -S "$hs" -B "$hs/build" -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS_DEBUG="$CFL" -DCMAKE_CXX_FLAGS_DEBUG="$CFL" \
		-D64BIT=ON -DCMAKE_SHARED_LINKER_FLAGS="$SAN" -DCMAKE_EXE_LINKER_FLAGS="$SAN" -DCMAKE_INSTALL_PREFIX="$hs/stage" -DGAMEDIR="$dir" $extra >"$hs.log" 2>&1 \
		&& cmake --build "$hs/build" --target install -j"$(nproc)" >>"$hs.log" 2>&1 ) || { tail -n 30 "$hs.log"; exit 1; }
	cp -a "$hs/stage/$dir/." "$W/$dir/"
done

# Counter-Strike as build_trilogy.sh's build_cs16 (its patches, the stb
# menus, client + menu + ReGameDLL_CS), for Linux. cs16-client's own
# extras.pk3 is never used: only the parts build_trilogy.sh ships.
. "$SRC/scripts/ios/patch_mainui.sh"
cs="$B/cs16-client"
[ -d "$cs" ] || git clone -q --recursive --depth 1 --shallow-submodules https://github.com/Velaron/cs16-client "$cs"
git -C "$cs" checkout -q -- . ; git -C "$cs" submodule foreach -q --recursive 'git checkout -q -- .'
csmod="$cs/3rdparty/ReGameDLL_CS/regamedll/public/interface.cpp"
perl -0pi -e 's|(_snprintf\(str, sizeof\(str\), "%s\.dylib", szAbsoluteModuleName\);\r?\n\t\thDLL = dlopen\(str, RTLD_NOW\);\r?\n)|$1\t\tif (!hDLL)\n\t\t{\n\t\t\t_snprintf(str, sizeof(str), "\@executable_path/%s", pModuleName);\n\t\t\thDLL = dlopen(str, RTLD_NOW);\n\t\t}\n|' "$csmod"
grep -q '@executable_path/%s' "$csmod" || { echo "cs16-client: filesystem path patch didn't apply"; exit 1; }
patch_menu_buttons "$cs/3rdparty/mainui_cpp"; patch_menu_text "$cs/3rdparty/mainui_cpp"; patch_cs_play_first "$cs/3rdparty/mainui_cpp"
. "$SRC/scripts/ios/patch_cs16.sh"; patch_cs16_all "$cs"
CSCFL="-O1 -g $SAN"; [ "$KIND" = plain ] && CSCFL="-O2 -g"
rm -rf "$cs/build"
( cmake -S "$cs" -B "$cs/build" -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_C_FLAGS_RELWITHDEBINFO="$CSCFL" \
	-DCMAKE_CXX_FLAGS_RELWITHDEBINFO="$CSCFL" -DCMAKE_SHARED_LINKER_FLAGS="$SAN" -DCMAKE_EXE_LINKER_FLAGS="$SAN" \
	-DBUILD_MAINUI=ON -DMAINUI_USE_STB=ON >"$cs.log" 2>&1 \
	&& cmake --build "$cs/build" --target client menu regamedll -j"$(nproc)" >>"$cs.log" 2>&1 ) \
	|| { grep -E "error" "$cs.log" | head -40; tail -n 20 "$cs.log"; exit 1; }
mkdir -p "$W/cstrike/cl_dlls" "$W/cstrike/dlls"
find "$cs/build" \( -name 'client*.so' -o -name 'menu*.so' \) -exec cp {} "$W/cstrike/cl_dlls/" \;
find "$cs/build" -name 'cs*.so' -path '*regamedll*' -exec cp {} "$W/cstrike/dlls/" \;
python3 - "$cs/3rdparty/cs16client-extras" "$W/cstrike/extras.pk3" <<'EOF'
import os, sys, zipfile
src, out = sys.argv[1], sys.argv[2]
keep = ("touch/", "touch_default/", "touch_presets/", "userconfig.d/", "touch.cfg")
banned = (".bsp", ".wav", ".mp3", ".mdl", ".spr", ".wad", ".db", ".pak")
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
    for d, dirs, files in os.walk(src):
        for f in files:
            path = os.path.join(d, f); name = os.path.relpath(path, src).replace(os.sep, "/")
            if name.startswith(keep) and not name.lower().endswith(banned):
                z.write(path, name)
EOF
ls "$W/cstrike/cl_dlls" "$W/cstrike/dlls"

# the data beside them (hard links: one copy on disk for both builds)
for g in "$RIG"/data/*/; do cp -al -n "$g" "$W/" 2>/dev/null || cp -a -n "$g" "$W/"; done
chown -R rig:rig "$RIG"
echo "rig ready: $W"
