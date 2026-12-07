# Weapons System — Architecture

Every path below is relative to `Content/Weapons/` (`/Game/Weapons/` in Unreal), unless it starts with `Content/`.

## 1. The big picture

```
Any Character (the player is BP_MixamoCharacter; BP_FirstPersonCharacter also has one, unused)
 └─ AC_WeaponSystem  (ActorComponent, the ONLY thing you add)
      │  BeginPlay: finds Camera + Arms mesh, spawns the rig, attaches it to the camera at (30, 12, -12)
      │  Tick: recoil spring, viewmodel kick, spread decay
      │  Owns: dispatchers, toggles, ballistics mode, recoil maths
      ▼
    BP_WeaponInventory  ("the rig", an Actor attached to the camera)
      │  Spawns the guns from DT_Weapons, keeps the 3 carried slots, adds IMC_Weapons,
      │  creates the HUD widgets, does the pickup look-trace + E/A interaction
      ▼
    BP_WeaponBase children (BP_Pistol, BP_AR, …)   ← one actor per carried gun
      │  ApplyWeaponData(row) copies every DT column into variables
      │  Fire → FireBallistic → asks the manager for the zero angle, then FireBullet per pellet
      ▼
    BP_BallisticsManager  (one per world, auto-spawned by AC_WeaponSystem.GetBallistics)
         150 bullet slots (no actor per bullet), 1/240 s steps, line trace per step,
         ricochet / damage → calls the gun's HandleImpact → BPI_Shootable.OnShot on the target
                                                         → AC_WeaponSystem.NotifyTargetHit → OnTargetHit
         also: tracer instanced mesh, shell casing pool (BP_ShellCasing)

Pickups (independent of the above):
    BP_WeaponTable ── lays out ──► BP_WeaponPickup / BP_AttachmentPickup (children of BP_PickupBase)
    The rig's look-trace finds a pickup → prompt → E → pickup.Interact(System) → System.TakeWeaponFromRow(Row)
```

## 2. Every asset

### Blueprints/
| Asset | What it does |
|---|---|
| `AC_WeaponSystem` | **The portable entry point.** An ActorComponent you add to a character. It:<br>• finds the camera and arms<br>• spawns the rig<br>• owns the dispatchers, toggles and recoil<br>• gives other systems their access to ballistics |
| `BP_WeaponInventory` | The rig: an Actor attached to the camera. It:<br>• spawns the guns from the data table<br>• keeps the 3 carried slots and switches between them<br>• adds `IMC_Weapons` and builds the HUD<br>• runs the pickup look-trace and the prompt |
| `BP_WeaponBase` | Parent of every gun. Handles:<br>• fire (semi, auto, burst, pellets) and reload<br>• the ballistic fire path, bloom and shell eject<br>• impact handling and sounds<br>• the old hitscan fallback |
| `BP_Pistol`, `BP_Revolver`, `BP_AR`, `BP_SMG`, `BP_Bullpup`, `BP_Shotgun`, `BP_Sniper` | Children of `BP_WeaponBase`. They hold sound defaults written by the audio script. Their stats come from `DT_Weapons` at spawn time. |
| `BP_BallisticsManager` | Simulates every live bullet as entries in arrays. Also handles:<br>• ricochet<br>• damage scaling<br>• tracers (one instanced mesh)<br>• the shell-casing pool<br>• the Arcade/Realistic velocity scale |
| `BP_ShellCasing` | A small physics brass cylinder. Plays `ShellDropSound` once on its first hit and lives 5 s. |
| `BP_HitMarker` | A small glowing sphere spawned at hit points (`M_HitGlow`). |
| `BPI_Shootable` | Interface for targets: `OnShot(HitResult, Damage, HitInfo: S_WeaponHitInfo)`. |
| `BP_WeaponTable` | **Layout only.** Its construction script reads the `DT_Weapons` rows and adds a `BP_WeaponPickup` child actor for each, plus attachment pickups. The row name goes into the ChildActorComponent's tags. |
| `Pickups/BP_PickupBase` | Shared pickup. Components:<br>• Stand<br>• DisplayMesh<br>• InteractBox (Camera channel only)<br>• Name and Stats labels<br><br>Functions: `BuildDisplay`, `GetPrompt`, `Interact(System)`, `SetHighlighted`. It has no Tick. |
| `Pickups/BP_WeaponPickup` | Has a `RowName`. Shows the gun and its stats. `Interact` calls `System.TakeWeaponFromRow`. |
| `Pickups/BP_AttachmentPickup` | Has an `AttachmentName` (Silencer, Scope_1..3, Grip, Flashlight). `Interact` currently shows "Attachments coming soon" (Prompt C). |

