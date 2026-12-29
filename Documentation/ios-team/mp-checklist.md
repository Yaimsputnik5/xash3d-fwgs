# mp checklist: Counter-Strike, Multiplayer Modes, Half-Life Co-op

Linux rig only (Xvfb, Mesa, GL2 shim -nobufstor, ASan game libraries).
"phone" in a row = still needs a phone (or a second phone) to call it done.
Bug ids: see mp-notes.md.

## Counter-Strike 1.6 (cstrike, -dll @cs, 10-12 bots, our own BotProfile.db: MP-3)

Lap 1, two rounds per map (round start/end, kills, objectives from the server log).

| map | checked | result | bugs |
|---|---|---|---|
| de_dust2 | load, rounds, plant, defuse start, both sides win | ok | MP-1 MP-2 MP-5 MP-6 MP-9 |
| as_oilrig | load, rounds, bots, VIP | ok (VIP killed) | |
| cs_747 | load, rounds, hostages | ok (2 rescued) | MP-6 before -nobufstor |
| cs_assault | load, rounds, hostages | ok (touched) | |
| cs_backalley | load, rounds, hostages | ok (3 rescued) | |
| cs_estate | load, rounds, hostages | ok (touched) | |
| cs_havana | load, rounds, hostages | ok (3 rescued) | |
| cs_italy | load, rounds | ok | |
| cs_militia | load, rounds, hostages | ok (touched) | |
| cs_office | load, rounds, hostages | ok (touched) | |
| cs_siege | load, rounds | ok | |
| de_airstrip | load, rounds | ok | |
| de_aztec | load, rounds | ok | |
| de_cbble | load, rounds, plant | ok; map's own missing decal | map data |
| de_chateau | load, rounds, plant, explode | ok | |
| cs_747..de_vertigo, all 25 | lap 1: 20 ok, 4 slow (nav generation under ASan, not bugs), de_cbble map decal | ok | map data |
| Training (tr_1..3) | not in the owner's data | NOT TESTED | |
| buy menu, iOS menu patches | | NOT YET | phone for touch |
| memory, 8 maps x 3 laps (plain) | rounds played each lap | before: RSS 526.9 / 532.0 / 535.2 MB, pools +0.12 / +0.18 MB a lap (decals); after MP-15: pools 135.24 / 135.23 / 135.30, RSS 524.7 / 531.3 / 533.5 | MP-15 |
| ASan leaks per map change | 6 maps with bots, hostages | ~15 KB a change before; 3.9 KB one-time after | MP-16 |

## Multiplayer Modes (ag, -dll @ag, host + second client on the rig)

| mode | checked | result | bugs |
|---|---|---|---|
| ffa | rules, frags, scoreboard | ok | MP-8 |
| tdm | blue/red teams, team frags | ok | |
| arena | rounds, the dead wait for round end | ok | |
| lms | rounds, last standing | ok | |
| insta | gauss only, kill credit | ok after fix | MP-7 MP-10 |
| gun | Glock -> 357 -> MP5 per kill, kept over own death | ok | MP-7 |
| grav | sv_gravity 200 | ok | MP-7 |
| crow | crowbar only | ok after fix | MP-7 MP-10 |
| snarks | crowbar + snarks | ok after fix | MP-10 |
| rpg | crowbar + rpg | ok after fix | MP-7 MP-10 |
| ctf | gametype ctf, teamplay | ok (rules; flag capture not driven) | |
| dom | gametype dom | NO agdom maps in the data | |
| maps: 17 DM in mm_ffa, 10 agctf in mm_ctf | each loads, map change | ok; pools 70-90 MB, RSS flat | map data noise |
| lms, ctf names on the HUD | plain build (fortify) | client aborted 2/2; fixed 3/3 | MP-14 |
| memory, 12 modes x 3 laps (plain) | mode changes | RSS 291.7 MB flat; pools 86.10 / 86.15 / 86.20 | MP-15 |
| two phones on Wi-Fi | | phone | MP-8 |

## Half-Life Co-op (valve, -dll @hlcoop, coop 1, maxplayers 4, host + client)

| map / check | checked | result | bugs |
|---|---|---|---|
| c1a0 | coop 1, deathmatch 0, death, respawn | ok | |
| c1a1 -> c1a1a | real trigger, both carried | ok, 64 apart | |
| respawn beside teammate | c1a1, c1a0c | ok (64 units, free spot) | |
| c1a0 .. c1a0e chain | 5 transitions | ok | |
| c1a0b -> c1a0c | both arrive | STUCK inside each other; fixed in draft | MP-12 |
| kit over level change / death | c1a0e <-> c1a0c | LOST; fixed in draft (3/3) | MP-11 |
| late joiner | c1a0e | gets teammate's weapons (draft) | MP-11 |
| every trigger_changelevel, all 96 valve maps (two.py coopall) | 222 transitions, 2 players, ASan | 210 ok; 7 triggers the rig can't fire (TIMEOUT); 5 bad, 3 fixed in the draft | MP-11..13 |
| c1a2 -> c1a2d | start spot inside a crate | stuck; fixed (draft) | MP-13 |
| c2a2b2 -> c2a2a | player 2 on the live rail | died; fixed (draft) | MP-13 |
| c1a4d -> c1a4e | no info_player_start | fell through the void; fixed (draft) | MP-13 |
| c2a2g -> c2a2f, c2a2d -> c2a2c | start spot where the train is | host died; c2a2f fixed, c2a2c still hurt by the train | MP-13 |
| c0a0 tram ride, On A Rail | train not carried across | NOT FIXED: needs engine smooth transitions in co-op | MP-13 |
| memory, 18 chapter maps x 3 laps (plain) | map changes | RSS 312.1 / 315.4 / 315.4 MB at lap ends; pools +0.1 MB per lap (decals, fixed) | MP-15 |
| 3-4 players | rig has 2 | phone / more clients | |

## Co-op: known limits and untested triggers

- Train maps (c0a0 tram ride, c2a2* On A Rail): a co-op level change loads
  the next map fresh (the engine turns smooth changes off with more than one
  slot), so the train isn't carried across. Players arrive safe (MP-13) but
  c2a2d -> c2a2c can still put them where the train hits them (health 4 seen).
  Known co-op limit; engine smooth transitions are a follow-up for the owner.
- Triggers the rig hook couldn't fire (not tested): c2a3e t1, c2a4e t3,
  c2a5b t1, c2a5c t1, c4a1a t1, c4a3 t1 (c2a2d t0 later passed). The 7th
  TIMEOUT of the full walk was c2a2d t0's first try.
