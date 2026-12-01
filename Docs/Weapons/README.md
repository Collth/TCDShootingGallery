# Weapons System — Handover README

> Start here if you are a new Claude session (or a new person) with no context.
> Read in this order: **README → STATUS → ARCHITECTURE → INTEGRATION**. PHYSICS and DEPENDENCIES are reference.
> Working rules for this project are in [CLAUDE_RULES.md](CLAUDE_RULES.md). Follow them.

## What this is

TCDShootingGallery is a group Unreal Engine **5.8** first-person shooting-gallery game.
This folder documents the **weapons system**. All of it lives in `Content/Weapons/`.

It is a Blueprint-only, data-driven, **portable** weapon system:

- **7 guns:** Pistol, Revolver, AR, SMG, Bullpup, Shotgun, Sniper. They are defined by rows in one data table (`Content/Weapons/Data/DT_Weapons`).
- **One component, `AC_WeaponSystem`:** add it to any character and that character gets guns, HUD, pickups, ballistics and recoil. The character's own graphs don't need changing.
- **Real projectile ballistics:**
  - Gravity and air drag, fixed 240 Hz steps, zeroed sights.
  - Ricochet off metal, and damage that falls off with speed.
  - Tracers, plus pooled shell casings.
- **Momentum-based recoil:**
  - Bullet momentum divided by gun mass gives the kick.
  - A spring returns the camera to where you were aiming.
  - Spread grows ("blooms") under sustained fire.
- **Pickups:** look at a weapon or attachment pickup and press E (or gamepad A) to take it.
- **Event dispatchers** let other systems react to shots, hits, ammo changes and reloads. Scoring, for example, should listen to `OnTargetHit`.

## Who owns what

| Area | Owner | Notes |
|---|---|---|
| `Content/Weapons/**` | **Daksh (weapons)** | Everything in this doc set |
| `Docs/Weapons/**` | Daksh | These docs |
| Everything else in `Content/` (levels, characters, targets, LevelPrototyping, FirstPerson template) | Teammates | **Do not edit.** Exceptions approved by the user:<br>• `Content/FirstPerson/Blueprints/BP_FirstPersonCharacter.uasset` (holds the `WeaponSystem` component)<br>• the mannequin skeleton, if hand sockets are ever added |
| `BP_WobbleTarget` (`Content/LevelPrototyping/Interactable/Target/`) | Teammate | Implements `BPI_Shootable`. It was re-saved **locally only** after the interface changed, and is **never committed** from this branch. |

- **Git branch:** `daksh-weapons` on `origin` (GitHub `Collth/TCDShootingGallery`). The team branch is **`master`** (`main` only holds a .gitignore).
- **LFS:** everything under `Content/**` goes through git LFS. `Docs/` is plain text.

## Current status (short)

The full list is in [STATUS.md](STATUS.md).

- **Done (Prompts A and B):**
  - Weapon table and pickups.
  - Three carried slots and the HUD.
  - The 7 guns, firing from the data table.
  - Ballistics: gravity, drag, zeroing, ricochet, tracers and shells.
  - Physics recoil and spread bloom.
  - Dispatchers and portability.
  - Last commit: `2a8ff1a` (Prompt B).
- **Hands are switched off.**
  - Guns use the **camera-attach fallback**: they float lower-right in view and the arms do their normal template animation.
  - The hand code and `ABP_WeaponArms` still exist but are disabled (`bDriveArmsAnimation = false`). INTEGRATION.md explains how to turn them on.
- **Not started (Prompt C):**
  - ADS: aim transition, sensitivity, recoil reduction.
  - Attachments: sights, silencer, grip, flashlight.
  - Picture-in-picture sniper scope.

## Controls (current)

### Mouse and keyboard

| Action | Key | Input Action | Notes |
|---|---|---|---|
| Fire | Left mouse | `IA_Fire` | Hold for automatic guns (`bAutomatic`) |
| Aim / scope | Right mouse | `IA_Aim` | Sniper shows `WBP_SniperScope`. Full ADS comes in Prompt C. |
| Slot 1 / 2 / 3 | 1 / 2 / 3 | `IA_Weapon1..3` | Default carried: Pistol / AR / Sniper |
| Reload | R | `IA_Reload` | Shotgun loads one shell at a time (`bReloadOneAtATime`) |
| Cycle crosshair style | C | `IA_CycleCrosshair` | |
| Toggle Realistic ↔ Arcade ballistics | B | `IA_ToggleBallistics` | On-screen message shows the mode |
| Take pickup | E | `IA_Interact` | Only active while looking at a pickup (within 250 cm) |

### Gamepad

| Action | Button |
|---|---|
| Fire | Right trigger |
| Aim | Left trigger |
| Previous / next weapon | D-pad Left / Right |
| Reload | Face button Left (X / Square) |
| Cycle crosshair | Face button Top (Y / Triangle) |
| Take pickup | Face button Bottom (A / Cross) |

### How input is wired

- **`IMC_Weapons`** (all of the above except Interact) is added at runtime by the weapon rig `BP_WeaponInventory`.
- **`IMC_WeaponTable`** (Interact) is added at priority 2 only while a pickup is focused, so E is free otherwise.
- Movement and look come from the teammate's own character input (`Content/Input/IMC_Default`). **Never commit that file from this branch.**

## Where to go next

| You want to | Read |
|---|---|
| Know what is finished and what is next | [STATUS.md](STATUS.md) |
| Understand every asset and how they connect | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Put the system into another scene or character | [INTEGRATION.md](INTEGRATION.md) |
| Write the report or tune the physics | [PHYSICS.md](PHYSICS.md) |
| Know what outside assets, plugins and config it needs | [DEPENDENCIES.md](DEPENDENCIES.md) |
| Know the working rules | [CLAUDE_RULES.md](CLAUDE_RULES.md) |