### Data/
| Asset | What it does |
|---|---|
| `S_WeaponData` | Row struct for `DT_Weapons`. **Hand-made by the user.** Tools can't add struct members. |
| `S_WeaponHitInfo` | Payload of `OnTargetHit` and `BPI_Shootable.OnShot`. Hand-made. |
| `DT_Weapons` | 7 rows: Pistol, Revolver, AR, SMG, Bullpup, Shotgun, Sniper. **This is the single source of gun stats.** |

### Anims/
| Asset | What it does |
|---|---|
| `ABP_WeaponArms` | **Work in progress, switched off.** An arms AnimBP, copied from the template's `ABP_FP_Copy`, with a pistol/rifle idle layer, a montage slot, left-hand two-bone IK and viewmodel kick. Used only when `bDriveArmsAnimation = true`. INTEGRATION.md → Hands explains why it's off. |

### Input/
| Asset | What it does |
|---|---|
| `IA_Fire`, `IA_Aim`, `IA_Reload`, `IA_Weapon1/2/3`, `IA_NextWeapon`, `IA_PrevWeapon`, `IA_CycleCrosshair`, `IA_ToggleBallistics` | Weapon actions |
| `IA_Interact` | Take a pickup |
| `IMC_Weapons` | Maps all the weapon actions. Added at runtime by the rig. |
| `IMC_WeaponTable` | Maps E / gamepad A to `IA_Interact`. Added at priority 2 only while a pickup is focused. |

### UI/
| Asset | What it does |
|---|---|
| `WBP_HUD` | Slot bar (1/2/3), gun name, ammo, message line |
| `WBP_Crosshair` | Crosshair with switchable styles (C key). Hit-marker feedback. |
| `WBP_SniperScope` | Simple full-screen scope overlay used by the sniper while aiming. The PiP scope is Prompt C. |
| `WBP_InteractPrompt` | "E / A – Take X" prompt |

### Materials/
| Asset | What it does |
|---|---|
| `M_Tracer` | Unlit emissive material for the tracer instanced mesh |
| `M_Brass` | Material instance for shell casings |
| `M_HitGlow` | Hit marker glow |
| `M_ItemHighlight` | Highlight on the focused pickup |
| `M_TableSurface`, `MI_TableWood`, `MI_TableStand` | Look of the weapon table and pickup stands |
| `PM_Metal` | **Physical material.** Surfaces using it, or tagged `Metal`, can ricochet bullets. |

### Meshes/
| Asset | What it does |
|---|---|
| `Guns/Pistol_1`, `Revolver_1`, `AssaultRifle_1`, `SubmachineGun_1`, `Bullpup_1`, `Shotgun_1`, `SniperRifle_1` | Gun static meshes (FBX imports) |
| `Guns/*` material instances (Black, Black2, DarkMetal, DarkWood, Glass, Green, Grey, LightMetal, Main, MainDark, MainLight, Metal, Wood) | Their material instances |
| `Attachments/Scope_1..3`, `Silencer_Short`, `Silencer_long`, `Grip`, `Flashlight` | Attachment meshes, plus their material instances |

