# TCD Shooting Gallery

A first-person shooting gallery built in **Unreal Engine 5.8** (Blueprints only, no C++). Pick an avatar and a range from the main menu, take guns and attachments from the weapon table, and score points on moving targets indoors or pop-up targets outdoors.

## Getting started

1. Install **Unreal Engine 5.8** and **Git LFS** (all of `Content/` is stored in LFS).
2. Clone and pull the large files:
   ```
   git clone https://github.com/Collth/TCDShootingGallery
   cd TCDShootingGallery
   git lfs pull
   ```
3. Open `TCDShootingGallery.uproject`. There is no C++, so nothing needs compiling.
4. The editor opens `Lvl_MainMenu`. Press **Play** there to go through the menu; pressing Play in another level starts that level directly.

## Game flow

`Lvl_MainMenu` → choose an avatar (male / female) and a range (**Indoor** / **Outdoor**) → **Start** opens the chosen level, passing the avatar as a `Gender=` option.

## Levels

| Level | Path | What's in it |
|---|---|---|
| Main menu | `Content/Menu/Lvl_MainMenu` | Avatar showroom and range picker (`BP_ShowroomMenuGameMode`, `WBP_ShowroomMenu`). Startup and default map. |
| Indoor range | `Content/FirstPerson/Lvl_FirstPerson` | Indoor shooting range imported from `ShootingRange.glb` (World Partition). 5 targets march in arcade-style steps (`LS_TargetMarch`). Weapon table with 13 pickups. Ballistics: **Arcade**. |
| Outdoor range | `Content/OutdoorRange/Lvl_Outdoor` | Outdoor town map (`shooting_game_enviornment_map_tdm`) with overcast lighting. 11 pop-up targets from 10 to 40 m, a ring of invisible walls on the edge of the round ground, and a weapon table. Ballistics: **Realistic**. |

## Gameplay systems

