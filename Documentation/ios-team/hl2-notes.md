# hl2 notes (Half-Life, Power Up .. Endgame: c2a1 .. c5a1)

Branch team/hl2 (from team/rig). Rig: /home/rig (w-asan, w-plain), my scripts in /home/rig/hl2
(copies kept out of the repo unless useful: bspinfo.py reads a BSP's entities and brush bounds).

## Map order (from each BSP's trigger_changelevel / info_landmark)
Real links (-> forward, <- back), first-visit order:
- c1a4j -> c2a1; c2a1 -> c2a1b (side) ; c2a1b <-> c2a1a (dead end) ; c2a1 -> c2a2.
  First-visit order: c2a1 c2a1b c2a1a (back through c2a1b, c2a1) c2a2. CHAIN has c2a1a before c2a1b.
- c2a2 c2a2a; c2a2a -> c2a2b1 and c2a2b2 (b2 dead end off c2a2a); c2a2b1 c2a2c c2a2d c2a2e c2a2f c2a2g;
  c2a2g -> c2a2h (use-only, c2a2gc2a2htrans; c2a2h dead end) and -> c2a3.
- c2a3 c2a3a c2a3b c2a3c c2a3d -> c2a3e (use-only "gotodrag": the capture) -> c2a4.
- c2a4 c2a4a c2a4b c2a4c c2a4d c2a4e; c2a4e -> c2a4f (two links, dead end) and -> c2a4g; c2a4g c2a5.
- c2a5 c2a5w c2a5x c2a5a c2a5b c2a5c c2a5d c2a5e c2a5f c2a5g c3a1.
- c3a1 -> c3a1a -> c3a1b (c3a1 also links c3a1b) -> c3a2e c3a2 c3a2a c3a2b c3a2c;
  c3a2c -> c3a2f (dead end, two links) and -> c3a2d -> c4a1. CHAIN has c3a2f after c3a2d.
- c4a1 c4a2 c4a2a c4a2b c4a1a c4a1b c4a1c c4a1d c4a1e c4a1f c4a3 c5a1 (as CHAIN).

## Bugs
- HL2-1 crash (ASan builds; out-of-bounds GPU-driver read in all builds) on c2a1 within seconds:
  gl2_shim's GL_QUADS path passed glDrawRangeElementsBaseVertex start=startindex; index values
  (before basevertex) start at startindex - startindex%4, so they fell below start and Mesa read
  before its buffer. Only in the shim's BUF_STOR/INC/VAO mode (Mesa has EXT_buffer_storage).
  Before 8/8 ASan runs crashed (CL_DrawTracers -> GL2_End -> FlushPrims:966), after 0/8.
  Plain build 0/3 crashes before (glibc heap readable before the buffer). Phone: unknown whether
  ANGLE-Metal exposes GL_EXT_buffer_storage (see "GL2_ShimInit: config:" in a phone log).

## Rig notes for the lead
- drive.py's ALERT regex misses the engine's crash line ("Crash: signal 11 ...") and the engine then
  hangs instead of exiting: a tour reports a crashed map as fine. Add "Crash:" to ALERT.
- build.sh: second run fails (git "dubious ownership" in build-*/hlsdk-* after its own chown -R rig);
  its error path's `tail -30 a b` fails ("option used in invalid context") so the real error is hidden;
  needs `apt-get update` first in a fresh container; needs submodules (libbacktrace) initialised.
- Rig's Mesa picks BUF_STOR COHERENT ASYNC INC VAO; -nobufstor gives "ASYNC MAP CYCLE=1".