### Audio/
| Asset | What it does |
|---|---|
| 52 SoundWaves | Raw sounds: fire, reload parts, dry fire, deploy, bolt, pump, ricochet, shell drop, hit, headshot, zoom |
| `Cues/SCue_<Gun>_Fire`, `_FireSilenced`, `_Reload` | Built by the Python script (see section 7) |
| `Cues/SCue_Sniper_Bolt`, `SCue_Shotgun_Pump` | Timed cycle sounds |
| `Cues/SCue_ShellDrop` | Random shell-drop sound |
| `Cues/SCue_Ricochet` | Random ricochet sound, with attenuation and concurrency |
| `Cues/SC_Ricochet` | Old cue. **Nothing references it.** Safe to delete later; check referencers first. |
| `SC_Weapons` | Sound class |
| `SMix_Weapons` | Sound mix; weapon volume goes through it |
| `ATT_WeaponImpact` | 3D attenuation: full volume within 4 m, fading over 40 m |
| `CONC_WeaponImpact` | Concurrency: max 6, stop oldest |

### Python/
| Asset | What it does |
|---|---|
| `BuildWeaponAudio.py` | Builds the sound class, mix, attenuation, concurrency and all cues, and assigns sounds to the gun Blueprints. See section 7. |

## 3. AC_WeaponSystem in detail

