#!/bin/bash
# Build-time fixes to cs16-client (Velaron/cs16-client and its submodules)
# for the iOS port, sourced by build_trilogy.sh and the Linux rig
# (scripts/ios/rig/build.sh). Each fails loudly if upstream moves.

# cl_dll/hud.cpp COM_FileBase: with no slash in the path (the game folder,
# "cstrike") the backward scan ends at -1 and reads in[-1], one byte before
# the engine's buffer (ASan: global-buffer-overflow at HUD_Init).
patch_cs_filebase() {
	local f="$1/cl_dll/hud.cpp"
	perl -0pi -e 's/\tif \( in\[start\] != \x27\/\x27 && in\[start\] != \x27\\\\\x27 \)\r?\n\t\tstart = 0;/\tif ( start < 0 || ( in[start] != \x27\/\x27 && in[start] != \x27\\\\\x27 ))\n\t\tstart = 0;/' "$f"
	grep -q 'if ( start < 0 || ( in\[start\]' "$f" || { echo "cs16-client: COM_FileBase patch didn't apply to $f"; return 1; }
}

# cl_dll/text_message.cpp StripEndNewlineFromString: an empty string (a
# TextMsg with an empty argument, sent on every connect) reads and may
# write str[-1], before the strdup'd block (ASan: heap-buffer-overflow).
patch_cs_stripnewline() {
	local f="$1/cl_dll/text_message.cpp"
	perl -0pi -e 's/(\tint s = strlen\( str \) - 1;\r?\n\tif \( )(str\[s\] == \x27\\n\x27 \|\| str\[s\] == \x27\\r\x27 \))/$1s >= 0 \&\& ( $2)/' "$f"
	grep -q "if ( s >= 0 && ( str\[s\]" "$f" || { echo "cs16-client: StripEndNewlineFromString patch didn't apply to $f"; return 1; }
}

# all of the above
patch_cs16_all() {
	patch_cs_filebase "$1" && patch_cs_stripnewline "$1"
}
