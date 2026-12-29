# cs: Counter-Strike 1.6 per-map checklist

Member cs, branch team/cs. All on the Linux rig (scripts/ios/rig: Xash3D ASan
build, gles3compat under Xvfb, cs16-client and ReGameDLL_CS built with the
iOS patches from scripts/ios/patch_cs16.sh); nothing here was run on a phone.
Map names and event counts only: no game data.

How: `scripts/ios/rig/cs_tour.py` (tour2: all 25 maps, one ASan process, 10
of the port's own bots, the player spectating, ~3 rounds a map at
mp_roundtime 1.5 / mp_freezetime 3; tour3: cs_backalley and de_survivor
again). Counts come from the server's log (sv_logecho): Round_Start/End,
Planted/Defused/Target_Bombed, Touched/Rescued/Killed_A_Hostage, the VIP's
events, kills. Every map: loaded with no error, rounds started and ended
with freeze time and round restart, bots moved on their nav mesh and
fought (kills on every map), with no "stuck" message. How the bots buy was
not measured. No
AddressSanitizer error on any map (cs libs with -fsanitize-recover). "Unconnected
ladder" lines while a nav is generated are the map's (same on PC).

Not covered by this table, see cs-notes.md: bot chatter and radio (the
owner's copy has no BotChatter.db: bots don't talk, as expected), Training
(no tr_* maps: the menu now hides it, CS-9), buy menu and HUD (checked by
hand on de_dust2), team select (auto-join and the team window), long
sessions.

| map | checked | result | bugs |
|---|---|---|---|
| as_oilrig | rounds 3 started, 3 ended; VIP events 4; kills 4; T/CT round wins 0/2; deaths to the world (falls) 3; nav from an earlier run (tour2) | ok |  |
| cs_747 | rounds 4 started, 3 ended; hostages touched 5, rescued 3, killed 0; kills 9; T/CT round wins 1/1; nav built on first visit in 72 s (tour2) | ok |  |
| cs_assault | rounds 3 started, 2 ended; hostages touched 4, rescued 0, killed 0; kills 9; T/CT round wins 1/0; nav built on first visit in 22 s (tour2) | ok |  |
| cs_backalley | rounds 4 started, 3 ended; hostages touched 11, rescued 8, killed 0; kills 4; T/CT round wins 0/2; nav built on first visit in 22 s (tour3) | ok in tour3 (tour2 not valid: rig artifact, see notes) |  |
| cs_estate | rounds 4 started, 3 ended; hostages touched 2, rescued 0, killed 0; kills 14; T/CT round wins 1/1; nav built on first visit in 44 s (tour2) | ok |  |
| cs_havana | rounds 3 started, 3 ended; hostages touched 7, rescued 0, killed 0; kills 9; T/CT round wins 2/0; nav built on first visit in 274 s (tour2) | ok |  |
| cs_italy | rounds 3 started, 2 ended; hostages touched 4, rescued 2, killed 2; kills 9; T/CT round wins 1/0; nav built on first visit in 44 s (tour2) | ok |  |
| cs_militia | rounds 4 started, 3 ended; hostages touched 0, rescued 0, killed 0; kills 8; T/CT round wins 2/0; nav built on first visit in 98 s (tour2) | ok |  |
| cs_office | rounds 4 started, 4 ended; hostages touched 2, rescued 0, killed 2; kills 17; T/CT round wins 2/1; nav from an earlier run (tour2) | ok |  |
| cs_siege | rounds 3 started, 2 ended; hostages touched 0, rescued 0, killed 0; kills 6; T/CT round wins 1/0; deaths to the world (falls) 1; nav built on first visit in 180 s (tour2) | ok |  |
| de_airstrip | rounds 4 started, 3 ended; bomb picked up 4, planted 0, defused 0, exploded 0; kills 12; T/CT round wins 0/2; nav built on first visit in 216 s (tour2) | ok |  |
| de_aztec | rounds 3 started, 2 ended; bomb picked up 4, planted 2, defused 0, exploded 0; kills 11; T/CT round wins 1/0; nav built on first visit in 90 s (tour2) | ok |  |
| de_cbble | rounds 3 started, 2 ended; bomb picked up 3, planted 1, defused 1, exploded 0; kills 10; T/CT round wins 0/1; nav built on first visit in 160 s (tour2) | ok |  |
| de_chateau | rounds 4 started, 3 ended; bomb picked up 3, planted 2, defused 1, exploded 0; kills 13; T/CT round wins 1/1; nav built on first visit in 108 s (tour2) | ok |  |
| de_dust | rounds 3 started, 2 ended; bomb picked up 4, planted 0, defused 0, exploded 0; kills 11; T/CT round wins 1/0; nav built on first visit in 70 s (tour2) | ok |  |
| de_dust2 | rounds 3 started, 4 ended; bomb picked up 4, planted 1, defused 0, exploded 0; kills 16; T/CT round wins 2/1; nav from an earlier run (tour2) | ok |  |
| de_inferno | rounds 5 started, 4 ended; bomb picked up 6, planted 1, defused 0, exploded 1; kills 14; T/CT round wins 1/2; nav built on first visit in 368 s (tour2) | ok |  |
| de_nuke | rounds 3 started, 2 ended; bomb picked up 5, planted 1, defused 0, exploded 0; kills 12; T/CT round wins 0/1; nav built on first visit in 162 s (tour2) | ok |  |
| de_piranesi | rounds 6 started, 5 ended; bomb picked up 6, planted 1, defused 0, exploded 0; kills 16; T/CT round wins 2/2; nav built on first visit in 526 s (tour2) | ok |  |
| de_prodigy | rounds 4 started, 3 ended; bomb picked up 5, planted 0, defused 0, exploded 0; kills 7; T/CT round wins 1/1; deaths to the world (falls) 1; nav built on first visit in 16 s (tour2) | ok |  |
| de_storm | rounds 4 started, 3 ended; bomb picked up 4, planted 2, defused 0, exploded 1; kills 8; T/CT round wins 2/0; nav built on first visit in 184 s (tour2) | ok |  |
| de_survivor | rounds 2 started, 2 ended; bomb picked up 3, planted 1, defused 0, exploded 1; kills 9; T/CT round wins 1/0; deaths to the world (falls) 1; nav from an earlier run (tour3) | ok (nav ~17 min on the ASan build; tour3 re-run with nav: 9 kills) |  |
| de_torn | rounds 5 started, 4 ended; bomb picked up 5, planted 1, defused 0, exploded 0; kills 12; T/CT round wins 1/2; nav built on first visit in 436 s (tour2) | ok |  |
| de_train | rounds 4 started, 3 ended; bomb picked up 5, planted 2, defused 0, exploded 0; kills 10; T/CT round wins 2/0; nav built on first visit in 44 s (tour2) | ok |  |
| de_vertigo | rounds 4 started, 3 ended; bomb picked up 5, planted 2, defused 1, exploded 0; kills 11; T/CT round wins 1/1; deaths to the world (falls) 1; nav built on first visit in 66 s (tour2) | ok |  |

Bugs found on the way (all in cs-notes.md): CS-1 (HUD_Init read before a
string, every start), CS-2 (GL error every frame), CS-5 and CS-6 (ASan at the
first round), CS-13 (radio menus invisible), CS-14 (leaks at every map
change); all fixed by build-time patches. They showed on the first maps
(de_dust2, cs_italy) and are fixed for all.
