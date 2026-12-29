#!/bin/bash
# The iOS port's additions to hlsdk-portable's game code, applied at build
# time (as scripts/ios/patch_mainui.sh does for the menus) so the game
# branches build as upstream has them. Each fails loudly if upstream code moved.

# The cheat's ammo: while the engine's ios_cheat_ammo is on
# (engine/platform/ios/ios_cheats.c), every weapon the player has keeps a
# full magazine, so it never reloads, and full spare ammo (single player only). At the start of
# each frame's weapon think, before a weapon could start a reload.
patch_hlsdk_ammo() {
	local f="$1/dlls/player.cpp"
	perl -0pi -e 's/(\nvoid CBasePlayer::ItemPostFrame\(\s*(?:void)?\s*\)\r?\n\{\r?\n)/$1\tIOS_CheatAmmo( this );\n/' "$f"
	perl -0pi -e 's/(\nvoid CBasePlayer::ItemPostFrame\()/\n\/\/ the iOS port'"'"'s cheat ammo (xash3d-fwgs scripts\/ios\/patch_hlsdk.sh)\nstatic void IOS_CheatAmmo( CBasePlayer *pl )\n{\n\tstatic cvar_t *on;\n\n\tif( !on )\n\t\ton = CVAR_GET_POINTER( "ios_cheat_ammo" );\n\tif( !on || on->value <= 0.0f || gpGlobals->maxClients != 1 )\n\t\treturn;\n\n\tfor( int i = 0; i < MAX_ITEM_TYPES; i++ )\n\t{\n\t\tfor( CBasePlayerItem *it = pl->m_rgpPlayerItems[i]; it; it = it->m_pNext )\n\t\t{\n\t\t\tCBasePlayerWeapon *w = (CBasePlayerWeapon *)it->GetWeaponPtr();\n\t\t\tint a;\n\n\t\t\tif( !w )\n\t\t\t\tcontinue;\n\t\t\tif( w->iMaxClip() != WEAPON_NOCLIP && w->m_iClip < w->iMaxClip() )\n\t\t\t\tw->m_iClip = w->iMaxClip();\n\t\t\tif( w->pszAmmo1() && ( a = CBasePlayer::GetAmmoIndex( w->pszAmmo1() )) >= 0 && pl->m_rgAmmo[a] < w->iMaxAmmo1() )\n\t\t\t\tpl->m_rgAmmo[a] = w->iMaxAmmo1();\n\t\t\tif( w->pszAmmo2() && ( a = CBasePlayer::GetAmmoIndex( w->pszAmmo2() )) >= 0 && pl->m_rgAmmo[a] < w->iMaxAmmo2() )\n\t\t\t\tpl->m_rgAmmo[a] = w->iMaxAmmo2();\n\t\t}\n\t}\n}\n$1/' "$f"
	if [ "$(grep -c 'IOS_CheatAmmo' "$f")" -ne 2 ]; then
		echo "cheat ammo patch didn't apply to $f"
		return 1
	fi
}

# The voice icons' pixels leak at every level: CVoiceStatus::VidInit (each map
# load) deletes its nine VGUI bitmaps and loads them again, but VGUI's Bitmap
# has no destructor, so FreeVGUI's pixel buffer (_rgba in the VGUI headers,
# new[] in Bitmap::setSize) is never freed, and one icon is deleted through an
# Image pointer, the wrong type. Free the pixels, delete as BitmapTGA (what
# vgui_LoadTGA* made). Same file in every game's branch.
patch_hlsdk_voicebitmaps() {
	local f="$1/cl_dll/voice_status.cpp"
	perl -0pi -e 's/(\nvoid CVoiceStatus::FreeBitmaps\(\)\r?\n)/\n\/\/ the iOS port'"'"'s voice bitmap fix (xash3d-fwgs scripts\/ios\/patch_hlsdk.sh)\nstruct IOS_VoiceBitmap : public vgui::BitmapTGA\n{\n\tstatic void Free( vgui::Image *img )\n\t{\n\t\tvgui::BitmapTGA *b = static_cast<vgui::BitmapTGA *>( img );\n\n\t\tif( !b )\n\t\t\treturn;\n\t\tdelete[] static_cast<IOS_VoiceBitmap *>( b )->_rgba;\n\t\tdelete b;\n\t}\n};\n$1/' "$f"
	perl -0pi -e 's/(\nvoid CVoiceStatus::FreeBitmaps\(\)\r?\n\{.*?)(\n\t\/\/ Clear references)/my ($a, $b) = ($1, $2); $a =~ s#\tdelete (m_p\w+);#\tIOS_VoiceBitmap::Free( $1 );#g; "$a$b"/se' "$f"
	if [ "$(grep -c 'IOS_VoiceBitmap::Free( m_p' "$f")" -ne 9 ] || [ "$(grep -c 'IOS_VoiceBitmap' "$f")" -ne 11 ]; then
		echo "voice bitmap patch didn't apply to $f"
		return 1
	fi
}
