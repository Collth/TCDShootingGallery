# Weapons System — Integration Guide

This guide shows how to put the weapons into a teammate's scene and characters, step by step. Nothing below needs C++ or edits inside `Content/Weapons`.

**Before you start:**
- Merge `daksh-weapons`, or copy the whole `Content/Weapons/` folder (keep the path `/Game/Weapons/`, because assets reference each other by path).
- Run `git lfs pull` so the `.uasset` files are real files, not pointers.
- Check DEPENDENCIES.md. In particular, `Content/Characters/Mannequins/Anims/Pistol|Rifle/` must exist, because `AC_WeaponSystem` references those montages.

---

## 1. Add the weapon system to each character (male / female / any)

Do this for **each** character Blueprint the player can control.

1. Open the character Blueprint → **Components** → **Add** → `AC_WeaponSystem`. Name it `WeaponSystem`.
2. Requirements:
   - The character must have a **CameraComponent**. The system finds the first one.
   - It must be possessed by a **PlayerController**.
3. Select the component and set its Details:
   - `WeaponTable` = `DT_Weapons`.
   - `bShowWeaponHUD`: see step 6.
   - `bDriveArmsAnimation` = **false**. Leave it off unless you follow section 9.
   - `bArcadeBallistics`: see step 7.
4. Compile and save the character. That's it: on BeginPlay the component spawns the rig, the three guns (Pistol / AR / Sniper) and the HUD.

**If the character already had the old weapon setup**, remove it:
- a `Weapon` child actor, or
- a `BP_WeaponInventory` child actor.

`AC_WeaponSystem` spawns its own rig, and two rigs would fight over input.

**Male and female variants:** the system doesn't care about the mesh. If both share the UE5 mannequin skeleton (`SK_Mannequin`), hands mode will work the same on both later. If one uses another skeleton, see section 9.

## 2. Input mapping

**Nothing to do.** The rig adds `IMC_Weapons` to the local player's Enhanced Input subsystem at BeginPlay. `IMC_WeaponTable` (E / gamepad A) is added only while a pickup is focused.

Check for **key conflicts** with the teammate's own mapping context (`IMC_Default` or similar):

| Key | Weapon action |
|---|---|
| Left mouse | Fire |
| Right mouse | Aim |
| R | Reload |
| 1 / 2 / 3 | Weapon slots |
| C | Crosshair style |
| B | Ballistics mode |
| E | Take pickup (only while looking at one) |
| Gamepad RT / LT | Fire / aim |
| Gamepad D-pad Left/Right | Previous / next weapon |
| Gamepad X / Y / A | Reload / crosshair / take pickup |

**If a key clashes:**
- Change it in `IMC_Weapons` (that's ours, so it's allowed).
- Don't edit their context.

**Prompt C will add** T / U / G / L and D-pad Up/Down. Re-check conflicts then.

## 3. Pickups on their existing table

You don't need our `BP_WeaponTable`. To use their own table mesh:

1. Drag `Content/Weapons/Blueprints/Pickups/BP_WeaponPickup` onto (or as a child actor of) their table.
2. Set its **RowName** to a `DT_Weapons` row: `Pistol`, `Revolver`, `AR`, `SMG`, `Bullpup`, `Shotgun` or `Sniper`. It builds its display mesh and stats label from the row.
3. For attachments, use `BP_AttachmentPickup` and set **AttachmentName**:
   - `Silencer`
   - `Scope_1`, `Scope_2`, `Scope_3`
   - `Grip`
   - `Flashlight`

   Until Prompt C, taking one shows "Attachments coming soon".
4. **If you add them as Child Actor components** (as `BP_WeaponTable` does), child actors lose instance properties in PIE. Instead:
   - Put the row name in the **ChildActorComponent's Component Tags** (first tag).
   - The pickup reads it in BeginPlay.
5. **Collision:** the pickup's `InteractBox` blocks only the **Camera** channel. Don't change it to Visibility, or bullets will stop on the pickup.

**How interaction works:** the player looks at a pickup within **250 cm** (`InteractRange` on the rig). The pickup highlights and the prompt "E / A – Take X" appears. Pressing E calls `AC_WeaponSystem.TakeWeaponFromRow`, which swaps the gun into its slot.

To give weapons from your own code (a shop, a level reward, and so on), call:
`Get WeaponSystem → TakeWeaponFromRow(RowName)`.

## 4. Ricochet surfaces ("Metal")

A bullet ricochets only off **metal**. There are two ways to mark a surface:

