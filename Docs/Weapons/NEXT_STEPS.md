# FINAL STATE (2026-12-01)

All weapons work is done on local branch `daksh-integration` (based on `origin/master` @ 1aa25b2). Hands are pending Nandini's characters (see HANDS_GUIDE_NANDINI.md).

- **Done:**
  - Integration into both ranges; recoil; ADS; attachments; PiP scopes with drop marks.
  - Wheel zoom; sway, bob and drift; Shift hold-breath; Enhanced Input crouch.
  - Cleanup (no debug lines or prints); full recompile with no warnings.
- **Hand-test items:** walk/turn/jump sway, Shift and Ctrl holds, wheel zoom, gamepad, and FPS (`stat fps`) in both ranges. The editor throttles when automated, so these can't be measured or held from automation.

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
