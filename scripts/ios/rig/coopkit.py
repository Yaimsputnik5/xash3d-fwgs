#!/usr/bin/env python3
# Draft fix for ios-coop (hlsdk-portable): keep each player's kit across
# changelevels and deaths, and free players stuck inside each other.
# Usage: coopkit.py <hlsdk-ios-coop checkout>
import sys, os

root = sys.argv[1]

def sub(path, old, new, count=1):
    p = os.path.join(root, path)
    s = open(p).read()
    if s.count(old) != count:
        sys.exit("coopkit: %s: expected %d of %r, found %d" % (path, count, old[:60], s.count(old)))
    open(p, 'w').write(s.replace(old, new))

HELPERS = r'''
//=========================================================
// co-op: the engine starts every map afresh when there is more than one
// player slot (no smooth transition, sv_game.c), and a player who dies
// respawns with nothing. So the game keeps each player's kit itself: what
// they carry when a level change takes everyone along, and what they had
// when they died, given back when they next spawn on that map.
//=========================================================
typedef struct
{
	char	map[32];		// the map the kit is for
	BOOL	keepHealth;	// level change: health and armour too
	float	health, armor;
	int	suit, longjump;
	int	ammo[MAX_AMMO_SLOTS];
	int	count;
	char	items[MAX_WEAPONS][32];
	int	clip[MAX_WEAPONS];
	char	active[32];
} coopkit_t;

static coopkit_t g_CoopKit[33];

static void CoopTakeKit( CBasePlayer *pl, coopkit_t *k )
{
	memset( k, 0, sizeof( *k ));
	k->health = pl->pev->health;
	k->armor = pl->pev->armorvalue;
	k->suit = FBitSet( pl->pev->weapons, 1 << WEAPON_SUIT ) ? 1 : 0;
	k->longjump = pl->m_fLongJump;
	memcpy( k->ammo, pl->m_rgAmmo, sizeof( k->ammo ));
	if( pl->m_pActiveItem )
		strncpy( k->active, STRING( pl->m_pActiveItem->pev->classname ), sizeof( k->active ) - 1 );

	for( int i = 0; i < MAX_ITEM_TYPES; i++ )
	{
		for( CBasePlayerItem *it = pl->m_rgpPlayerItems[i]; it && k->count < MAX_WEAPONS; it = it->m_pNext )
		{
			CBasePlayerWeapon *w = (CBasePlayerWeapon *)it->GetWeaponPtr();

			strncpy( k->items[k->count], STRING( it->pev->classname ), sizeof( k->items[0] ) - 1 );
			k->clip[k->count] = w ? w->m_iClip : -1;
			k->count++;
		}
	}
}

void CoopSaveKit( CBasePlayer *pl, const char *map, BOOL keepHealth )
{
	int idx = pl->entindex();

	if( !UTIL_IsCoop() || idx < 1 || idx > 32 )
		return;
	CoopTakeKit( pl, &g_CoopKit[idx] );
	strncpy( g_CoopKit[idx].map, map, sizeof( g_CoopKit[idx].map ) - 1 );
	g_CoopKit[idx].keepHealth = keepHealth;
}

void CoopForgetKit( int idx )
{
	if( idx >= 1 && idx <= 32 )
		memset( &g_CoopKit[idx], 0, sizeof( g_CoopKit[idx] ));
}

void CoopGiveKit( CBasePlayer *pl )
{
	int idx = pl->entindex();
	coopkit_t mate, *k = NULL;

	if( !UTIL_IsCoop() || idx < 1 || idx > 32 )
		return;

	if( g_CoopKit[idx].map[0] && !strcmp( g_CoopKit[idx].map, STRING( gpGlobals->mapname )))
		k = &g_CoopKit[idx];
	else
	{
		// joining part way: what a living teammate carries, at full ammo for the weapons only
		for( int i = 1; i <= gpGlobals->maxClients && !k; i++ )
		{
			CBasePlayer *p = (CBasePlayer *)UTIL_PlayerByIndex( i );

			if( !p || p == pl || !p->IsPlayer() || !p->IsAlive() || !FBitSet( p->pev->weapons, 1 << WEAPON_SUIT ))
				continue;
			CoopTakeKit( p, &mate );
			mate.keepHealth = FALSE;
			memset( mate.ammo, 0, sizeof( mate.ammo ));
			for( int j = 0; j < mate.count; j++ )
				mate.clip[j] = -2; // keep the weapon's own
			k = &mate;
		}
	}
	if( !k )
		return;

	if( k->suit )
		SetBits( pl->pev->weapons, 1 << WEAPON_SUIT );
	if( k->longjump )
	{
		pl->m_fLongJump = TRUE;
		g_engfuncs.pfnSetPhysicsKeyValue( pl->edict(), "slj", "1" );
	}
	if( k->keepHealth )
	{
		pl->pev->health = ( k->health > 1.0f ? k->health : 1.0f );
		pl->pev->armorvalue = k->armor;
	}

	// GiveNamedItem keeps the pointer as the weapon's classname (MAKE_STRING):
	// hand it the engine's copy, not this kit's buffer
	for( int j = 0; j < k->count; j++ )
		pl->GiveNamedItem( STRING( ALLOC_STRING( k->items[j] )));

	if( k != &mate )
		memcpy( pl->m_rgAmmo, k->ammo, sizeof( pl->m_rgAmmo ));

	for( int i = 0; i < MAX_ITEM_TYPES; i++ )
	{
		for( CBasePlayerItem *it = pl->m_rgpPlayerItems[i]; it; it = it->m_pNext )
		{
			CBasePlayerWeapon *w = (CBasePlayerWeapon *)it->GetWeaponPtr();

			for( int j = 0; w && j < k->count; j++ )
			{
				if( k->clip[j] >= 0 && !strcmp( k->items[j], STRING( it->pev->classname )))
					w->m_iClip = k->clip[j];
			}
		}
	}

	if( k->active[0] )
		pl->SelectItem( k->active );

	if( k == &g_CoopKit[idx] )
		g_CoopKit[idx].map[0] = 0; // used
}

// co-op: nothing there to hurt, carry off or drown a player put at vecSpot
BOOL CoopSpotSafe( const Vector &vecSpot )
{
	static const char *s_szAvoid[] = { "trigger_hurt", "trigger_changelevel", "trigger_teleport" };
	int c = UTIL_PointContents( vecSpot - Vector( 0, 0, 34 ));

	if( c == CONTENTS_WATER || c == CONTENTS_SLIME || c == CONTENTS_LAVA || c == CONTENTS_SOLID )
		return FALSE;

	for( int i = 0; i < (int)ARRAYSIZE( s_szAvoid ); i++ )
	{
		for( edict_t *pent = FIND_ENTITY_BY_CLASSNAME( NULL, s_szAvoid[i] ); !FNullEnt( pent ); pent = FIND_ENTITY_BY_CLASSNAME( pent, s_szAvoid[i] ))
		{
			if( pent->v.solid == SOLID_NOT )
				continue; // switched off
			if( vecSpot.x + 16 > pent->v.absmin.x && vecSpot.x - 16 < pent->v.absmax.x
			 && vecSpot.y + 16 > pent->v.absmin.y && vecSpot.y - 16 < pent->v.absmax.y
			 && vecSpot.z + 36 > pent->v.absmin.z && vecSpot.z - 36 < pent->v.absmax.z )
				return FALSE;
		}
	}
	return TRUE;
}

// co-op: a free, safe spot to stand at or around vecCenter, dropped onto the
// floor up to flDrop below
BOOL CoopFreeSpotAt( const Vector &vecCenter, CBaseEntity *pIgnore, float flDrop, Vector &vecOut )
{
	static const float flDist[] = { 0.0f, 36.0f, 64.0f, 96.0f, 128.0f, 192.0f };
	TraceResult tr;

	for( int j = 7; j < 48; j++ )
	{
		float flAngle = ( j % 8 ) * 45.0f;
		Vector vecSpot = vecCenter + Vector( cos( flAngle * M_PI / 180.0f ), sin( flAngle * M_PI / 180.0f ), 0 ) * flDist[j / 8];

		UTIL_TraceHull( vecSpot, vecSpot, dont_ignore_monsters, human_hull, pIgnore->edict(), &tr );
		if( tr.fStartSolid || tr.fAllSolid )
			continue;
		UTIL_TraceHull( vecSpot, vecSpot - Vector( 0, 0, flDrop ), dont_ignore_monsters, human_hull, pIgnore->edict(), &tr );
		if( tr.fStartSolid || tr.flFraction >= 1.0f )
			continue; // no floor
		vecSpot = tr.vecEndPos;
		if( !CoopSpotSafe( vecSpot ))
			continue;
		vecOut = vecSpot;
		return TRUE;
	}
	return FALSE;
}

// the landmark of the level change that brought everyone here
static char g_szCoopLandmark[32];

void CoopSetLandmark( const char *landmark )
{
	strncpy( g_szCoopLandmark, landmark ? landmark : "", sizeof( g_szCoopLandmark ) - 1 );
}

// a map with no start spot, entered only by a transition in single player
// (c1a4e): by the landmark that brought them, or any
static BOOL CoopSpotByLandmark( CBasePlayer *pl, Vector &vecOut )
{
	edict_t *pent = NULL;

	if( g_szCoopLandmark[0] )
	{
		for( pent = FIND_ENTITY_BY_TARGETNAME( NULL, g_szCoopLandmark ); !FNullEnt( pent ); pent = FIND_ENTITY_BY_TARGETNAME( pent, g_szCoopLandmark ))
			if( FClassnameIs( pent, "info_landmark" ))
				break;
	}
	if( FNullEnt( pent ))
		pent = FIND_ENTITY_BY_CLASSNAME( NULL, "info_landmark" );
	if( FNullEnt( pent ))
		return FALSE;
	return CoopFreeSpotAt( pent->v.origin, pl, 1024.0f, vecOut );
}

// a free spot next to pMate for pPlayer, in line of sight of where pMate stands
BOOL CoopSpotNear( CBaseEntity *pMate, CBaseEntity *pPlayer, Vector &vecOut )
{
	int solid = pPlayer->pev->solid;
	BOOL found = FALSE;

	// out of the way of the traces while looking (it may stand inside pMate)
	pPlayer->pev->solid = SOLID_NOT;
	UTIL_SetOrigin( pPlayer->pev, pPlayer->pev->origin );

	// 64 units away; just clear of them (36), or further out, where crowded
	static const float flDist[] = { 64.0f, 36.0f, 96.0f, 128.0f };

	for( int j = 0; j < 32 && !found; j++ )
	{
		float flAngle = pMate->pev->angles.y + 180.0f + ( j % 8 ) * 45.0f;
		Vector vecSpot = pMate->pev->origin + Vector( cos( flAngle * M_PI / 180.0f ), sin( flAngle * M_PI / 180.0f ), 0 ) * flDist[j / 8];
		TraceResult tr;

		UTIL_TraceHull( pMate->pev->origin, vecSpot, dont_ignore_monsters, human_hull, pMate->edict(), &tr );
		if( tr.fStartSolid || tr.fAllSolid || tr.flFraction < 1.0f )
			continue;

		UTIL_TraceHull( vecSpot, vecSpot, dont_ignore_monsters, human_hull, pPlayer->edict(), &tr );
		if( tr.fStartSolid || tr.fAllSolid )
			continue;

		// a floor under it, and nothing there to hurt them
		UTIL_TraceHull( vecSpot, vecSpot - Vector( 0, 0, 72 ), dont_ignore_monsters, human_hull, pPlayer->edict(), &tr );
		if( tr.flFraction >= 1.0f || !CoopSpotSafe( vecSpot ))
			continue;

		vecOut = vecSpot;
		found = TRUE;
	}

	pPlayer->pev->solid = solid;
	UTIL_SetOrigin( pPlayer->pev, pPlayer->pev->origin );
	return found;
}
'''

