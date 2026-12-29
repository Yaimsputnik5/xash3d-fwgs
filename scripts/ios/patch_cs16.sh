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

# cl_dll/entity.cpp HUD_TempEntUpdate: vEndPos is declared inside the
# FTENT_BODYTRACE block but traced to after it, out of scope (ASan:
# stack-use-after-scope in a match with bots; optimised code may trace to
# whatever reused the slot). Declared with p_vEndPos instead.
patch_cs_tentendpos() {
	local f="$1/cl_dll/entity.cpp"
	perl -0pi -e 's/(\t+)(Vector \*p_vEndPos;)(\r?\n)/$1$2$3$1Vector vVel, vEndPos;$3/; s/\r?\n\t+Vector vVel, vEndPos;(\r?\n\r?\n\t+VectorCopy\( pTemp->entity\.baseline\.velocity, vVel \);)/$1/' "$f"
	[ "$(grep -c 'Vector vVel, vEndPos;' "$f")" = 1 ] && grep -B1 'Vector vVel, vEndPos;' "$f" | grep -q 'Vector \*p_vEndPos;' \
		|| { echo "cs16-client: HUD_TempEntUpdate vEndPos patch didn't apply to $f"; return 1; }
}

# cl_dll/particleman/CFrustum.cpp: GL_PROJECTION_MATRIX defined as 0x0BA1
# (GL_NORMALIZE; it is 0x0BA7) where no GL header is included, as on iOS:
# GetMatrix fails (GL_INVALID_ENUM every frame) and the particle manager
# culls its particles (smoke, rain, snow) against an uninitialised matrix.
patch_cs_projmatrix() {
	local f="$1/cl_dll/particleman/CFrustum.cpp"
	perl -pi -e 's/^#define GL_PROJECTION_MATRIX 0x0BA1\b/#define GL_PROJECTION_MATRIX 0x0BA7/' "$f"
	grep -q '^#define GL_PROJECTION_MATRIX 0x0BA7' "$f" || { echo "cs16-client: GL_PROJECTION_MATRIX patch didn't apply to $f"; return 1; }
}

# all of the above
patch_cs16_all() {
	patch_cs_filebase "$1" && patch_cs_stripnewline "$1" && patch_cs_tentendpos "$1" && patch_cs_projmatrix "$1"
}
