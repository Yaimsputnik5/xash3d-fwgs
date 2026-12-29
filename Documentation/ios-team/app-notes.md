# app (team/app): notes on the iOS app layer

By reading only (UIKit can't run on Linux); everything here needs a phone to
confirm unless it says otherwise. Files read in full: ios_touch.m,
ios_touch.h, ios_touch_glue.c, ios_cheats.c, launcher_menu.m, launchdialog.m,
ios_photos.m, window_insets.m; ios_photo.c (HoldGame and pause parts only).

## Fixed on this branch

1. ios_touch.m endTouch, KIND_HOLD: two fingers on one hold button (FIRE,
   DUCK, USE, JUMP, ALT, RELOAD): lifting the first one released the command
   (+attack ended) while the second was still down, and the button dimmed.
   Now it stays held until the last finger lifts. Sure (by reading).
2. ios_touch.m letGoExcept (selfie, cinematic burst, Action Freeze): a weapon
   wheel opened by sliding from NEXT WPN with one thumb, then CAMERA used with
   the other, stayed open over the camera and after it, with the game held
   (IOS_HoldGame), because the wheel's thumb was turned to ROLE_IGNORE and
   could no longer close it. Now letGoExcept closes the wheel. The camera's
   own pause is pending until the end of the frame (ios_photo.c:1065), so it
   still pauses after the wheel's hold is let go. Sure (by reading).
3. ios_touch.m init: the camera picture's UIImageView was never released
   (once per process, tiny).
4. launcher_menu.m: every refresh leaked 5 views per card (name, sub, status,
   spacer, stack view) = 25 views, and refresh runs on every
   UIApplicationDidBecomeActiveNotification while the picker is up; viewDidLoad
   leaked 5 more. All autoreleased now (the hierarchy keeps them).
5. launcher_menu.m: XashLauncherController had no dealloc: the "Switch game"
   picker, released after it's dismissed, leaked its ivars (docs, root, cards,
   footer, heading, cancel_title, agmode, coopmap). dealloc added.
6. Docs: ios-port.md still listed slow motion, low gravity and endless ammo
   as not done; release notes' small print missed the cheat menu and MOVE &
   SIZE among what holds the game still.

## Open, for the lead (not changed)

A. IOS_HoldGame (ios_photo.c:269) is one flag, not a count. Openers: wheel,
   cheat menu, LEVEL list, MOVE & SIZE. Today each opener closes the others
   first, so no overlap found by reading; any new opener must do the same.
B. CHEAT after a relaunch: show_cheat is remembered, cheat_on is not. λ and
   the tray's CHEAT show lit-blue/visible with the cheat off; the first tap of
   the tray's CHEAT then hides λ (doesn't switch the cheat on). Docs say
   "CHEAT: switches the cheat on and shows its λ button". Owner's call.
C. `sithewok` typed in a network game: IOSTouch_ToggleCheat sets show_cheat=1
   before setCheat refuses, so λ appears in multiplayer; a tap on it there
   shows the toast "Cheats are for single player games". Small.
D. No memory-warning handling anywhere (no didReceiveMemoryWarning, no
   UIApplicationDidReceiveMemoryWarningNotification, SDL_APP_LOWMEMORY is not
   handled in host_sdl2.c). Nothing is freed; the overlay's own caches are
   tiny. Suggest at least an engine.log line on SDL_APP_LOWMEMORY so a jetsam
   kill can be told from a crash.
E. Interruptions: the overlay doesn't observe resign-active; it relies on
   UIKit's touchesCancelled (which ends holds, the stick, the wheel). Phone
   check: hold FIRE + stick, pull the notification centre, come back: nothing
   must still fire or walk.
F. IOS_RelaunchReset and the *_Forget functions are never called (one game
   per process now): dead code, harmless.
G. HUD colour: the wheel, LIGHT button and LEVEL list are always HudOrange.
   Opposing Force's HUD is green on PC (to check against its client code);
   the LIGHT button says "as on the HUD".
