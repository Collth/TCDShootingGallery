# Weapons System: README

The weapons, shooting and physics part of the TCD Shooting Gallery (Unreal Engine 5.8, Blueprints only). Owner: Daksh (weapons / physics).

| Read | For |
|---|---|
| [FOR_TEAMMATES.md](FOR_TEAMMATES.md) | What changed in shared files, controls, scoring hook, Metal tags, volume slider |
| [HANDS_GUIDE_NANDINI.md](HANDS_GUIDE_NANDINI.md) | Putting the guns in the real characters' hands |
| [INTEGRATION.md](INTEGRATION.md) | Adding the system to any character or level |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Every asset and how they connect |
| [PHYSICS.md](PHYSICS.md) | Ballistics, recoil, sway and scope maths (report material) |
| [DEPENDENCIES.md](DEPENDENCIES.md) | Outside assets, plugins and config the system needs |

## What it is

A portable, data-driven weapon system: add **one component** (`AC_WeaponSystem`) to a character and it gets everything below.

**Guns and shooting**
- **7 guns** from `DT_Weapons`: Pistol, Revolver, AR, SMG, Bullpup, Shotgun, Sniper. Each has full sound sets (fire, silenced, reload, empty, equip, hit, weak-point hit, miss, shell drop).
- **Simulated bullets:**
  - Gravity and quadratic air drag, 240 Hz steps, zeroed sights.
  - Damage falls off with speed (v²).
  - Ricochet off `Metal`.
  - Tracers and pooled shell casings.
  - Shotgun: all pellets that hit one target count as **one** hit (damage summed).
- **Ballistics modes:** Arcade indoors and Realistic outdoors (by level name); B toggles.

**Handling**
- **Recoil:** momentum-based (bullet momentum ÷ gun mass), with spring recovery, a visible gun kick and spread bloom. The crosshair opens with spread.
- **ADS:** 0.15 s blend, sight to screen centre, lower look sensitivity, −30% recoil and spread.
- **Attachments:**
  - Silencer (short or long; none on the shotgun).
  - Sights: Iron → 1.5x red dot → 2-4x and 4-8x picture-in-picture scopes, with live drop marks at 100/200/300 m, wheel zoom and P for the overlay fallback.
  - Grip (−25% recoil) and flashlight.
- **Weapon movement:**
  - Walk bob figure-8, look sway and inertia, jump/landing jolt, idle breathing.
  - Scoped figure-8 drift with Shift to hold breath.
  - Hold-to-crouch with a smoothed camera.

**Feedback**
- **Muzzle flash:** 0.05 s star flash plus a short point light at the muzzle. Bigger for the sniper, revolver and shotgun; small and dim when silenced.
- **Hit tick:** an "X" on the crosshair for 0.15 s (white, red for a headshot, cyan for a ricochet) with a 2D hit or headshot sound.
- **Score pop-up:** "+3", "+5 HEADSHOT", "+6 RICOCHET" rises and fades near the crosshair.
- **Crosshair:** every style has a thin dark outline so it reads against a bright sky.

**Range integration**
- **Pickups:** look at a weapon or attachment on the table and press E to take or remove it.
- **Targets:** marching range targets react to hits and the head counts as a weak point; wobble targets get a physics knock.
- **Events for scoring and UI:** `OnTargetHit`, `OnShotFired`, `OnAmmoChanged`, `OnWeaponChanged`, `OnReloadStarted`/`Finished`.

## Status

**Done and working in both ranges:**
- `Lvl_FirstPerson` indoor (Arcade).
- `Lvl_Outdoor` outdoor (Realistic).
- Reached from `Lvl_MainMenu`.

**Player character:** `BP_MixamoCharacter` (male/female, chosen in the menu) carries the live `WeaponSystem` component.

**Hands: camera mode.** Hand mode was tried on the Mixamo characters and reverted: their rig is a full third-person body with a third-person rifle pose, so a gun on `WeaponSocket_Rifle` sits about 1.2 m beside the first-person camera, out of view, and hand-mode ADS/sway/kick are not implemented. The guns stay on the camera rig, and the character's arms are hidden in first person (`CameraModeHiddenBones` = `LeftShoulder`, `RightShoulder`). A real guns-in-hands setup needs a first-person arms pose; see [HANDS_GUIDE_NANDINI.md](HANDS_GUIDE_NANDINI.md).

**Known issue:** two "Divide by zero" script warnings are logged once when a level loads (not on shots or weapon switches any more). Harmless; source not yet found.

## Controls

See the full table in [FOR_TEAMMATES.md](FOR_TEAMMATES.md#2-controls).

**Mouse and keyboard**
- **Shooting:** LMB fire · RMB aim · R reload · 1/2/3 slots · E take or remove a table item.
- **Attachments:** T silencer · U sight cycle · G grip · L flashlight.
- **Scope:** wheel zoom · P scope view · Shift hold breath.
- **Other:** Ctrl crouch · C crosshair · B ballistics mode.

**Gamepad**
- **Triggers:** RT fire · LT aim.
- **Face buttons:** X reload · A take · Y crosshair.
- **D-pad:** Left/Right weapons · Up sight · Down silencer.
- **Stick:** right-stick click crouch.
