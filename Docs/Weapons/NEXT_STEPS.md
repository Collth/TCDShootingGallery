# PROGRESS (2026-12-01, paused for usage limit; LOCAL ONLY, nothing pushed)

Branch `daksh-integration` (local, no upstream) made from `origin/master`. NO push / PR / merge until Daksh has tested in Unreal.
Local commits: `538bd9e` copy-in, `8a3d333` Phase 1, `87b0631` Phase 2, then the Phase 3 WIP commit.

**Phase 1, integration: DONE.**
- `AC_WeaponSystem` is on `BP_FirstPersonCharacter`; per-level mode (Lvl_FirstPerson = Arcade).
- 13 pickups are on the indoor `WoodenTable`; `BP_WeaponTable` is placed in `Lvl_Outdoor`.
- Range targets are tagged `Target`/`TGroupN` (head = `WeakPoint`) and react through `BP_TargetKnock`.
- `BP_WobbleTarget` implements `BPI_Shootable`. 137 metal props are tagged `Metal`.

**Phase 2, recoil: DONE.**
- `RecoilScale` 2.5, gun kick in camera mode, crosshair spread, per-gun `EjectPort`.
- Ricochet verified in PIE.
- Fixed: `bAutoActivate` and pruned `GetCurrentWeapon`/`FindArms`.

**Phase 3, Prompt C: MOSTLY DONE, not fully verified.**
- **Working in PIE:**
  - ADS (0.15 s blend, FOV, gun to centre, `IMC_ADSLook` at 0.55 sensitivity, crosshair hidden).
  - Recoil −30% when aiming, grip −25%, spread −30%.
  - T/U/G/L toggles and the HUD attachment line.
  - PiP scope (`RT_Scope` 512, `M_ScopeLens` masked lens with crosshair, vignette and 100/200/300 m drop marks; capture only while aiming).
  - P switches to the overlay fallback.
- **Half-done or unverified:**
  1. After the last change (scope back to yaw 0, lens at x −12.5), I haven't re-checked ADS through Scope_1 and the PiP scopes with a screenshot.
  2. Iron-sight heights (`IronSightZ` 0.2 default, 0.4 for pistols) are estimated from two guns only. SMG, Bullpup, Shotgun and Revolver need a look.
  3. Untested in PIE: mouse-wheel zoom, D-pad Up/Down, and attachment pickups on the table (E on Silencer/Scope/Grip/Flashlight).
  4. Visual check needed for silencer, grip and flashlight placement on all 7 guns.
  5. FPS can't be measured from automation (the editor throttles in the background). Measure by hand with `stat fps`, PiP on and off.
- **Problems found:**
  - The DSL prunes impure user functions used inline: always `bind` them first.
  - `set_actor_transform` without rotation resets rotation.
  - World Partition actors save only via "Save Current Level".

**Next:**
1. Finish the Phase 3 checks above.
2. Phase 4 docs: STATUS, INTEGRATION, ARCHITECTURE, plus a "When Nandini's characters arrive" checklist.
3. Final control list, test checklist, and the list of changed files outside Content/Weapons.

---

## Update 2026-12-01 ~15:16 (wheel zoom polish, LOCAL ONLY)
- **`ScopeZoomStep`:** each wheel Triggered event (one per notch) moves exactly one zoom step: 2-4x scope 2x/4x, 4-8x scope 4x/6x/8x.
- **Feedback:** each step that changes the zoom shows a short "4x"-style message and plays `/Game/Weapons/Audio/zoom`.
- **Test status:** compiles cleanly, but not tested. A simulated scroll from the tools doesn't reach the game, so please test with the real mouse wheel while scoped.

## Update 2026-12-01 ~15:14 (scoped sway + crouch, LOCAL ONLY)
- **Scoped sway (new):** `UpdateBreathCrouch` on `AC_WeaponSystem`, called every Tick.
  - While aiming with a 2-4x or 4-8x scope, the aim (control rotation) drifts in a slow figure-8.
  - Tunables: ScopeSwayAmp 0.35 deg, HoldBreathTime 3 s.
  - Holding Left Shift steadies it to 10% for up to 3 s. After that the sway is 2.2x until Shift is released and the timer recovers to 0.
  - Verified in PIE: drift active (amp 0.35, no errors). Shift wasn't tested (keys can't be held from the tools).
- **Crouch (new):** hold Left Ctrl to crouch (`IsInputKeyDown` in `UpdateCrouch`, then Character Crouch/UnCrouch).
  - Crouching is enabled on `BP_FirstPersonCharacter` CharMoveComp (NavAgentProps.bCanCrouch).
  - Not tested by holding Ctrl; please test.
  - Keys are read directly, not through Enhanced Input. Move them to IAs later if gamepad support is needed.
- **Still not done:** mouse-wheel polish (one notch per step, "4x" label, zoom.wav), and sway in hand mode.

