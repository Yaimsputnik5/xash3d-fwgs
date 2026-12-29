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
`ent_list`, `ent_info`, `ent_fire <target> <input>`, `noclip`, `impulse 101`,
`changelevel`, `memlist`.

## Known

- Xash3D keeps memory in its own pools (`memlist`), freed whole at shutdown:
  LeakSanitizer at exit misses anything a pool holds. Per-level growth shows
  in `memory.tsv` (RSS and pools), not in LSan.
- RSS includes Mesa's software GL driver; GPU memory on the phone isn't
  visible here.
- `GL_INVALID_ENUM while uploading *default` at start and the missing
  `overviews/*.txt` are expected on this rig.
