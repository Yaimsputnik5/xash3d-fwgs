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

# A leak on every HUD init (every map load and save load): VGUI1's Bitmap has
# no destructor (its ABI, which freevgui keeps: CHECK_STRUCT_SIZE), so
# CVoiceStatus::FreeBitmaps' deletes left each image's pixels, the new[] of
# Bitmap::setSize: 9 images, ~16 KB a load on the rig (ASan: 1845 objects,
# 3.2 MB over one play-through of Half-Life's second half). Free them first, and
# delete the speaker icon, held as an Image, as the BitmapTGA it is.
patch_hlsdk_voice_bitmaps() {
	local f="$1/cl_dll/voice_status.cpp"
	[ -f "$f" ] || return 0 # a tree without the client
	IOS_HELPER='
// the iOS port (xash3d-fwgs scripts/ios/patch_hlsdk.sh): VGUI1'"'"'s Bitmap has no
// destructor, so a delete left the pixels Bitmap::setSize allocated
struct IOS_BitmapPixels : public vgui::Bitmap
{
	static void Free( vgui::Bitmap *b )
	{
		unsigned char *vgui::Bitmap::*pixels = &IOS_BitmapPixels::_rgba;
		delete[] ( b->*pixels );
		b->*pixels = NULL;
	}
};

static void IOS_FreeBitmap( vgui::BitmapTGA *&b )
{
	if( b )
		IOS_BitmapPixels::Free( b );
	delete b;
	b = NULL;
}

// held as an Image, loaded as a BitmapTGA (vgui_LoadTGANoInvertAlpha)
static void IOS_FreeBitmap( vgui::Image *&i )
{
	vgui::BitmapTGA *b = static_cast<vgui::BitmapTGA *>( i );
	IOS_FreeBitmap( b );
	i = NULL;
}
' perl -0pi -e 's{(\nvoid CVoiceStatus::FreeBitmaps\(\s*(?:void)?\s*\)\r?\n\{)(.*?)(\r?\n\})}{my ($h, $b, $t) = ($1, $2, $3); $b =~ s/\bdelete (m_p\w+);/IOS_FreeBitmap( $1 );/g; "\n$ENV{IOS_HELPER}$h$b$t"}se' "$f"
	if [ "$(grep -c 'IOS_FreeBitmap( m_p' "$f")" -ne 9 ] || [ "$(grep -c 'struct IOS_BitmapPixels' "$f")" -ne 1 ]; then
		echo "voice bitmaps patch didn't apply to $f"
		return 1
	fi
}
