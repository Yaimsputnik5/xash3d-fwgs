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
# build.sh hands RIGDIR to rig at the end: let root use its checkouts again
git config --global --get-all safe.directory | grep -qx "\*" || git config --global --add safe.directory "*"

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
	extra=""; [ -n "$lib" ] && extra="-DSERVER_LIBRARY_NAME=$lib -DBUILD_CLIENT=OFF"
	rm -rf "$hs/build" "$hs/stage"
	( cmake -S "$hs" -B "$hs/build" -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS_DEBUG="$CFL" -DCMAKE_CXX_FLAGS_DEBUG="$CFL" \
		-D64BIT=ON -DCMAKE_SHARED_LINKER_FLAGS="$SAN" -DCMAKE_EXE_LINKER_FLAGS="$SAN" -DCMAKE_INSTALL_PREFIX="$hs/stage" -DGAMEDIR="$dir" $extra >"$hs.log" 2>&1 \
		&& cmake --build "$hs/build" --target install -j"$(nproc)" >>"$hs.log" 2>&1 ) || { tail -n 30 "$hs.log"; exit 1; }
	cp -a "$hs/stage/$dir/." "$W/$dir/"
done

# Counter-Strike: cs16-client's client and menus and its ReGameDLL_CS
# server (the game's own bots), with the iOS build's patches
# (scripts/ios/patch_cs16.sh), in cstrike; extras.pk3 only the parts the IPA
# ships. CS16=0 skips it.
if [ "${CS16:-1}" = 1 ]; then
	. "$SRC/scripts/ios/patch_mainui.sh"; . "$SRC/scripts/ios/patch_cs16.sh"
	cs="$B/cs16-client"
	[ -d "$cs" ] || git clone -q --recursive --depth 1 --shallow-submodules ${CS16_REV:+-b "$CS16_REV"} https://github.com/Velaron/cs16-client "$cs"
	git -C "$cs" checkout -q -- . ; git -C "$cs" submodule foreach -q --recursive 'git checkout -q -- .'
	git -C "$cs" log -1 --format='cs16-client %h %s'
	patch_cs16_source "$cs"
	SAN=""; BT=Release; [ "$KIND" = asan ] && { SAN="-fsanitize=address -fsanitize-recover=address -fno-omit-frame-pointer"; BT=RelWithDebInfo; }
	cmake -S "$cs" -B "$cs/build" -DCMAKE_BUILD_TYPE=$BT -DBUILD_MAINUI=ON -DMAINUI_USE_STB=ON \
		-DCMAKE_C_FLAGS="$SAN" -DCMAKE_CXX_FLAGS="$SAN" -DCMAKE_SHARED_LINKER_FLAGS="$SAN" >"$cs.cmake.log" 2>&1 || { tail -n 30 "$cs.cmake.log"; exit 1; }
	cmake --build "$cs/build" --target client menu regamedll -j"$(nproc)" >"$cs.log" 2>&1 || { grep -E "error" "$cs.log" | head -40; exit 1; }
	mkdir -p "$W/cstrike/cl_dlls" "$W/cstrike/dlls"
	find "$cs/build" -name 'client*.so' -exec install -m755 {} "$W/cstrike/cl_dlls/" \;
	find "$cs/build" -name 'menu*.so' -exec install -m755 {} "$W/cstrike/cl_dlls/" \;
	find "$cs/build" -name 'cs*.so' -path '*regamedll*' -exec install -m755 {} "$W/cstrike/dlls/" \;
	pack_cs16_extras "$cs" "$W/cstrike/extras.pk3"
	ls -l "$W"/cstrike/cl_dlls "$W"/cstrike/dlls
fi

# the data beside them (hard links: one copy on disk for both builds)
for g in "$RIG"/data/*/; do cp -al -n "$g" "$W/" 2>/dev/null || cp -a -n "$g" "$W/"; done
chown -R rig:rig "$RIG"
echo "rig ready: $W"