H. LEVEL held: the counting toast's text is set each frame without
   placeToast, so a long chapter title keeps the toast's old width (cut).
I. ios-port.md: "The engine hooks are small ... in input.c, cl_view.c and
   client.h": there are more now (host.c, launcher.c, ...).

## Second pass

- scripts/ios/patch_mainui.sh run on a copy of the pinned 3rdparty/mainui
  (bb47191): both patches apply (minimize/quit gone; text 9/18 10/20 13/26
  20/40 -> 11/23 13/25 16/33 25/50). patch_hlsdk.sh read: the ammo cheat goes
  in at the top of CBasePlayer::ItemPostFrame, single player only; its check
  counts the 2 lines that name IOS_CheatAmmo. Not run (needs the hlsdk clone).
- ios_photo.c (begin/end/pause/post-render): the camera ends with the
  overlay's releaseAll whenever the game leaves play; the pause it takes is
  its own (paused_by_us), apart from the wheel's (held_by_wheel). Nothing
  found.
- Layout by reading, at 568x320 (the smallest landscape iPhone): the tray
  holds 10 buttons at most (TAPS never shows), which start at x=86; MOVE
  & SIZE's 540-wide bar fits; the cheat menu ends at y=290 of 320. Safe-area
  insets are the same on both landscape sides, so the layout doesn't change
  when the phone turns round. Needs a phone to see.
- OPACITY: every ROW_MAIN button (λ, LIGHT's picture and CAMERA's inside
  their views), the stick, the knob, the run marker and its line. Not the
  toast or the FPS readout (text, on purpose by the comments).

## Second round (the lead's answers)

- A: comment at IOS_HoldGame (ios_photo.c): one flag, each opener closes
  the others first.
- D: ios_touch.m memoryWarning: (UIApplicationDidReceiveMemoryWarning-
  Notification): an engine.log line "iOS: memory warning: footprint X MB,
  resident Y MB" (task_info TASK_VM_INFO; the footprint is what iOS kills
  by), and the wheel's icon cache emptied (icons on screen are kept by
  their views; made again at the next open). Needs a phone.
- E: ios_touch.m appInterrupted: (WillResignActive and DidEnterBackground):
  every touch ended as cancelled (the wheel a thumb slid open closes, a
  burst stops, a hold's count stops), held_cmds 0, the look dropped, the
  stick gone. Menus, the tray and the camera are left as they are (a system
  question such as Photos access comes this way too). Needs a phone.
- G: checked hlsdk-portable's opfor client (cl_dll/hud.h): RGB_YELLOWISH is
  0,160,0 there, so its HUD is green; flashlight.cpp draws the flashlight
  with it, scaled by 225 (on) or MIN_ALPHA 100 (off), red under 20%.
  ios_weapons.c now takes the colour from that draw (clgame.ds.spriteColor
  in IOS_HudHidesSprite, the scale undone), IOS_HudColor() gives it;
  HudOrange() uses it once known (orange till then: before the suit). The
  wheel's icons became template images tinted with it; LIGHT and LEVEL's
  list pick up a colour learned later. Blue Shift gets whatever its client
  uses. Syntax-checked with gcc (ios_weapons.c, ios_photo.c); the .m
  isn't compiled here.
- H: LEVEL held: the counting toast is re-placed (sized) when its text
  changes, one line.
- I: ios-port.md's hook list updated.
- ios_weapons.c after loads, by reading: ResetHUD clears the ammo counts;
  CurWeapon after it sets the weapon in hand. current_id isn't reset on
  ResetHUD: a save loaded with no weapon out would keep the old one as
  "current" (only shown if still owned). Left alone: HL resends CurWeapon
  after ResetHUD whenever a weapon is out, and resetting it risks NEXT WPN
  starting from the first weapon if a game doesn't. Low.