# 1. helpers, and the spawn spot search uses them
sub('dlls/gamerules.cpp', '''//=========================================================
//=========================================================
edict_t *CGameRules::GetPlayerSpawnSpot( CBasePlayer *pPlayer )''', HELPERS + '''
//=========================================================
//=========================================================
edict_t *CGameRules::GetPlayerSpawnSpot( CBasePlayer *pPlayer )''')

p = os.path.join(root, 'dlls/gamerules.cpp'); s = open(p).read()
a = s.index('			// a free spot around them, in line of sight of where they stand')
b = s.index('				return pentSpawnSpot;\n			}\n		}\n	}\n\n	return pentSpawnSpot;', a)
b = s.index('			}\n', b + len('				return pentSpawnSpot;\n')) + len('			}\n')
s = s[:a] + '''			Vector vecSpot;

			if( CoopSpotNear( pMate, pPlayer, vecSpot ))
			{
				pPlayer->pev->origin = vecSpot;
				pPlayer->pev->angles = pMate->pev->angles;
				pPlayer->pev->angles.x = 0;
				return pentSpawnSpot;
			}
''' + s[b:]
old = '''	}

	return pentSpawnSpot;
}'''
if s.count(old) != 1:
	sys.exit("coopkit: GetPlayerSpawnSpot's end not found")
