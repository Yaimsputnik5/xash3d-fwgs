# Half-Life Linux test rig (iOS port)

The engine as the iPhone runs it (Xash3D FWGS with the gles3compat renderer,
the games' code with the iOS build's patches), built for Linux and driven by
console commands, to play through levels, save, load and watch memory.
Modelled on DOOM 3's rig (sithewok13-dev/doom3-ios, ios/rig/).

**Game data** is the owner's own copy: a private release (`halflife-data`,
`halflife-all.zip`) of their private repo sithewok13-dev/jk-files, which
`build.sh` downloads with `gh` (the session needs jk-files attached, read
only). It lives in `RIGDIR/data`, outside every repository. Never commit it,
upload it, put it in a CI log or artifact, or publish screenshots or text
taken from it.

## Build

```
bash scripts/ios/rig/build.sh asan  /home/rig   # ASan + LeakSanitizer
bash scripts/ios/rig/build.sh plain /home/rig   # optimised, for long sessions
```

The engine won't run as root: everything runs as the `rig` user, which the
script makes. Console input through stdin needs `stdin.patch` (applied to a
copy of the tree by `build.sh`; the iOS build never has it) and
`XASH_RIG_STDIN=1` (set by `drive.py`).

## Drive

```
cp scripts/ios/rig/drive.py /home/rig/ && chown rig /home/rig/drive.py
su rig -c "xvfb-run -a -s '-screen 0 852x393x24' python3 /home/rig/drive.py /home/rig/w-asan OUT \
   [--game valve|gearbox|bshift] [--maps a,b] [--laps 3] [--saveloops 1] [--dwell 5]"
```

Per map: `map`, god and notarget, a few seconds of play, `save` and `load`,
memory sampled after each. Out: `console.log`, `events.log` (errors and
warnings, timeouts), `memory.tsv` (lap, map, point, RSS MB, engine pools MB
from `memlist`, seconds), `asan.*` (LeakSanitizer at exit).

`drive.py`'s `Rig` class (pump, send, wait_mark, output_since, sample) is
for other scripts to import. Useful console commands with `sv_cheats 1`:
`noclip`, `impulse 101`, `changelevel`, `memlist`; the entity tools
(`ent_list`, `ent_info`, `ent_fire <index|name> <input>`, `ent_create`) also need
`+sv_enttools_enable 1` on the command line and a map running (they are client
commands of the server: "Unknown command" without them).

drive.py runs the phone's renderer path: `-nobufstor` (the phone's GLES 3.0 has
no glBufferStorage, so its shim runs ASYNC MAP); `RIG_BUFSTOR=1` keeps Mesa's
BUF_STOR path. A `Crash: signal` line ends the run (exit code 3): the game's
crash handler then waits in a message box that never returns under Xvfb, so
drive.py kills the game's process group, as it does on exit, SIGTERM or timeout.
god/notarget are sent until the game answers ON (sent before the client has
connected they are lost).

One game root per running instance: two runs on one root share its save/
(level-change saves, quick.sav) and corrupt each other's level states. For a
second run in parallel make its own root (`cp -al w-asan w2`, then an empty
`w2/valve/save`), and remake it after each rebuild (install replaces files).
`XASH_RIG_KEEPLIBS=1` keeps the game libraries loaded so LeakSanitizer can name
their frames (with `ASAN_OPTIONS=...:fast_unwind_on_malloc=0`).

## Known

- Xash3D keeps memory in its own pools (`memlist`), freed whole at shutdown:
  LeakSanitizer at exit misses anything a pool holds. Per-level growth shows
  in `memory.tsv` (RSS and pools), not in LSan.
- RSS includes Mesa's software GL driver; GPU memory on the phone isn't
  visible here.
- `GL_INVALID_ENUM while uploading *default` at start and the missing
  `overviews/*.txt` are expected on this rig.
