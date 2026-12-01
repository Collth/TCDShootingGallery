# Weapons: notes for teammates

For Shreya, Colby and Nandini. This page covers:
- what the weapons branch changed in your files, and why;
- the controls;
- how to hook up scoring, Metal surfaces and the volume slider;
- what to do when the real characters arrive.

Everything else lives in `Content/Weapons/`.

## 1. What I changed in your files (and why)

| File | Change | Why |
|---|---|---|
| `Content/FirstPerson/Blueprints/BP_FirstPersonCharacter` | **Added** an `AC_WeaponSystem` component called `WeaponSystem`. Hands are off (`bAttachToHand` and `bDriveArmsAnimation` both false). | It gives the character all the weapons, HUD, ballistics, recoil, ADS, attachments and sway. No graph in your character was edited. |
| same (`CharMoveComp`) | **Crouch enabled**: `NavAgentProps.bCanCrouch = true`. | Crouch (hold Left Ctrl or click the right stick). The crouched capsule half-height is the template default (40), crouched walk speed 300. The camera height change is smoothed by `AC_WeaponSystem`. |
| `Content/LevelPrototyping/Interactable/Target/BP_WobbleTarget` | **Implements** `BPI_Shootable`. `OnShot` applies a physics impulse to the `Dummy`, scaled by damage. New var `KnockStrength` (default 150). | Wobble targets react to bullets. Prints were removed. |
| `Content/FirstPerson/Lvl_FirstPerson` (external actor files) | **Tags only**, plus 13 new pickup actors:<br>• The 5 `Target` and 5 `Target_Top` meshes get `Target` + `TGroup1..5`. Bodies get `TargetBase`; heads get `TargetTop`, and their mesh component has `WeakPoint`.<br>• 137 metal props are tagged `Metal`: bullet traps, ceiling baffles, rails, poles, vents, exit door, extinguishers.<br>• 13 `Pickup_*` actors are on the `WoodenTable`, in an outliner folder `Weapons/TablePickups`. | Range targets count as hits, heads are weak points (×2 damage), metal ricochets, and the table offers the weapons. No meshes, lights or sequences were changed. `LS_TargetMarch` still drives the targets. |
| `Content/OutdoorRange/Lvl_Outdoor` | **Added** one `BP_WeaponTable` actor next to the PlayerStart. | Weapon and attachment pickups outdoors. |

**Nothing else outside `Content/Weapons` was changed:** no project settings, no `IMC_Default`, no menu, no GameMode.

## 2. Controls

| Action | Keyboard / mouse | Gamepad |
|---|---|---|
| Fire | Left mouse | Right trigger |
| Aim down sights (hold) | Right mouse | Left trigger |
| Reload | R | Face Left (X / Square) |
| Weapon slot 1 / 2 / 3 | 1 / 2 / 3 | D-pad Left / Right (previous / next) |
| Take or remove a table item | E (while looking at it) | Face Bottom (A / Cross) |
| Silencer on/off | T | D-pad Down |
| Sight: Iron → 1.5x → 2-4x → 4-8x → Iron | U | D-pad Up |
| Grip on/off (−25% recoil) | G | — |
| Flashlight on/off | L | — |
| Scope zoom (scoped and aiming) | Mouse wheel | — |
| Scope view: picture-in-picture ↔ overlay | P | — |
| Hold breath (steady the scope, max 3 s) | Hold Left Shift | — |
| Crouch (hold) | Left Ctrl | Right stick click |
| Crosshair style | C | Face Top (Y / Triangle) |
| Ballistics Arcade ↔ Realistic | B | — |

Movement, look and jump are yours (`IMC_Default`, `IMC_MouseLook`) and are unchanged. While aiming, `IMC_ADSLook` is added on top, so look sensitivity is ×0.55 for both mouse and stick.

## 3. Scoring: hook into `OnTargetHit`

Put this in your score manager or GameMode BeginPlay:

```
Get Player Pawn → Get Component by Class (AC_WeaponSystem)
  → Bind Event to OnTargetHit → Custom Event (HitInfo : S_WeaponHitInfo)
       Points = HitInfo.Damage
       if HitInfo.bWeakPoint  → bonus (head shot)
       if HitInfo.bWasRicochet → bonus (trick shot)
       HitInfo.Distance is in metres, HitInfo.ImpactSpeed in m/s
```

`OnTargetHit` fires for:
- any actor implementing `BPI_Shootable`;
- any actor tagged `Target`.

Misses don't fire it. Use `OnShotFired` to count shots for accuracy.

**Other dispatchers on the same component:**
- `OnShotFired`
- `OnWeaponChanged`
- `OnAmmoChanged`
- `OnReloadStarted`
- `OnReloadFinished`

**Adding new targets:** use either of these:
- Tag the actor `Target`. Give the head mesh *component* the tag `WeakPoint`. If several actors form one target that should wobble together, also give them a shared `TGroupN` tag and tag the body `TargetBase`.
- Or add the `BPI_Shootable` interface and implement `OnShot`.

The collision must block **Visibility**.

## 4. Metal surfaces (ricochet)

Bullets bounce off a surface when all three hold:
- it is metal: the actor or component has the tag `Metal`, **or** its physical material is `Content/Weapons/Materials/PM_Metal`;
- the hit is a glancing one, under 35°;
- the bullet hasn't already bounced twice.

To make a new prop metal: select it → Details → Actor → Tags → add `Metal`. A hit after a bounce reports `bWasRicochet = true`.

## 5. Weapon volume from a UI slider

All weapon sounds go through the `SC_Weapons` sound class and the `SMix_Weapons` mix.

```
Slider OnValueChanged (Value 0..1)
  → Get Player Pawn → Get Component by Class (AC_WeaponSystem) → Get Rig (BP_WeaponInventory)
  → Set Weapon Volume (Value)
```

`BP_WeaponInventory.SetWeaponVolume` stores the value in `WeaponVolume` and pushes it to the sound mix. It doesn't touch music or UI sounds.

## 6. Turning the HUD or modes off

All of these are on the `WeaponSystem` component of the character:

| Setting | Effect |
|---|---|
| `bShowWeaponHUD = false` | Hides our ammo, slots and crosshair; use the dispatchers for your own HUD. |
| `bModeByLevel` + `ArcadeLevelNames` | Choose which levels start in Arcade (default `Lvl_FirstPerson`). Anything else starts Realistic. |
| `SetBallisticsMode("Arcade" / "Realistic")` | Callable from anywhere. |
| Sway tunables | In the `Sway` category. |
| `RecoilScale` | Recoil strength. |

## 7. When Nandini's characters arrive

Full step-by-step: **[HANDS_GUIDE_NANDINI.md](HANDS_GUIDE_NANDINI.md)**.

Short checklist:
- [ ] Add `AC_WeaponSystem` to both characters (male and female). Remove any other weapon setup.
- [ ] Check they use the UE5 mannequin skeleton (`hand_r`, `hand_l`, `lowerarm_l`).
- [ ] Copy the crouch setting (`bCanCrouch`) onto their CharacterMovement, if they should crouch.
- [ ] Add sockets `WeaponSocket_Pistol` and `WeaponSocket_Rifle` on `hand_r`, lined up with a gun as the preview mesh.
- [ ] Set `bAttachToHand = true` and keep `bDriveArmsAnimation = false`. Their arms are already posed.
- [ ] Fine-tune each gun's `GripLocation` / `GripRotation` in `DT_Weapons` (`LeftHandGrip` only if they want left-hand IK).
- [ ] Test ADS, recoil, sway, scopes and attachments in hand mode (checklist in the guide).