s = s.replace(old, '''	}

	// co-op, a map with no start spot (EntSelectSpawnPoint gave the world)
	// and no teammate up yet
	if( UTIL_IsCoop() && pentSpawnSpot == INDEXENT( 0 ))
	{
		Vector vecSpot;

		if( CoopSpotByLandmark( pPlayer, vecSpot ))
			pPlayer->pev->origin = vecSpot;
	}
	else if( UTIL_IsCoop() )
	{
		// a start spot meant for where the train is in single player (c2a2c,
		// c2a2f: over a live rail when the train isn't there): somewhere safe
		// near it
		Vector vecFloor = pPlayer->pev->origin, vecSpot;
		TraceResult tr;

		UTIL_TraceHull( vecFloor, vecFloor - Vector( 0, 0, 1024 ), dont_ignore_monsters, human_hull, pPlayer->edict(), &tr );
		if( !tr.fStartSolid && tr.flFraction < 1.0f )
			vecFloor = tr.vecEndPos;
		if( !CoopSpotSafe( vecFloor ) && CoopFreeSpotAt( vecFloor, pPlayer, 256.0f, vecSpot ))
			pPlayer->pev->origin = vecSpot;
	}

	return pentSpawnSpot;
}''')
open(p, 'w').write(s)

sub('dlls/gamerules.h', 'extern DLL_GLOBAL CGameRules *g_pGameRules;', '''extern DLL_GLOBAL CGameRules *g_pGameRules;

// co-op (gamerules.cpp)
void CoopSaveKit( CBasePlayer *pl, const char *map, BOOL keepHealth );
void CoopForgetKit( int idx );
void CoopGiveKit( CBasePlayer *pl );
BOOL CoopSpotNear( CBaseEntity *pMate, CBaseEntity *pPlayer, Vector &vecOut );
BOOL CoopSpotSafe( const Vector &vecSpot );
BOOL CoopFreeSpotAt( const Vector &vecCenter, CBaseEntity *pIgnore, float flDrop, Vector &vecOut );
void CoopSetLandmark( const char *landmark );''')

