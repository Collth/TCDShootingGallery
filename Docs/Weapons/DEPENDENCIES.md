# Weapons System — Dependencies

## How this was checked

On **2026-12-01** I ran a real reference check from the live editor through unreal-mcp `AssetTools.get_dependencies`, over all **158 assets** in `/Game/Weapons`. I kept every dependency outside `/Game/Weapons`. I also ran the opposite check (`get_referencers`) to see what outside `/Game/Weapons` points *in*.

Here is a script you can paste into an MCP `execute_tool_script` call to repeat the check:

```python
import json
A='editor_toolset.toolsets.asset.AssetTools.'
def T(n,a): return execute_tool(n, json.dumps(a))['returnValue']
def run():
    ext={}
    for p in T(A+'find_assets', {'folder_path':'/Game/Weapons','name':''}):
        for d in T(A+'get_dependencies', {'asset_path':p}):
            if not d.startswith('/Game/Weapons'): ext.setdefault(d,[]).append(p)
    return {'external':ext}
```

## 1. Project content outside Content/Weapons that the weapons system uses

| Outside asset | Used by | Why | What happens if it's missing |
|---|---|---|---|
| `/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS` | `Anims/ABP_WeaponArms` | Pistol arms idle pose (hands mode) | Hands mode only |
| `/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS` | `Anims/ABP_WeaponArms` | Rifle arms idle pose (hands mode) | Hands mode only |
| `/Game/Characters/Mannequins/Anims/Pistol/MM_Pistol_Equip`, `MM_Pistol_Fire`, `MM_Pistol_Reload` | `Blueprints/AC_WeaponSystem` | Arm animations played through `DefaultSlot` (hands mode) | Hard reference: the files must exist for AC_WeaponSystem to load cleanly |
| `/Game/Characters/Mannequins/Anims/Rifle/MM_Rifle_Equip`, `MM_Rifle_Fire`, `MM_Rifle_Reload` | `Blueprints/AC_WeaponSystem` | Same, for the rifle category | Same |
| `/Game/Characters/Mannequins/Meshes/SK_Mannequin` (skeleton) | `Anims/ABP_WeaponArms` | Target skeleton of the AnimBP. Bones used: `hand_r`, `hand_l`, `lowerarm_l`, `clavicle_l`, `clavicle_r`. | AnimBP breaks |
| `/Game/FirstPerson/Anims/CtrlRig_FPWarp` | `Anims/ABP_WeaponArms` | Template's first-person warp Control Rig, kept in the arms graph | AnimBP breaks |
| `/Game/LevelPrototyping/Meshes/SM_Cube` | `Blueprints/BP_WeaponBase` | Placeholder default for `GunMesh`. Replaced from the DT at spawn. | Harmless, but the reference is still there |

### Engine content (always present)
| Engine asset | Used by |
|---|---|
| `/Engine/BasicShapes/Cube` | `BP_WeaponTable`, `Pickups/BP_PickupBase` (table top and stands) |
| `/Engine/BasicShapes/Cylinder` | `BP_BallisticsManager` (tracer instances), `BP_ShellCasing` |
| `/Engine/BasicShapes/Sphere` | `BP_HitMarker` |
| `/Engine/EditorBlueprintResources/StandardMacros` | Most Blueprints (ForEach, IsValid and similar macros) |
| `/InterchangeAssets/Materials/FBXLegacyPhongSurfaceMaterial` | Parent of the gun and attachment material instances in `Meshes/Guns` and `Meshes/Attachments` (created by the FBX import). Ships with the engine's **Interchange** framework. |

### Engine modules referenced (`/Script/...`)

All of these are part of a standard UE 5.8 install:

| Module | Used by |
|---|---|
| `EnhancedInput`, `InputBlueprintNodes` | Input actions, mapping contexts, input events in `BP_WeaponBase` / `BP_WeaponInventory` |
| `UMG`, `UMGEditor`, `SlateCore` | All widgets |
| `AnimGraph`, `AnimGraphRuntime` | `ABP_WeaponArms` |
| `ControlRig`, `ControlRigDeveloper` | `ABP_WeaponArms` (the FPWarp node) |
| `AudioEditor` | Sound Cues |
| `PhysicsCore` | `PM_Metal`, hit results, physical-material checks |
| `NavigationSystem` | Static mesh and component defaults (no real navigation use) |
| `InterchangeEngine` | Imported meshes and materials |
| `Engine`, `CoreUObject` | Everything |

## 2. Things outside Content/Weapons that reference INTO it

| Outside asset | References | Notes |
|---|---|---|
| `Content/FirstPerson/Blueprints/BP_FirstPersonCharacter` | `AC_WeaponSystem` | Has the `WeaponSystem` component. Committed on this branch (approved). |
| `Content/LevelPrototyping/Interactable/Target/BP_WobbleTarget` | `BPI_Shootable` | Teammate's target. The interface's `OnShot` gained a `HitInfo` parameter, so the owner must open and re-save this target. **Not committed from this branch.** |
| `Content/__ExternalActors__/FirstPerson/Lvl_FirstPerson/B/22/58F4ZIQPJFWJM3GRNYQOHR` | `BP_WeaponTable`, the gun and attachment meshes, `MI_TableWood`, `MI_TableStand` | The weapon table placed in the **test** level (World Partition external actor file). Committed with the weapons. |

## 3. Plugins

From `TCDShootingGallery.uproject`:

| Plugin | Needed by the weapon system at runtime? |
|---|---|
| **Enhanced Input** | **Yes.** All weapon input. Built into UE5 and enabled by default. |
| **Control Rig** | Yes, for `ABP_WeaponArms` (`CtrlRig_FPWarp`). Enabled by default in the First Person template. |
| **Interchange** | Yes, for the imported material parent. Built in. |
| `ModelingToolsEditorMode` | No (editor tool) |
| `GameplayStateTree` | No |
| `ModelContextProtocol`, `AllToolsets` | **No.** Editor-only tooling used by Claude (unreal-mcp). Not needed to *run* the weapons. Teammates don't need them unless they use Claude with the editor. |

Python Editor Script Plugin: needed **only** to re-run `BuildWeaponAudio.py` or the data-table refill scripts. It is not a runtime dependency.

## 4. Config / project settings

- `Config/DefaultInput.ini`:
  - `DefaultPlayerInputClass=/Script/EnhancedInput.EnhancedPlayerInput`
  - `DefaultInputComponentClass=/Script/EnhancedInput.EnhancedInputComponent`
  - Required: Enhanced Input must be the project's input system. It is the UE5 default.
- **No custom collision channels.** The system uses:
  - **Visibility** (`TraceTypeQuery1`) for bullets.
  - **Camera** (`TraceTypeQuery2`) for pickup interaction. Pickup boxes block only Camera.
- **No custom physical surface types.** Ricochet checks whether the hit's physical material *is* `PM_Metal`, or whether the actor or component has the tag `Metal`.
- **Maps and game mode** (not weapon-specific, listed for context): `Lvl_FirstPerson` is the startup map, and `BP_FirstPersonGameMode` is the game mode.
- **No `.ini` changes were made** for the weapons system. `IMC_Weapons` and `IMC_WeaponTable` are added at runtime by Blueprint, not through project settings.
- **Character requirements** (runtime, not assets):
  - A `CameraComponent` on the owner.
  - Optionally, a SkeletalMeshComponent for the arms (tagged `WeaponArms`, or the camera's parent).
  - The owner must be possessed by a PlayerController, for input and control rotation.
