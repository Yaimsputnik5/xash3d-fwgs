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

# The voice icons: CVoiceStatus::VidInit (every map load) frees and reloads
# ten VGUI bitmaps, but VGUI's Bitmap has no destructor that frees its
# pixels (_rgba), and the speaker icon, held as an Image (no virtual
# destructor), was deleted as one (ASan: new-delete-type-mismatch): about
# 14 KB lost a map load. Free the pixels, delete each as the BitmapTGA it is.
patch_hlsdk_voice() {
	local f="$1/cl_dll/voice_status.cpp"
	perl -0pi -e 's/(\nvoid CVoiceStatus::FreeBitmaps\(\)\r?\n\{)(.*?)(\n[^\n]*Clear references)/my ($h, $b, $t) = ($1, $2, $3); $b =~ s{delete (m_p\w+);}{"IOS_FreeBitmap( " . ( $1 eq "m_pSpeakerLabelIcon" ? "(vgui::BitmapTGA *)" : "" ) . "$1 );"}ge; "\n\/\/ the iOS port'"'"'s (xash3d-fwgs scripts\/ios\/patch_hlsdk.sh): reaches Bitmap'"'"'s pixels\nstruct IOS_VoiceBitmap : public vgui::BitmapTGA\n{\n\tstatic void Free( vgui::BitmapTGA *b )\n\t{\n\t\tdelete[] static_cast<IOS_VoiceBitmap *>( b )->_rgba;\n\t\tdelete b;\n\t}\n};\n\nstatic void IOS_FreeBitmap( vgui::BitmapTGA *b )\n{\n\tif( b )\n\t\tIOS_VoiceBitmap::Free( b );\n}\n$h$b$t"/se' "$f"
	if [ "$(grep -c 'IOS_FreeBitmap( ' "$f")" -ne 10 ] || grep -q 'delete m_pSpeakerLabelIcon' "$f"; then
		echo "voice bitmaps patch didn't apply to $f"
		return 1
	fi
}
