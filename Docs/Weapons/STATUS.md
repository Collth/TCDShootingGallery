# FINAL STATE (2026-12-01)

All weapons work is done on local branch `daksh-integration` (based on `origin/master` @ 1aa25b2). Hands are pending Nandini's characters (see HANDS_GUIDE_NANDINI.md).

- **Done:**
  - Integration into both ranges; recoil; ADS; attachments; PiP scopes with drop marks.
  - Wheel zoom; sway, bob and drift; Shift hold-breath; Enhanced Input crouch.
  - Cleanup (no debug lines or prints); full recompile with no warnings.
- **Hand-test items:** walk/turn/jump sway, Shift and Ctrl holds, wheel zoom, gamepad, and FPS (`stat fps`) in both ranges. The editor throttles when automated, so these can't be measured or held from automation.

# Weapons System — Status (as of 2026-12-01)

**Branch:** `daksh-weapons`

| Commit | What it contains |
|---|---|
| `bc2281b` | Weapons v1 (pistol, AR, sniper, HUD, crosshair, scope, hit markers) |
| `ea703f5` | 7 real guns, sound sets, audio fixes |
| `4e85850` | Prompt A: weapon table, pick from 7 guns |
| `2a8ff1a` | **Prompt B:** portable `AC_WeaponSystem`, data table, pickups, ballistics, recoil, shells, dispatchers. Hands WIP (camera fallback). |
| next | These docs |

## Done (tested in PIE)

### Prompt A
- Weapon table with all 7 guns and the attachments laid out.
- Look at a pickup + E to take it.
- Three carried slots (default Pistol / AR / Sniper) and the HUD slot bar.
- Crosshair styles (C) and the sniper scope overlay.

### Prompt B
**Portability**
- `AC_WeaponSystem` is the only thing a character needs. `BP_FirstPersonCharacter` uses it; its old Weapon child actor was removed.

**Data**
- `DT_Weapons` (7 rows) with `S_WeaponData` / `S_WeaponHitInfo`.
- All 7 guns spawn from the data table with no `REINST_` copies.

**Pickups**
- `BP_PickupBase` → `BP_WeaponPickup` / `BP_AttachmentPickup`. `BP_WeaponTable` only lays them out.
- Tested: the SMG was taken into slot 2, and the Silencer pickup shows "Attachments coming soon".

**Dispatchers**
- `OnShotFired`, `OnTargetHit(S_WeaponHitInfo)`, `OnWeaponChanged`, `OnAmmoChanged`, `OnReloadStarted`, `OnReloadFinished`.
- `BPI_Shootable.OnShot` now includes `HitInfo`.

**Ballistics**
- `BP_BallisticsManager`: 150 bullet slots, 1/240 s semi-implicit Euler, gravity + quadratic drag.
- Zeroing per gun, damage × max((v/v0)², 0.3), 3 s / 1500 m expiry.
- Tested: a pistol hit at 15 m landed at the predicted point.
- Arcade/Realistic toggle (B, `SetBallisticsMode`), tested: `VelocityScale` changes to 0.25.

**Recoil and spread**
- Recoil from momentum, with spring recovery. Verified: the pitch returns exactly to its start value.
- Spread bloom and decay.

**Ricochet, tracers, shells**
- Ricochet code: `PM_Metal` or the `Metal` tag, <35°, 60 % speed, max 2 bounces, ric_metal sound, `bWasRicochet`.
- Tracers with one instanced mesh (`bShowTracers`).
- Shell casings (pool of 30, 5 s, drop sound once). Sniper and shotgun eject on cycle. Ejection tested.

**Drop table:** calculated; see PHYSICS.md section 5.

### Hands decision
- **Switched off** (`bDriveArmsAnimation = false`) on 2026-12-01 at the user's request.
- Guns attach to the camera rig. Verified in PIE: clean view, firing works, no errors.

## Not done

**Hands (Prompt B Part 2)**
- `ABP_WeaponArms` doesn't visibly change between the pistol and rifle poses, and the left-hand IK doesn't reach the grip. Suspected cause: `CtrlRig_FPWarp` runs after our pose.
- Per-gun `GripLocation` / `GripRotation` / `LeftHandGrip` are all 0.
- No per-gun hand screenshots.
- No skeleton sockets: they must be added by hand, so the system falls back to `hand_r`.
- See INTEGRATION.md section 9.

**Other Prompt B leftovers**
- The crosshair doesn't widen with spread yet: `WBP_Crosshair` should read `GetCurrentWeapon().CurrentSpread`.
- Ricochet hasn't been tested in PIE yet. Plan: tag a wall `Metal` **in PIE only** (never save the level), then shoot it at a shallow angle.
- Tracer and shell visuals haven't been checked by eye (tracers draw; shells eject).

**Prompt C (not started)**
- **ADS:**
  - About a 0.15 s transition into aim, lower look sensitivity, crosshair hidden.
  - Recoil and spread −30 % while aiming.
- **Attachments:**
  - `SetSight` / `SetSilencer` / `SetGrip` / `SetFlashlight` on the gun.
  - Compatibility from the DT (`SilencerType`, `MaxSightLevel`, `DefaultSight`, `bAllowsGrip`, `bAllowsFlashlight`).
  - Keys T / U / G / L and D-pad Up/Down.
  - Pickups should say "Not compatible with <gun>" when a part doesn't fit.
  - Mount points already exist on `BP_WeaponBase`: `SightMount`, `MuzzleMount`, `UnderMount`.
  - The silenced fire cues already exist.