### Settings (instance-editable on the component)
| Variable | Default | Meaning |
|---|---|---|
| `WeaponTable` | `DT_Weapons` | Data table to use |
| `bShowWeaponHUD` | true | Create `WBP_HUD` and `WBP_Crosshair`. Turn off if the team has its own HUD. |
| `bAttachToHand` | false | Guns attach to `WeaponSocket_*` / `hand_r` instead of the camera rig |
| `bDriveArmsAnimation` | false | Apply `ABP_WeaponArms` to the arms (only needed if the character's own AnimBP has no weapon pose) |
| `bShowTracers` | true | Draw bullet tracers |
| `bArcadeBallistics` | false | Start in Arcade mode (velocity ×0.25) |
| `ArmsTag` | `WeaponArms` | A SkeletalMeshComponent with this tag is used as the arms. Otherwise the camera's attach parent is used. |
| `HandBone` | `hand_r` | Fallback attach bone when the sockets don't exist |
| `PistolSocketName` / `RifleSocketName` | `WeaponSocket_Pistol` / `WeaponSocket_Rifle` | Used automatically if they exist on the skeleton |
| `PistolSocketOffset` / `RifleSocketOffset` | Pistol: loc (−7.32, 0.64, 6.83), rot (P −28.83, Y −172.54, R −2.33)<br>Rifle: loc (7.56, 2.21, 10.9), rot (P −27.94, Y −171.85, R −1.07) | Offset per category from `hand_r` (hands mode only) |
| `RecoilScale` | 1 | Global multiplier on recoil |
| `SpringOmega` | 11 | Recoil spring stiffness (rad/s) |
| `SpringZeta` | 0.9 | Recoil spring damping ratio (just under critical) |
| `SpreadRecoverRate` | 6 | How fast spread bloom decays (degrees per second) |
| `KickPerSpeed` | 1 | How much the viewmodel kicks per m/s of gun recoil speed |

**Runtime state:** `Camera`, `Arms`, `Rig`, `Ballistics`, `RecoilOffset`, `RecoilVel`, `LastPitch`, `LastApplied`, `KickAmount`, `KickVel`, `CurPitch`, `NewOffset`.

### Public functions (call these from other Blueprints)
| Function | Meaning |
|---|---|
| `TakeWeaponFromRow(RowName)` | Give the player the gun from that `DT_Weapons` row. It replaces the gun in the matching slot. |
| `EquipWeaponSlot(Index)` | Equip slot 0, 1 or 2 |
| `GetCurrentWeapon()` | Returns the equipped `BP_WeaponBase` |
| `ShowWeaponMessage(Text)` | Show a message on the weapon HUD |
| `GetBallistics()` | Returns the world's `BP_BallisticsManager`, spawning it if needed |
| `SetBallisticsMode(Name)` | `"Realistic"` or `"Arcade"` |
| `ToggleBallisticsMode()` | Same as pressing B |
| `AttachWeapon(Weapon)` | Hands mode: attach the gun to a socket or `hand_r` plus its offset. Otherwise attach it to the rig. |
| `FindArms`, `GetHandAttachment`, `ApplyArmsAnimBP`, `UpdateArmsAnim`, `PlayArmsAnim(Kind, Duration)`, `PlaySeqOnArms(Seq, Duration)` | Hands mode internals. `PlaySeqOnArms` uses `PlaySlotAnimationAsDynamicMontage` on `DefaultSlot`. |
| `ApplyRecoil(...)`, `UpdateRecoil(dt)` | Recoil maths (see PHYSICS.md) |
| `NotifyShotFired`, `NotifyTargetHit`, `NotifyWeaponChanged`, `NotifyAmmoChanged`, `NotifyReloadStarted`, `NotifyReloadFinished` | Internal: the guns call these and they broadcast the dispatchers |

### Event dispatchers (bind to these)
| Dispatcher | When it fires | Payload |
|---|---|---|
| `OnShotFired` | Every trigger pull that fires | Weapon |
| `OnTargetHit` | A bullet hits anything that was traced | `S_WeaponHitInfo` |
| `OnWeaponChanged` | A different slot is equipped, or a gun is taken | Weapon |
| `OnAmmoChanged` | After a shot or a reload | Ammo, mag size |
| `OnReloadStarted` | Reload begins | Weapon |
| `OnReloadFinished` | Reload completes | Weapon |

To see the exact parameter names, open `AC_WeaponSystem` → My Blueprint → Event Dispatchers.

### S_WeaponHitInfo
| Field | Meaning |
|---|---|
| `Target` | The actor that was hit |
| `Damage` | Final damage after speed falloff and the weak-point multiplier |
| `Distance` | Straight-line distance from the muzzle to the hit, in **metres** |
| `ImpactSpeed` | Speed at impact, in **m/s** |
| `bWeakPoint` | True if the hit counted as a weak point (×2 damage) |
| `bWasRicochet` | True if the bullet bounced at least once before this hit |
| `WeaponName` | Display name of the gun that fired it |
| `HitLocation` | World location of the hit |

## 4. BP_WeaponInventory (the rig)

- **Main variables:**
  - `System` (owner `AC_WeaponSystem`) and `WeaponTable`.
  - `Weapons` (spawned guns) and `CarriedSlots`: row indices, default `[0, 2, 6]` = Pistol, AR, Sniper.
  - `CurrentSlot` and `CurrentIndex`.
  - `FocusedPickup` and `PromptWidget`.
  - `bInteractInputActive`, `InteractRange` (250 cm) and `InteractIgnore`.
  - `WeaponVolume` (1.0, applied through `SMix_Weapons`).
- **Functions:**
  - Spawning: `SpawnWeapons` → `SpawnFromTable` → `AddWeapon`. `AddWeapon` attaches to the hand in hands mode, otherwise via `AttachToRig`.
  - Setup: `InitCarriedSlots`, `CreateHUD` / `CreateHUDWidgets`, `EquipIndex`, `NotifyEquipped`.
  - Interaction: `UpdateInteraction` (Tick), `FocusPickup`, `UnhighlightPickup`, `SetInteractInput`, `EnsurePromptWidget`, `Interact`, `TakeWeaponByRow`.
  - Other: `ShowMessage`, `ToggleBallistics`.
- **Pickup trace:** a line trace on the **Camera** channel (TraceTypeQuery2), 250 cm from the camera, ignoring the owner and all guns. Pickup boxes block only the Camera channel, so bullets (Visibility channel) pass through them.

## 5. BP_WeaponBase (each gun)

- **Variables:**
  - Identity: `RowName`, `WeaponName`, `WeaponCategory`.
  - Stats: `Damage`, `FireRate`, `ReloadTime`, `Range`, `MagSize`, `Ammo`, `BurstCount`, `BurstInterval`, `PelletCount`, `SpreadAngle`, `ZoomFOV`.
  - Ballistics: `MuzzleVelocity`, `BulletMass`, `BulletDiameter`, `DragCoefficient`, `ZeroDistance`.
  - Recoil: `GunMass`, `PropellantFactor`, `RecoilPitch`, `RecoilYawMin` / `RecoilYawMax`, `SpreadBloomPerShot`, `MaxSpread`, `CurrentSpread`.
  - Hands: `GripLocation`, `GripRotation`, `LeftHandGrip`.
  - Attachments: `SilencerType`, `MaxSightLevel`, `DefaultSight`, `bAllowsGrip`, `bAllowsFlashlight`.
  - Flags: `bAutomatic`, `bReloadOneAtATime`, `bUsesScope`, `bEjectOnCycle`.
  - Sounds: `FireSound`, `SilencedFireSound`, `ReloadSound`, `ReloadEndSound`, `EquipSound`, `EmptySound`, `CycleSound`, `ZoomSound`, `HitSound`, `WeakPointHitSound`, `MissSound`, `ShellDropSound`.
- **Components:** `GunMesh` (default `SM_Cube`, replaced from the DT at spawn), `Muzzle`, `SightMount`, `MuzzleMount`, `UnderMount`.
- **Key functions:**
  - `ApplyWeaponData(Data, InRowName)` breaks every `S_WeaponData` pin into the variables above, sets the mesh, and fills the magazine.
  - `Fire` uses `FireBallistic(Sys)` when an `AC_WeaponSystem` is found. Otherwise it uses the legacy hitscan `FireTrace`, so a gun still works without the component.
  - `FireBallistic` gets the camera start and direction, asks the manager for the zero angle, adds random spread inside a cone, calls `FireBullet` once per pellet, then applies bloom and recoil, ejects a shell, and fires the notifies.
  - `HandleImpact(Hit, Damage, HitInfo, bWeak)` spawns the hit marker, calls `BPI_Shootable.OnShot` on the target, plays the hit sound, and calls `NotifyTargetHit`.
  - `EjectShell`, `GetLeftHandWorld` (the gun's world transform applied to `LeftHandGrip`, for IK), `ResolveWeaponSystem` (owner → `GetComponentByClass(AC_WeaponSystem)`), `SetFirstPersonView`, `StartReload` / `FinishReload`.
- **Important:** `DT_Weapons` values **override** the child Blueprint defaults at spawn, sounds included. Change stats in the data table, not in `BP_AR` and the other child Blueprints.

## 6. BP_BallisticsManager

- **Slot arrays (150 entries each):**
  - `S_Active`, `S_Pos`, `S_Vel`, `S_Age`, `S_Dist`, `S_Bounces`.
  - `S_KDrag`, `S_MuzzleSpeed`, `S_BaseDamage`, `S_Ricocheted`.
  - `S_StartPos`, `S_Weapon`.
  - New bullets fill slots as a ring buffer; when all 150 are live, the oldest is overwritten.
- **Settings:**

  | Setting | Value |
  |---|---|
  | `SubstepDt` | 1/240 s |
  | `MaxSubstepsPerFrame` | 12 |
  | `MaxLife` | 3 s |
  | `MaxDistance` | 150000 cm (1500 m) |
  | `Gravity` | −980 cm/s² |
  | `AirDensity` | 1.225 kg/m³ |
  | `RicochetMaxAngle` | 35° |
  | `RicochetSpeedKeep` | 0.6 |
  | `MaxBounces` | 2 |
  | `MinDamageFactor` | 0.3 |
  | `VelocityScale` | 1, or 0.25 in Arcade |
  | `TracerLength` | 120 |
  | `MaxBullets` | 150 |
  | `MaxShells` | 30 |
  | `MetalMaterial` | `PM_Metal` |
  | `RicochetSound` | `ric_metal-1` |

- **Functions:**
  - Setup and firing: `InitSlots`, `KFor` (drag constant), `FireBullet`, `ComputeZeroAngle`.
  - Simulation: `StepAll`, `StepBullet`, `HandleHit`, `KillBullet`, `UpdateTracers`.
  - Other: `SetArcade`, `SpawnShell`, `DestroyShell`.
- **Tick:** adds the frame time to an accumulator, then runs up to 12 fixed steps.
- **Each step:** one `LineTraceByChannel` (Visibility) from the old position to the new one, ignoring the firing gun and its owner.
- **Tracers:** hidden until the bullet has travelled 300 cm, so they don't block the view at the muzzle.

## 7. Python audio builder

- **File:** `Content/Weapons/Python/BuildWeaponAudio.py`.
- **What it does** (it is safe to run repeatedly):
  1. Gets or creates `SC_Weapons`, `SMix_Weapons`, `ATT_WeaponImpact` and `CONC_WeaponImpact`.
  2. **Deletes and recreates** every cue listed in `CUE_DEFS` and `IMPACT_CUES`. Cue trees are written as small tuples: `wave` / `mod` (pitch range) / `rand` / `mix` / `delay`. `seq(...)` makes timed sequences, e.g. reload parts spread across the reload time.
  3. Routes every wave through `SC_Weapons`. The hit and headshot waves become 3D.
  4. Writes sound defaults onto each gun Blueprint's class default object and compiles it.
  5. **Does not save.** It logs a `to_save` list (log prefix `MCPAUD`).
- **How to re-run:**
  1. Stop PIE.
  2. In the editor's **Cmd** box, type:
     `py "D:/Projects/TCDShootingGallery/Content/Weapons/Python/BuildWeaponAudio.py"`
     (use your own project path).
  3. Save every asset in the logged `to_save` list **one at a time.**
  4. **Restart the editor before playing any cue with a Random node** (`SCue_ShellDrop`, `SCue_Ricochet`). A Random node built in the same editor session crashes on first play; loading the cues from disk fixes it.
- **Caveat:** the script writes sounds to the gun Blueprints, but at spawn `ApplyWeaponData` overwrites them with the `DT_Weapons` sound columns. If you change which sound a gun uses, **update the DT row as well.** A future improvement is to make the script write the DT sound columns too.

## 8. DT_Weapons / S_WeaponData columns

| Group | Columns |
|---|---|
| Identity | `WeaponName`, `WeaponCategory` (Pistol / Rifle — decides the socket and anim set), `WeaponClass` (**Class** reference to e.g. `BP_AR`), gun mesh |
| Stats | `Damage`, `FireRate` (shots per second), `ReloadTime`, `Range`, `MagSize`, `BurstCount`, `BurstInterval`, `PelletCount`, `SpreadAngle`, `ZoomFOV` |
| Flags | `bAutomatic`, `bReloadOneAtATime`, `bUsesScope`, `bEjectOnCycle` |
| Ballistics | `MuzzleVelocity` (m/s), `BulletMass` (g), `BulletDiameter` (mm), `DragCoefficient`, `ZeroDistance` (m) |
| Recoil | `GunMass` (kg), `PropellantFactor`, `RecoilPitch`, `RecoilYawMin`, `RecoilYawMax`, `SpreadBloomPerShot` (°), `MaxSpread` (°) |
| Hands | `GripLocation`, `GripRotation`, `LeftHandGrip` (**all still 0**) |
| Attachments | `SilencerType` (None / Short / Long), `MaxSightLevel`, `DefaultSight`, `bAllowsGrip`, `bAllowsFlashlight` |
| Sounds | `FireSound`, `SilencedFireSound`, `ReloadSound`, `ReloadEndSound`, `EquipSound`, `EmptySound`, `CycleSound`, `ZoomSound` |

For the per-gun values, see PHYSICS.md section 6.

**Editing tips:**
- If a `WeaponClass` cell ever shows a `REINST_…` class, refill it with the real class.
- Class references can be refilled in bulk with editor Python: `DataTableFunctionLibrary` export to JSON, edit, fill from JSON.


## 9. Additions after the first integration (ADS, attachments, scope, sway, crouch)

### New and changed assets
| Asset | What it does |
|---|---|
| `Blueprints/BP_TargetKnock` | Spawned on a hit on a `Target`-tagged actor. It wobbles every actor sharing its `TGroupN` tag about the body base for `KnockTime` (1.4 s). It ticks in PostUpdateWork, so it works on top of Level Sequence movement. |
| `Materials/RT_Scope` | 512×512 RGBA8 render target for the picture-in-picture scope |
| `Materials/M_ScopeLens` | Unlit, masked lens material (one Custom HLSL node). Shows the RT image, a thin crosshair with thick outer posts, red drop marks (`Drop100`/`Drop200`/`Drop300`, as UV offsets) and a round vignette. |
| `Input/IA_CycleSight`, `IA_ToggleSilencer`, `IA_ToggleGrip`, `IA_ToggleFlashlight`, `IA_ScopeZoom` (Axis1D), `IA_TogglePiP`, `IA_Crouch` | New actions, mapped in `IMC_Weapons` |
| `Input/IMC_ADSLook` | Added while aiming: Mouse2D → `IA_MouseLook` and gamepad right stick → `IA_Look`, both with Scalar 0.55 |

### BP_WeaponBase additions
- **Components:**
  - `SightMesh` (on `SightMount`), `SilencerMesh` (on `MuzzleMount`), `GripMesh` and `FlashMesh` (on `UnderMount`).
  - `FlashLight`: spot light, no shadows.
  - `ScopeCapture`: SceneCapture2D on `SightMount` at the objective, writing `RT_Scope`, capture off by default. Show flags off: Bloom, MotionBlur, AO, Lumen GI, Lumen reflections, SSR, LensFlares.
  - `ScopeLens`: a 4 cm plane with `M_ScopeLens` at the eyepiece.
- **State variables:** `SightLevel` (0 iron, 1 = 1.5x, 2 = 2-4x, 3 = 4-8x), `bSilenced`, `bHasGrip`, `bFlashOn`, `ScopeZoomIndex`, `IronSightZ`, `ScopeSightZ`, `EjectPort`, `bEjectsShells`, `ShotDir`, `ShotCone`.
- **Attachment functions:** `ApplyAttachments`, `InitAttachments` (called at the end of `ApplyWeaponData`; sniper starts with `DefaultSight` 3), `SetSight`, `SetSilencerOn`, `SetGripOn`, `SetFlashOn`. The setters return false if the data table says the part isn't compatible.
- **Getters:** `GetRecoilMult`, `GetSpreadMult`, `GetSightPoint`, `GetScopeMag`.
- **Other:** `HandleImpact` now counts `Target`-tagged actors as hits (`CountTargetHit`, `KnockRangeTarget`).

### AC_WeaponSystem additions
- **ADS:**
  - `UpdateADS`: AimAlpha blend over 0.15 s; rig moves from `HipLoc` to put `GetSightPoint` on the view axis; FOV blend; PiP on/off.
  - `FovForMag`.
  - `UpdateScope` / `DisableOldScope`: capture only while scoped and aiming.
  - `UpdateDropMarks`: drop angles from `BP_BallisticsManager.ComputeDropAngle` → lens UV offsets.
  - `UpdateADSLook`: adds or removes `IMC_ADSLook`.
- **Attachments:**
  - `CycleSight`, `ToggleSilencer`, `ToggleGrip`, `ToggleFlashlight`, `ApplyAttachmentByName` (pickups; toggles), `ScopeZoomStep` (one step per wheel event, "4x" message, zoom sound), `TogglePiP`.
  - `GetAttachmentText` (HUD line), `SightName`.
- **Recoil:** `ApplyRecoil` now multiplies by the gun's `GetRecoilMult` (aim 0.7, grip 0.75). `UpdateViewKick` moves the rig by `KickAmount` + `SwayLoc` / `SwayRot` (camera mode only).
- **Sway:**
  - `UpdateSway` / `UpdateSway2`: walk bob, look sway, jump/land and breathing into one spring.
  - `UpdateBreathCrouch`: scoped drift on the control rotation; Shift hold-breath; crouch.
  - `UpdateCrouch`, `CrouchCam` (smooth camera on capsule change), `SetCrouchHeld` (from `IA_Crouch`).
- **Level mode:** `ApplyLevelBallisticsMode` (Arcade if the level name is in `ArcadeLevelNames`).

### BP_WeaponInventory additions
- Input wrappers `InvCycleSight`, `InvToggleSilencer`, `InvToggleGrip`, `InvToggleFlashlight`, `InvTogglePiP`, `InvScopeZoom`, `InvCrouch`, wired to the new Enhanced Input events.
- `AttachToRig`.

### UI
| Widget | Change |
|---|---|
| `WBP_HUD` | New `AttachText` line under the gun name |
| `WBP_Crosshair` | Arms move apart by (SpreadAngle + CurrentSpread)/2 × `SpreadPixelsPerDegree` (12). Hidden while aiming, except with the 1.5x sight (red dot). |
| `WBP_SniperScope` | Overlay only when aiming a 2-4x/4-8x scope with PiP turned off |

### Tick order (AC_WeaponSystem)
UpdateRecoil → UpdateArmsAnim → UpdateADS → UpdateSway → UpdateBreathCrouch → CrouchCam → UpdateViewKick → spread decay.

## 10. Polish pass (2026-12-07)

### New and changed assets
| Asset | What it does |
|---|---|
| `Materials/M_MuzzleFlash` | Unlit, additive, two-sided star flash (one Custom HLSL node, no textures). Brightness from Custom Primitive Data [0]. Built by `Python/BuildMuzzleFlash.py` (re-runnable, does not save). |
| `Python/BuildMuzzleFlash.py` | Builds `M_MuzzleFlash`. Run from the Cmd box with PIE stopped, then save the material. |

### BP_WeaponBase
- **Components:** `MuzzleFlash` (engine Plane, `M_MuzzleFlash`, no collision or shadows, hidden) and `MuzzleLight` (point light, 600 cd, 3.5 m, no shadows, no indirect, hidden), both on `Muzzle`.
- `ShowMuzzleFlash`: called from `Fire`. Shows both for 0.05 s (timer → `HideMuzzleFlash`). Size ×1.6 when `PelletCount > 1` or `Damage >= 50` (shotgun, revolver, sniper), ×0.35 and dimmer when silenced, ±15% random size.
- **Pellet merging:** `CountTargetHit` calls `AddPelletHit` when `PelletCount > 1`. It collects hits per target in `PendingPelletHits` (damage summed, weak point / ricochet OR-ed) and plays one hit sound per target. `FlushPelletHits` runs 0.25 s after the blast's first hit and calls `NotifyTargetHit` once per target. Targets already reported go into `ReportedPelletTargets`, so late pellets are ignored. A new blast is detected through `LastFireTime` (`PelletBlastTime`).

### AC_WeaponSystem
- `PlaySeqOnArms` only plays when `bDriveArmsAnimation` is true and divides by `max(Duration, 0.001)`. This removed the "Divide by zero" warning on every shot and weapon switch, and stops UE5-mannequin montages being sent to other characters' arms.
- `UpdateSway2` divides by `max(SwMassF, 0.1)`; `SwMassF` now defaults to 1.
- New setting `CameraModeHiddenBones` (array of names, category Weapons|Hands, empty by default). In camera mode, `ApplyArmsAnimBP` hides these bones on the arms mesh at BeginPlay. `BP_MixamoCharacter` sets `LeftShoulder`, `RightShoulder`.

### UI
| Widget | Change |
|---|---|
| `WBP_HUD` | `HitMarker` ("X", 0.15 s with a small scale punch) and `PointsText` ("+N LABEL", rises and fades over 0.9 s). `ShowPoints(Points, Label, HitLocation, bWeakPoint, bWasRicochet)` is bound to `BP_FirstPersonGameMode.OnPointsAwarded` in Construct; colours: white / red headshot / cyan ricochet (gold "+N" for a plain hit). Plays a 2D hit or headshot sound. Animation runs in the widget's Tick (`HitAge`, `PopAge`). |
| `WBP_Crosshair` | Bars and dot are rounded boxes with a 1 px dark outline (bars 4 px wide: 2 px white core). New `CircleShadow` dark ring behind `Circle`; `ApplyStyle` shows/hides it with the circle and `ApplySpread` scales it with the circle. |

### Scoring (outside Content/Weapons)
`BP_FirstPersonGameMode.HandleTargetHit(HitInfo)`: distance points 1/2/3/4 (under 11/31/51 m/beyond), +2 `bWeakPoint`, +3 `bWasRicochet`, then `OnScoreChanged(Score)` and `OnPointsAwarded(...)`.