- **Tag (easiest; doesn't touch their materials):**
  - Select the actor, then Details → Actor → **Tags** → add `Metal`.
  - Or add the tag on a single component's **Component Tags**.
- **Physical material:** set `PM_Metal` (`Content/Weapons/Materials/PM_Metal`) as either:
  - the material's **Phys Material**, or
  - the component's Collision → **Phys Material Override**.

**Rules:**
- Bounces happen only below a 35° grazing angle, at most 2 per bullet.
- Each bounce keeps 60 % of the bullet's speed.
- Hits after a bounce report `bWasRicochet = true`. Useful for a "trick shot" bonus.

## 5. Targets: BPI_Shootable

For a target to react to being shot:

1. Open the target Blueprint → **Class Settings** → **Interfaces** → **Add** → `BPI_Shootable`.
2. Implement **Event OnShot**:
   - `HitResult`
   - `Damage`: final damage after speed falloff
   - `HitInfo`: `S_WeaponHitInfo` with `Target`, `Damage`, `Distance`, `ImpactSpeed`, `bWeakPoint`, `bWasRicochet`, `WeaponName`, `HitLocation`
3. The target's collision must **block Visibility**, because bullets trace on Visibility.
4. **Weak points:** a hit counts as weak (×2 damage, headshot sound) when the hit component has the tag **`WeakPoint`**. The check is done in `BP_BallisticsManager.HandleHit` (`ComponentHasTag(comp, "WeakPoint")`).

**Existing targets:** after pulling this branch, `BP_WobbleTarget` (teammate-owned) must be **opened, compiled and saved by its owner** once, because `OnShot` gained the `HitInfo` parameter.

## 6. Scoring: OnTargetHit, and the HUD

**Scoring** belongs in the teammate's game mode or score manager, not in the target:

```
BeginPlay:
  Get Player Pawn → Get Component by Class (AC_WeaponSystem)
  → Bind Event to OnTargetHit → Custom Event (HitInfo)
      score += HitInfo.Damage            (or 100 if HitInfo.bWeakPoint, etc.)
      bonus if HitInfo.bWasRicochet / HitInfo.Distance > 30   (Distance is in metres)
```

**Other useful dispatchers:**

| Dispatcher | Use for |
|---|---|
| `OnShotFired` | Accuracy %: hits ÷ shots |
| `OnAmmoChanged` | Their own ammo HUD |
| `OnWeaponChanged` | Their own weapon icon |
| `OnReloadStarted` / `OnReloadFinished` | Reload UI or audio |

**`bShowWeaponHUD`:**
- `true` (default): our slot bar, ammo, crosshair and messages are shown.
- `false`: use this if the team has its own HUD. Drive it from the dispatchers above. Messages from `ShowWeaponMessage` will then not be shown.

## 7. Ballistics mode: Arcade indoors, Realistic outdoors

Call this on the component from the level Blueprint, a trigger volume or the game mode:

```
WeaponSystem → SetBallisticsMode("Arcade")      // indoor range: slow, visible, droppy bullets (×0.25 speed)
WeaponSystem → SetBallisticsMode("Realistic")   // outdoor / long range: real velocities
```

Or set `bArcadeBallistics` on the component to choose the starting mode. Players can toggle with **B**. Remove that mapping from `IMC_Weapons` if the design shouldn't allow it.

Sights are re-zeroed automatically for each mode.

## 8. Quick test checklist after integrating

**Basics**
1. PIE: the HUD shows `1 Pistol 2 Assault Rifle 3 Sniper Rifle` and the pistol is visible lower-right.
2. LMB fires: ammo drops, a shell ejects, the target reacts, and `OnTargetHit` fires.
3. 1 / 2 / 3 switch guns. R reloads. B shows a message and the mode changes.

**Pickups and ricochet**

4. Look at a pickup: it highlights and the prompt appears. E swaps the gun.
5. A wall tagged `Metal`, shot at a shallow angle: the bullet bounces with a ricochet sound.

**Logs**

6. Output Log: no "Blueprint Runtime Error" and no "Accessed None".

---

## 9. Hands (currently OFF): findings and how to turn it on

### Current state
- `bDriveArmsAnimation = false` on both `AC_WeaponSystem` and the `WeaponSystem` component on `BP_FirstPersonCharacter`.
- Guns attach to the **camera rig** (`BP_WeaponInventory`, offset (30, 12, −12) from the camera). The arms keep the template's own animation.
- It looks clean, but the guns float: no hand holds them.

### What exists for hands mode
- **`AC_WeaponSystem.AttachWeapon`:**
  - It attaches the gun to socket `WeaponSocket_Pistol` / `WeaponSocket_Rifle` if the skeleton has them.
  - Otherwise it attaches to bone `hand_r`.
  - Either way it then applies the category offset (`PistolSocketOffset` / `RifleSocketOffset`) composed with the gun's own `GripLocation` / `GripRotation` from the DT.
- **`ApplyArmsAnimBP`** sets the arms mesh's AnimClass to `ABP_WeaponArms`.
- **`UpdateArmsAnim`** feeds it each frame:
  - `bRifle`
  - `LeftHandTarget` (from `BP_WeaponBase.GetLeftHandWorld`, which uses the DT's `LeftHandGrip`)
  - `LeftHandAlpha`
  - `KickOffset` / `KickRotation`
- **`PlayArmsAnim(Kind, Duration)`** plays `MM_Pistol_*` / `MM_Rifle_*` (Equip, Fire, Reload) through `DefaultSlot`, time-scaled to the gun's reload time or fire rate.
- **`ABP_WeaponArms` AnimGraph** (a copy of the template's `ABP_FP_Copy`):
  ```
  Copy Pose From Mesh
    → Layered Blend per Bone (clavicle_l, clavicle_r; mesh-space rotation)
        blend pose = Slot 'DefaultSlot' ← Blend Poses by Bool (bRifle: MF_Rifle_Idle_ADS / MF_Pistol_Idle_ADS)
    → Control Rig (CtrlRig_FPWarp)
    → Local→Component
    → Two Bone IK (hand_l, effector = LeftHandTarget in world space, joint target lowerarm_l, alpha LeftHandAlpha)
    → Modify Bone clavicle_r, clavicle_l (additive world translation = KickOffset)
    → Modify Bone hand_r (additive bone-space rotation = KickRotation)
    → Component→Local → Output
  ```

### The FPWarp finding (why it's off)
With hands mode on, PIE showed three problems:
1. The AnimBP **was** applied, but the arms looked **the same for pistol and rifle**.
2. The left hand did **not** visibly reach `LeftHandGrip`.
3. The guns sat about right, and their barrels pointed forward (rotation solved from the measured `hand_r` world rotation), but the hands weren't closed around the grips.

**Most likely cause:** the template's `CtrlRig_FPWarp` Control Rig runs *after* our pose override. It re-poses the arms for the first-person camera and overrides most of the layered idle pose.

**Not proven:** AnimBP variables can't be read through the MCP tools. The next step is a manual check in the AnimBP editor with **Pose Watch** on each node.

### What their character's AnimBP needs
If a teammate's character uses its own arms AnimBP, you either replace it with `ABP_WeaponArms` (which `ApplyArmsAnimBP` does automatically), or give theirs the same pieces:

- **Variables:** `bRifle` (bool), `LeftHandTarget` (Vector, world), `LeftHandAlpha` (float), `KickOffset` (Vector), `KickRotation` (Rotator). `UpdateArmsAnim` sets them by name.
- **Slot:** a `DefaultSlot` Slot node, for the montages.
- **Left-hand IK:** a Two Bone IK on `hand_l`, placed **after** any FP warp / Control Rig.
- **Skeleton:** the UE5 mannequin bone names (`hand_r`, `hand_l`, `lowerarm_l`, `clavicle_*`).

### How to switch hands mode on
1. Fix or verify `ABP_WeaponArms` first. Suggested order to try:
   - **a.** Move the `CtrlRig_FPWarp` node **before** the Layered Blend (warp the copied pose, then layer the weapon idle on top).
   - **b.** If that's still wrong, bypass FPWarp completely and compare.
   - **c.** Use Pose Watch on the Blend-by-Bool and IK nodes in PIE to confirm `bRifle` and `LeftHandTarget` change.
2. On the character's `WeaponSystem` component, set `bDriveArmsAnimation = true`. Optionally tag the arms SkeletalMeshComponent `WeaponArms`; if no component has the tag, the camera's attach parent is used.
3. **Optional (recommended): proper sockets.** On `SK_Mannequin`'s skeleton, add sockets `WeaponSocket_Pistol` and `WeaponSocket_Rifle` under `hand_r`.
   - This must be done **by hand** in the Skeleton editor; the tools can't add sockets.
   - Then set `PistolSocketOffset` / `RifleSocketOffset` to identity and tune the socket transforms with a preview mesh instead.
   - The skeleton file is approved for commit.
4. Compile, save one at a time, PIE.

### Per-gun grip tuning
- **Category offsets** (`AC_WeaponSystem` defaults) get each family roughly into `hand_r`. Current values:
  - Pistol: loc (−7.32, 0.64, 6.83), rot (−28.83, −172.54, −2.33).
  - Rifle: loc (7.56, 2.21, 10.9), rot (−27.94, −171.85, −1.07).
- **Per gun, in `DT_Weapons`** (all currently 0):
  - `GripLocation` / `GripRotation`: fine offset of that gun relative to the category offset, so the palm sits on the grip.
  - `LeftHandGrip`: where the left hand goes, **in the gun mesh's local space**. Examples: the handguard for rifles, under the grip for pistols.
- **Fast tuning loop:**
  1. PIE, equip the gun.
  2. In the Outliner, select the gun actor and move or rotate it live (the relative transform to the hand).
  3. Copy the values.
  4. Stop PIE.
  5. Put the difference into the DT row.
  6. Save the DT.
- **Rotation maths:** if you know the desired view-space orientation and the sampled `hand_r` world rotation, then
  `Q_relative = Q_hand⁻¹ · Q_desired`.
- **Check for clipping:** look down, aim, and reload with each of the 7 guns, and take screenshots.