# 2. death: keep the kit; spawn: give it back; leaving: forget it
sub('dlls/singleplay_gamerules.cpp', '''void CHalfLifeRules::PlayerKilled( CBasePlayer *pVictim, entvars_t *pKiller, entvars_t *pInflictor )
{
}''', '''void CHalfLifeRules::PlayerKilled( CBasePlayer *pVictim, entvars_t *pKiller, entvars_t *pInflictor )
{
	CoopSaveKit( pVictim, STRING( gpGlobals->mapname ), FALSE );
}''')
sub('dlls/singleplay_gamerules.cpp', '''void CHalfLifeRules::PlayerSpawn( CBasePlayer *pPlayer )
{
}''', '''void CHalfLifeRules::PlayerSpawn( CBasePlayer *pPlayer )
{
	CoopGiveKit( pPlayer );
}''')
sub('dlls/singleplay_gamerules.cpp', '''void CHalfLifeRules::ClientDisconnected( edict_t *pClient )
{
}''', '''void CHalfLifeRules::ClientDisconnected( edict_t *pClient )
{
	CoopForgetKit( ENTINDEX( pClient ));
}''')

# 3. level change: everyone's kit goes along
sub('dlls/triggers.cpp', '''	SET_VIEW(pPlayer->edict(), pPlayer->edict());
	//ALERT( at_console, "Level touches %d levels\\n", ChangeList( levels, 16 ) );''', '''	SET_VIEW(pPlayer->edict(), pPlayer->edict());
	if( UTIL_IsCoop() )
	{
		CoopSetLandmark( st_szNextSpot );
		for( int i = 1; i <= gpGlobals->maxClients; i++ )
		{
			CBasePlayer *pClient = (CBasePlayer *)UTIL_PlayerByIndex( i );

			if( pClient && pClient->IsPlayer() && pClient->IsAlive() )
				CoopSaveKit( pClient, st_szNextMap, TRUE );
		}
	}
	//ALERT( at_console, "Level touches %d levels\\n", ChangeList( levels, 16 ) );''')