## Update 2026-12-01 ~15:09 (weapon movement physics, LOCAL ONLY)
- **Added to `AC_WeaponSystem`:** `UpdateSway` / `UpdateSway2`, called every Tick and applied to the gun/rig offset in `UpdateViewKick` (never the camera).
- **"Sway" category tunables:** BobAmp 0.6, BobFreq 1.8, LookSwayAmt 1.0, SwayStiff 120, SwayDamp 18, LandJolt 0.06, BreathAmp 0.15.
- **Done:**
  - Walk-bob figure-8 (sideways at step frequency, vertical at twice it), scaled by ground speed and GunMass.
  - Look sway: the gun lags and counter-rotates from yaw/pitch rate, more for heavy guns.
  - Jump dip and landing jolt scaled by fall speed.
  - Idle breathing.
  - ADS cuts bob and look sway by 70%.
  - Everything goes through one spring-damper. The spring time step is clamped to 0.02 s, because it exploded at the editor's throttled 3 fps.
- **Test status:** in PIE it's stable with no errors and an idle offset of about 0.05 cm. Walking, turning and jumping weren't tested (input can't be held from the tools). **Please test by hand.**
- **Not done:**
  - Scoped figure-8 aim drift, and Left Shift hold-breath (3 s, then a stronger sway).
  - Sway in hand mode: `UpdateViewKick` only drives the rig in camera mode. For hand mode, feed SwayLoc/SwayRot into ABP_WeaponArms KickOffset/KickRotation.
  - Mouse-wheel polish.

## Update 2026-12-01 ~14:56 (fix session, LOCAL ONLY)
- **Fixed — attachment keys dead:** the new mappings had never been saved to `IMC_Weapons` (the Python `map_key` change wasn't marked dirty). They're re-added and saved.
- **New key layout:** T = silencer, U = sight cycle (Iron → 1.5x → 2-4x → 4-8x → Iron), G = grip, L = flashlight, D-pad Up = sight, D-pad Down = silencer, mouse wheel = scope zoom, P = PiP/overlay. Verified in PIE: T and U work.
- **Fixed — table pickups:** using the same attachment pickup again now removes it (toggle). The HUD line updates from the gun's state.
- **Fixed — Scope 2-4x black:** the lens disc sat inside the tube behind the dark eyepiece glass. It's now placed at the rear of each scope (2-4x x = -14.2, 4-8x x = -12.5). Verified in PIE: magnified live view.
- **Scope 1.5x (not verified):** it no longer renders a render target. While aiming, the scope mesh is hidden and the dot crosshair stays visible (red-dot style).
- **Outdoor black areas (not verified outdoors):**
  - The capture now keeps fog, volumetric fog, eye adaptation, sky, atmosphere and sky light, with FinalColor LDR.
  - Lumen GI and reflections stay off for performance.
  - If outdoor shadows still look black through the scope, re-enable `LumenGlobalIllumination` in ScopeCapture's ShowFlagSettings on `BP_WeaponBase`.
- **Not done:**
  - Wheel zoom polish: one step per notch, an "x" label and `zoom.wav`. The current code steps the zoom index once per Triggered event.
  - Copying the player camera's exact exposure settings to the capture.
  - The earlier Phase 3 checks and Phase 4 docs.

# NEXT STEPS: read this first (handover for a new Claude session)

Owner: Daksh (dakshSingla1904). Role: guns, shooting, physics, gun sounds, crosshair/scope.
Teammates (Shreya, Colby, Nandini) own the characters (male/female, first-person with visible arms, UE5 mannequin skeleton), moving targets, scoring, UI, and the indoor/outdoor levels (the indoor one already has a table).

Read the other files in Docs/Weapons/ too: README, ARCHITECTURE, DEPENDENCIES, PHYSICS, INTEGRATION, STATUS, CLAUDE_RULES.

## Current state
- Branch `daksh-weapons` holds the whole weapon system in `Content/Weapons` (AC_WeaponSystem, 7 guns, DT_Weapons, ballistics with gravity and drag, physics recoil, shells, ricochet, pickups, dispatchers) plus these docs.
- Commits: 4e85850 (Prompt A, the weapon table), 2a8ff1a (Prompt B), a1dde37 (docs).
- Hands are switched OFF (bDriveArmsAnimation = false, guns on the camera rig). They get fitted on the teammates' real characters during integration.
- NEVER push to `main` or `master`. Work happens on Daksh's branches; teammates merge pull requests.

---

## 1. Set up Claude Code (new account)

Laptop: Windows, project at `D:\Projects\TCDShootingGallery`, raw assets at `D:\Projects\ShootingAssets`, Unreal 5.8, GTX 1650 Ti 4 GB.

1. Check whether Claude Code is installed. In PowerShell, run `claude --version`. If it isn't recognised, install it with this command, then open a new PowerShell window:
   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```
2. Switch account: start `claude`, type `/logout`, then `/login`, and sign in with the new account.
3. Every session:
   1. Open `D:\Projects\TCDShootingGallery\TCDShootingGallery.uproject`.
   2. In the Unreal console (the **`** key), run `ModelContextProtocol.StartServer`.
   3. In PowerShell:
      ```powershell
      cd D:\Projects\TCDShootingGallery
      claude --add-dir D:\Projects\ShootingAssets
      ```
   4. Type `/mcp`. **unreal-mcp** must show as connected. If it doesn't, check Unreal is open and the server was started. If there's no `.mcp.json` in the project folder, run `ModelContextProtocol.GenerateClientConfig ClaudeCode` in the Unreal console.
4. The `.uproject` must contain these two plugins. They're needed locally but never committed:
   ```json
   { "Name": "ModelContextProtocol", "Enabled": true },
   { "Name": "AllToolsets", "Enabled": true }
   ```
5. The first message to the new Claude Code should be: **"Read everything in Docs/Weapons first, especially NEXT_STEPS.md and CLAUDE_RULES.md, and follow CLAUDE_RULES.md."**

---

## 2. Integrate into Shreya's real scene (NEXT TASK)

### 2a. Before starting
- The team branch is **`master`** (Shreya's scene, menu and outdoor range are merged there; `main` only has a .gitignore). Ask Shreya whether everything is pushed.
- Ask the team not to edit the characters or levels during the integration.

### 2b. Make the integration branch
Close Unreal first. In PowerShell:

```powershell
cd D:\Projects\TCDShootingGallery
git status
git fetch origin
git checkout -b daksh-integration origin/master
git lfs pull
git checkout daksh-weapons -- Content/Weapons Docs/Weapons
git status
```

- The first `git status` should only show the untracked files `.mcp.json` and `CLAUDE.md`.
- The last one should show `Content/Weapons` and `Docs/Weapons` as new.
- Then re-add the two plugins (above) to her `.uproject` in Notepad.

### 2c. Integration prompt (paste into Claude Code)
```
We're now on branch daksh-integration, made from the team's master branch (Shreya's real scene). My weapon system was copied in from daksh-weapons into Content/Weapons, with docs in Docs/Weapons.

1. Read everything in Docs/Weapons first and follow CLAUDE_RULES.md.
2. Check that every dependency in DEPENDENCIES.md exists in this project. Report anything missing before changing anything.
3. Look around the project: which character(s) the game uses (the male/female ones), which levels (indoor/outdoor), where the table is, and what the targets are. Report back before editing teammates' files.
4. Then follow INTEGRATION.md, keeping teammates' files to the MINIMUM: add AC_WeaponSystem to their character(s), add the input mapping, place weapon/attachment pickups on their existing table, set SetBallisticsMode (Arcade indoor, Realistic outdoor). Don't change their scoring, UI or targets. Just list what they need to do (BPI_Shootable, OnTargetHit, Metal tags) in Docs/Weapons/FOR_TEAMMATES.md.
5. Test in PIE in their real level(s): firing, switching, pickups, ballistics, sounds.
6. Commit and push to daksh-integration (never to master or main). Don't commit .mcp.json, CLAUDE.md, Saved/ or the .uproject plugin change.
Then tell me what works, what doesn't, and every teammate file you changed.
```

### 2d. Hand over
- On GitHub, open a **pull request** from `daksh-integration` into `master`.
- Send the team the PR link and `Docs/Weapons/FOR_TEAMMATES.md`.
- Shreya merges it. Daksh does not merge it himself.

---

## 3. After integration (in order of priority)
1. **Hands on the real characters:** turn hand mode on (see the Hands section in INTEGRATION.md). Their AnimBP needs a montage slot and left-hand IK. Tune the grip offsets for each gun in DT_Weapons.
2. **Prompt B leftovers:** the crosshair should widen with spread; run a ricochet test on a surface tagged Metal.
3. **Prompt C:**
   - Aim down sights: the arms and gun move together so the sight lines up with screen centre, sensitivity drops, and recoil and spread drop by 30%.
   - Attachments: silencer (short or long), sights (Iron → 1.5x → 4x → 8x), grip (-25% recoil), flashlight. Keys T/U/G/L, also applied by BP_AttachmentPickup.
   - Picture-in-picture scope on Scope_2/3: a SceneCapture2D writing a 512x512 render target, with drop marks at 100/200/300 m. The capture runs ONLY while aiming. P switches back to the overlay scope.

## Working rules (short version; full list in CLAUDE_RULES.md)
- Never save while PIE is running, and save assets one at a time.
- If an MCP call takes more than 2 minutes, stop it and tell Daksh.
- Never play several sounds at once in tests.
- Change Sound Cues only through `Content/Weapons/Python/BuildWeaponAudio.py`.
- Commit and push to Daksh's branch after each finished task.
