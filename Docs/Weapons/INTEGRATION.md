# Weapons System: Integration Guide

How to put the weapons into any character and level. Nothing here needs C++ or edits inside `Content/Weapons`.

**Prerequisites**
- Copy or merge `Content/Weapons/` and keep the path `/Game/Weapons/`, because assets reference each other by path.
- Run `git lfs pull`.
- Check [DEPENDENCIES.md](DEPENDENCIES.md). The UE5 Mannequin pistol/rifle animations must exist, because `AC_WeaponSystem` references them.

## 1. Character
1. Character Blueprint → **Add Component** → `AC_WeaponSystem` (name it `WeaponSystem`).
2. The character needs a `CameraComponent` and must be possessed by a PlayerController.
3. Remove any older weapon child actors or rigs.
4. **For crouch:** CharacterMovement → Nav Agent Props → **Can Crouch** = true.

**Component settings**

| Setting | Default | Meaning |
|---|---|---|
| `WeaponTable` | `DT_Weapons` | Data table to use |
| `bShowWeaponHUD` | true | Our HUD, crosshair and scope overlay |
| `bAttachToHand` | false | true = guns on `hand_r` / sockets (see [HANDS_GUIDE_NANDINI.md](HANDS_GUIDE_NANDINI.md)); false = camera rig |
| `bDriveArmsAnimation` | false | true = apply `ABP_WeaponArms` to the arms (and play its fire/reload/equip montages) |
| `CameraModeHiddenBones` | empty | Camera mode only: bones hidden on the arms mesh at BeginPlay, e.g. `LeftShoulder`, `RightShoulder` for Mixamo, so the character's own arms don't poke into the view |
| `bModeByLevel` | true | Pick Arcade/Realistic from the level name |
| `ArcadeLevelNames` | `Lvl_FirstPerson` | Level names that start in Arcade |
| `bUsePiPScope` | true | Picture-in-picture scopes (P toggles in game) |
| `RecoilScale` | 2.5 | Recoil strength |
| Sway category | — | BobAmp, BobFreq, LookSwayAmt, SwayStiff, SwayDamp, LandJolt, BreathAmp, ScopeSwayAmp, HoldBreathTime, CrouchCamSpeed |
| ADS category | — | AdsTime 0.15, AdsEyeDistance 27, HipLoc, PiPBaseFOV 16 |

## 2. Input
**Nothing to do.** The rig adds `IMC_Weapons` at BeginPlay, and `IMC_ADSLook` (×0.55 look) while aiming. `IMC_WeaponTable` (E/A) is added only while a pickup is focused.

**Keys used:**
- **Mouse:** LMB, RMB, mouse wheel.
- **Keyboard:** R, 1, 2, 3, C, B, E, T, U, G, L, P, Left Shift, Left Ctrl.
- **Gamepad:** RT, LT, D-pad (all four directions), face buttons X, Y and A, right-stick click.

If something clashes with your own mapping context, change it in `IMC_Weapons`.

## 3. Pickups
- **Weapons:** drop `Pickups/BP_WeaponPickup` on a table and set **RowName** (Pistol, Revolver, AR, SMG, Bullpup, Shotgun, Sniper).
- **Attachments:** `Pickups/BP_AttachmentPickup` with **AttachmentName** (`Silencer`, `Scope_1`, `Scope_2`, `Scope_3`, `Grip`, `Flashlight`).
- **Behaviour:** pressing E on an attachment toggles it on the current gun. Incompatible parts show "Not compatible with <gun>".
- **Facing:** the pickup's local +X faces the player.
- **Child actors:** if you add pickups as Child Actor components, put the row or attachment name in the ChildActorComponent's first **Component Tag**.
- **Ready-made table:** `BP_WeaponTable` lays out all 7 guns plus 6 attachments on its own table (used outdoors).

## 4. Targets and scoring
- **Option A:** implement `BPI_Shootable` (`OnShot(HitResult, Damage, HitInfo)`).
- **Option B:** tag the actor `Target`.
  - Weak point: give the head mesh *component* the tag `WeakPoint` (×2 damage).
  - Shared wobble: give multi-actor targets a common `TGroupN` tag and tag the body `TargetBase`. `BP_TargetKnock` then wobbles them together, and works on top of Level Sequence movement.
- **Collision:** targets must block **Visibility**.
- **Scoring:** bind `OnTargetHit` on the `WeaponSystem` component (see [FOR_TEAMMATES.md](FOR_TEAMMATES.md)). Pellet guns report one hit per target per blast. In this project `BP_FirstPersonGameMode.HandleTargetHit` does the scoring and broadcasts `OnPointsAwarded`, which drives the HUD hit tick and pop-up.

## 5. Metal / ricochet
Tag props `Metal` (actor or component), or use physical material `PM_Metal`.

Bounces need all of these:
- a grazing angle under 35°;
- at most 2 bounces per bullet;
- each bounce keeps 60% of the speed.

## 6. Ballistics mode
`WeaponSystem → SetBallisticsMode("Arcade" | "Realistic")`, or rely on `bModeByLevel`. B toggles in game.

## 7. Quick test
1. **Menu:** Play from `Lvl_MainMenu` → INDOOR. The HUD shows `1 Pistol 2 Assault Rifle 3 Sniper Rifle`.
2. **Firing:** LMB fires (muzzle flash, shell ejects, ammo drops). A target hit wobbles the target, shows a white "X" tick and a "+N" pop-up; a head hit counts as a weak point (red tick, "+N HEADSHOT", +2 points). A shotgun blast scores once per target.
3. **Basics:** R reloads · B shows the mode · E on the table takes guns and attachments · T/U/G/L toggle attachments.
4. **Scope:** RMB aims. With the sniper (4-8x), the scope lens shows the zoomed view; the wheel steps the zoom; P switches to the overlay; holding Shift steadies the drift.
5. **Movement:** walk, turn, jump and hold Ctrl; the gun bobs and sways and the crouch is smooth.
6. **Outdoor:** back to the menu → OUTDOOR. Realistic mode, table 3 m behind the spawn (turn round), out of the firing arc. Indoors you spawn just in front of the booths facing the targets.
   Try both avatars: no Mixamo arm or hand should appear in the first-person view.
7. **Log:** no "Blueprint Runtime Error" in the Output Log.