# 4. stuck: two players inside each other (both teleported to one spot, a
# spawn spot both used) or a player inside the map (a map's start spot meant
# only for loading it from the console, as c1a2d's inside a crate): step aside
sub('dlls/player.cpp', '''void CBasePlayer::PreThink( void )
{''', '''// co-op: a free spot near where pl stands, with a floor under it
static BOOL CoopFreeSpot( CBasePlayer *pl, Vector &vecOut )
{
	return CoopFreeSpotAt( pl->pev->origin, pl, 72.0f, vecOut );
}

// co-op: a player stuck for a second, inside another player or the map,
// steps aside, as they could not move otherwise
static void CoopUnstick( CBasePlayer *pl )
{
	static float s_flNext[33], s_flStuck[33];
	int idx = pl->entindex();
	TraceResult tr;
	Vector vecSpot;

	if( !UTIL_IsCoop() || idx < 1 || idx > 32 || !pl->IsAlive() || pl->pev->solid == SOLID_NOT || pl->pev->movetype == MOVETYPE_NOCLIP )
		return;
	if( s_flNext[idx] > gpGlobals->time + 1.0f )
		s_flNext[idx] = s_flStuck[idx] = 0; // a new map
	if( s_flNext[idx] > gpGlobals->time )
		return;
	s_flNext[idx] = gpGlobals->time + 0.25f;

	UTIL_TraceHull( pl->pev->origin, pl->pev->origin, dont_ignore_monsters,
		FBitSet( pl->pev->flags, FL_DUCKING ) ? head_hull : human_hull, pl->edict(), &tr );
	if( !tr.fStartSolid )
	{
		s_flStuck[idx] = 0;
		return;
	}

	// inside another player: the later one moves, at once
	if( !FNullEnt( tr.pHit ) && FBitSet( tr.pHit->v.flags, FL_CLIENT ))
	{
		if( ENTINDEX( tr.pHit ) > idx )
			return;
		if( CoopSpotNear( CBaseEntity::Instance( tr.pHit ), pl, vecSpot ) || CoopFreeSpot( pl, vecSpot ))
		{
			ALERT( at_console, "co-op: %s was inside %s, moved\\n", STRING( pl->pev->netname ), STRING( tr.pHit->v.netname ));
			UTIL_SetOrigin( pl->pev, vecSpot );
		}
		return;
	}

	// inside the map or a brush entity: after a second of it
	if( !s_flStuck[idx] )
	{
		s_flStuck[idx] = gpGlobals->time;
		return;
	}
	if( gpGlobals->time - s_flStuck[idx] < 1.0f )
		return;
	s_flStuck[idx] = 0;
	if( CoopFreeSpot( pl, vecSpot ))
	{
		ALERT( at_console, "co-op: %s was stuck in %s, moved\\n", STRING( pl->pev->netname ), FNullEnt( tr.pHit ) ? "the map" : STRING( tr.pHit->v.classname ));
		UTIL_SetOrigin( pl->pev, vecSpot );
	}
}

void CBasePlayer::PreThink( void )
{
	CoopUnstick( this );''')
print("coopkit: applied")
