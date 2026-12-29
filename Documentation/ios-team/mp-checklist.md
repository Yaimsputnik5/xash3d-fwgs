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
| other de_* | lap running | | |
| Training (tr_1..3) | not in the owner's data | NOT TESTED | |
| buy menu, iOS menu patches | | NOT YET | phone for touch |
| memory, laps 2 vs 3 | | NOT YET (plain build) | |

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
| every trigger_changelevel, all valve maps | coopall running | | |
| 3-4 players | rig has 2 | phone / more clients | |