- **PiP scope:**
  - SceneCapture 512×512 with drop marks and mouse-wheel zoom.
  - P toggles a fallback to the overlay scope.
  - Report the FPS cost on the GTX 1650 Ti.

**Then:** a combined control list and a test checklist. The INTEGRATION.md in this folder is the first version.

## Known issues

1. **`BP_WobbleTarget` (teammate file):** must be re-saved by its owner after pulling, because `BPI_Shootable.OnShot` changed. It was re-saved locally on this machine and is **never committed** from this branch.
2. **Sound data lives in two places:** `BuildWeaponAudio.py` writes sounds to the gun Blueprints, but the `DT_Weapons` sound columns override them at spawn. If you change a gun's sound, change the DT too. (Improvement: have the script fill the DT.)
3. **`SC_Ricochet`:** an old, unreferenced cue in `Audio/Cues`. It can be removed after a referencer check.
4. **Placeholder mesh:** `BP_WeaponBase` still has `SM_Cube` (LevelPrototyping) as its placeholder gun mesh. This is a small outside dependency.
5. **`AC_WeaponSystem` hard-references the `MM_Pistol_*` / `MM_Rifle_*` montages** in `Content/Characters/Mannequins`, even though hands mode is off.
6. **Data table cells:** the ones referencing a Blueprint class can go stale (show `REINST_…`) after heavy Blueprint recompiles. Refill them (see "Lessons learned").
7. **Old hitscan path:** `BP_WeaponBase.FireTrace` is kept as a fallback when no `AC_WeaponSystem` is found. Ballistics features (drop, ricochet, tracers) apply only with the component.

## Next steps (in order)

1. **Decide on hands:** fix `ABP_WeaponArms` (move or bypass FPWarp, check with Pose Watch) or leave the camera fallback. If fixing, tune the grips per gun and take screenshots of all 7.
2. **Finish the Prompt B leftovers:** crosshair spread, the PIE ricochet test, a visual check of tracers and shells.
3. **Prompt C:** ADS → attachments → PiP scope. After each one: compile, save one at a time, PIE, then commit and push.
4. **Final pass:** update this folder (STATUS, INTEGRATION, README controls) and write the combined test checklist.

## Lessons learned (read before touching the editor)

### Saving and timing
- **Save one asset at a time.** Bulk saves were unreliable with the MCP tools and made failures hard to pin down.
- **Never save during PIE.** It can save PIE-modified or transient state, or fail. Always `StopPIE`, then check `IsPIERunning == false`, then save.
- **The 2-minute rule:** if an editor or MCP call hangs for more than 2 minutes, stop and report. Don't stack more calls on a frozen editor.

### Audio
- **Random Sound Cue crash:**
  - **What happened:** playing a cue with a **Random** node (`SCue_ShellDrop`, `SCue_Ricochet`) in the **same editor session that built it with Python** crashed the editor ("Array index out of bounds … into an array of size 0").
  - **Why:** the Random node's internal "already used" list is filled only when the cue is loaded from disk.
  - **What didn't help:** `randomize_without_replacement = False`.
  - **The fix:** after running `BuildWeaponAudio.py`, **save the cues, restart the editor**, then play them.
  - It first appeared when six sounds were played at once, which is also why the rule is to play only one sound at a time.
- **Silent weapons bug:**
  - `BP_FirstPersonCharacter` kept an old copy of the inventory with `WeaponVolume = 0` (made before the variable existed), so the sound mix muted every weapon.
  - **Fix:** the value was corrected. The lesson is that stale component or child-actor instance values on a character can override Blueprint defaults.

### Data table and Blueprint stale classes
- **`REINST_` guns:**
  - **What happened:** `S_WeaponData.WeaponClass` was first an **object** reference. After recompiles the DT held stale default objects, and spawning gave `REINST_BP_AR_C` copies.
  - **Fix:**
    - The user changed the field to a **Class** reference.
    - The cells were refilled with editor Python (`DataTableFunctionLibrary` export → fix → fill from JSON).
    - The class goes straight into `SpawnActor`.
- **Struct fields had to be made by hand:**
  - Neither the MCP tools nor editor Python can add members to a Blueprint struct (`UserDefinedStruct`).
  - The user added these by hand from a list:
    - all of `S_WeaponData` and `S_WeaponHitInfo`
    - the later fields `WeaponClass` (as Class), `bAutomatic`, `bReloadOneAtATime` and `bUsesScope`
  - Prompt C may need new fields (e.g. attachment offsets). Give the user an exact list: name, type, default.

### Graph editing (DSL)
- **Name collisions:** function names that match engine functions or variable getters silently bind to the wrong node, as with `SetFocus`, `Deactivate`, `GetSystem` and `Refresh`. Use unique names.
- **`IsValid`:** inside an expression it cuts off the rest of the graph. Use the two-branch form, or a helper function.
- **`Pawn|GetControlRotation`** needs a Controller target.

### Actors and level
- **Child actors in PIE** lose per-instance properties. Pass data through ComponentTags.
- **The level is a test level.** Don't place or save anything in it. The only level file this branch commits is the weapon table's external actor, which already existed.

### Testing
PIE input testing via MCP:
1. Close the Message Log if it pops up.
2. Middle-click the viewport.
3. Then `PressKey`. `LeftMouseButton` fires.
4. Start PIE with a start transform to aim at a target.