### Weapons (`Content/Weapons`, owner: Daksh)
One component, `AC_WeaponSystem`, on the player character `BP_MixamoCharacter` (the game mode's default pawn) gives the player:
- **7 guns** from `DT_Weapons`: Pistol, Revolver, AR, SMG, Bullpup, Shotgun, Sniper, each with full sound sets.
- **Simulated bullets**: gravity and air drag, speed-based damage falloff, ricochet off surfaces tagged `Metal`, tracers and shell casings. A shotgun blast counts as one hit per target (pellet damage summed).
- **Handling**: momentum-based recoil, aim down sights, weapon bob and sway, hold-breath on scopes, crouch.
- **Feedback**: a short muzzle flash and light (bigger for sniper/shotgun, small when silenced), an "X" hit tick on the crosshair (red = headshot, cyan = ricochet) with a hit sound, and a "+N" score pop-up.
- **Attachments**: silencers, red dot and 2-4x / 4-8x picture-in-picture scopes, grip, flashlight.
- **Pickups**: look at an item on the weapon table (`BP_WeaponTable`) and press E.

Full documentation is in [`Docs/Weapons`](Docs/Weapons/README.md).

### Targets
- **Indoor marching targets**: board + top meshes tagged `Target`. `LS_TargetMarch` moves them in 40 cm jumps across a 4 × 3 grid, one jump every 0.4 s (no smooth tweening). Heads count as weak points; hits wobble the target (`BP_TargetKnock`).
- **Outdoor pop-up targets** (`Content/OutdoorRange/Targets/BP_PopupTarget`): a humanoid silhouette on a hinge. Each stands for a random 2-4 s and lies flat for 1-3 s; a hit while standing knocks it flat until its next pop-up. It can't be hit while down.
- **Wobble targets** (`BP_WobbleTarget`): physics knock on hit.
- Any actor tagged `Target` or implementing `BPI_Shootable` counts as a hit.

### Scoring and HUD (owner: Colby)
- `BP_FirstPersonGameMode` listens to `AC_WeaponSystem.OnTargetHit` (`HandleTargetHit`) and adds points by distance: **1** under 11 m, **2** under 31 m, **3** under 51 m, **4** beyond.
- **Bonuses**: **+2** for a headshot (`bWeakPoint`), **+3** for a ricochet (`bWasRicochet`).
- It then broadcasts `OnPointsAwarded(Points, Label, HitLocation, bWeakPoint, bWasRicochet)`; `WBP_HUD` shows it as a pop-up such as "+3", "+5 HEADSHOT" or "+6 RICOCHET".
- The score shows top-left in `WBP_HUD` (DSEG7 digital font, stored in `Content/UI/Fonts`), next to the weapon, ammo and slot readouts.

### Characters (`Content/Characters`, owner: Nandini)
- Mixamo male and female characters with rifle animations (`BP_MixamoCharacter`, `ABP_Mixamo`).
- `BP_ShowroomAvatar` previews the avatars in the main menu.
- The guns are held on a camera rig, not in the characters' hands. Hand mode was tried and reverted: the Mixamo rig is a full third-person body with a third-person rifle pose, so a gun on its hand socket sits out of the first-person view. In first person the character's arms are hidden (`CameraModeHiddenBones` on the `WeaponSystem` component) so nothing pokes into the view. See [`Docs/Weapons/HANDS_GUIDE_NANDINI.md`](Docs/Weapons/HANDS_GUIDE_NANDINI.md) for what a first-person arms setup needs.

## Controls

| Action | Keyboard / mouse | Gamepad |
|---|---|---|
| Move / look / jump | WASD / mouse / Space | Left stick / right stick / — |
| Fire | Left mouse | Right trigger |
| Aim down sights (hold) | Right mouse | Left trigger |
| Reload | R | X / Square |
| Weapon slots | 1 / 2 / 3 | D-pad Left / Right |
| Take or remove a table item | E | A / Cross |
| Silencer | T | D-pad Down |
| Cycle sights | U | D-pad Up |
| Grip / flashlight | G / L | — |
| Scope zoom / scope view | Mouse wheel / P | — |
| Hold breath (scoped) | Hold Left Shift | — |
| Crouch (hold) | Left Ctrl | Right stick click |
| Crosshair style | C | Y / Triangle |
| Ballistics Arcade ↔ Realistic | B | — |

## Project layout

| Folder | Contents |
|---|---|
| `Content/Menu` | `Lvl_MainMenu` and the earlier range picker (`WBP_RangeSelect`, `BP_MenuGameMode`) |
| `Content/Characters/Mixamo` | Mixamo characters, animations and the avatar showroom |
| `Content/Characters/Mannequins` | First-person template mannequins and animations |
| `Content/FirstPerson` | Indoor level, player character, game mode, player controller, camera manager |
| `Content/ShootingRange` | Imported indoor range meshes, materials and textures, plus `Sequences/LS_TargetMarch` |
| `Content/OutdoorRange` | Outdoor level, imported town map, and `Targets/` (pop-up target, mesh, material) |
| `Content/Weapons` | Weapon system: Blueprints, data tables, meshes, materials, audio, input, UI |
| `Content/Blueprints/Scoring` | `BP_ArcheryTarget` (scoring target prototype) |
| `Content/UI/Fonts` | DSEG7 font used by the score readout |
| `Content/LevelPrototyping` | Template prototyping assets: wobble target, jump pad, door, materials |
| `Content/Input` | Template input actions and mapping contexts |
| `Docs/Weapons` | Weapon system docs: architecture, physics, integration, dependencies, notes for teammates |
| `Scripts` | Python scripts that rebuild levels headless (below) |
| `Config` | Project settings: startup map, default game mode, collision profiles, input |

## Scripts

Each script runs headless with the editor **closed**:

```
UnrealEditor-Cmd.exe TCDShootingGallery.uproject -run=pythonscript -EnablePlugins=PythonScriptPlugin -script="<abs path to script> <args>"
```

Use forward slashes in paths; the commandlet drops backslashes.

| Script | Does |
|---|---|
| `build_shooting_range.py` | Imports `ShootingRange.glb` into `Lvl_FirstPerson` as flat, always-loaded actors with walkable collision; places the PlayerStart. |
| `build_target_movement.py` | Builds `LS_TargetMarch`, the stepped arcade movement for the indoor targets. |
| `build_outdoor_range.py` | Imports an FBX/GLB scene into `Lvl_Outdoor` with collision, overcast lighting and fixed exposure. |
| `add_outdoor_targets.py` | Places the outdoor pop-up targets and the edge walls, and turns the PlayerStart to face downrange. |

`Content/Weapons/Python/BuildWeaponAudio.py` (weapons) builds the weapon sound assets.

## Plugins

| Plugin | Why |
|---|---|
| `ModelingToolsEditorMode` | Editor modeling tools (template default) |
| `GameplayStateTree` | State Tree support (template default) |
| `ModelContextProtocol`, `AllToolsets` | Editor-only: lets AI tools edit Blueprints in the open editor through `.mcp.json`. Not used by the game. |

## Team

| Area | Who |
|---|---|
| Ranges (indoor and outdoor), targets, menu flow | Shreya |
| Weapons, ballistics and physics | Daksh |
| Scoring and score HUD | Colby |
| Characters, avatar showroom, main menu | Nandini |

## Known limits

- Guns hang on a camera rig, not in the characters' hands (needs a first-person arms pose; see Characters above).
- Outdoors, the 10 m pop-up on the left edge of the arc stands in front of the 20/25/30 m ones on the same bearing, so they can hide each other.
- The outdoor range's farthest targets are at 40 m: past that, the line of fire from the spawn runs off the round map.
- Editing a level with the Python scripts while the editor is open fails, because the editor locks the files.
