#!/bin/bash
# The iOS build's changes to cs16-client's source (its ReGameDLL_CS server
# and its copy of the menus), applied at build time so cs16-client stays as
# upstream has it. Used by build_trilogy.sh and by the Linux test rig
# (scripts/ios/rig/build.sh), so both play the same code. Each patch fails
# loudly if upstream code moved. Needs patch_mainui.sh sourced first.

patch_cs16_source() {
	local cssrc=$1
	# The CS server opens the engine's filesystem_stdio itself, from the
	# current directory, which on iOS is Documents, not the app: without it
	# bot chatter loading reads a NULL filesystem (Training crashed). Also try
	# the app's own folder, where the engine loaded it from.
	local csmod="$cssrc/3rdparty/ReGameDLL_CS/regamedll/public/interface.cpp"
	perl -0pi -e 's|(_snprintf\(str, sizeof\(str\), "%s\.dylib", szAbsoluteModuleName\);\r?\n\t\thDLL = dlopen\(str, RTLD_NOW\);\r?\n)|$1\t\tif (!hDLL)\n\t\t{\n\t\t\t_snprintf(str, sizeof(str), "\@executable_path/%s", pModuleName);\n\t\t\thDLL = dlopen(str, RTLD_NOW);\n\t\t}\n|' "$csmod"
	grep -q '@executable_path/%s' "$csmod" || { echo "cs16-client: filesystem path patch didn't apply"; return 1; }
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
	patch_menu_buttons "$cssrc/3rdparty/mainui_cpp" || return 1
	patch_menu_text "$cssrc/3rdparty/mainui_cpp" || return 1
	patch_cs_play_first "$cssrc/3rdparty/mainui_cpp" || return 1
}

# Only these parts of cs16-client's 3rdparty/cs16client-extras go out, never
# the rest (it carries Valve's and YaPB's files): an extras.pk3 of its own
# touch layouts, icons and settings.
pack_cs16_extras() {
	python3 - "$1/3rdparty/cs16client-extras" "$2" <<'PY'
import os, sys, zipfile
src, out = sys.argv[1], sys.argv[2]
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
print(f"cstrike/extras.pk3: {n} files of cs16-client's own")
sys.exit(0 if n else 1)
PY
}
