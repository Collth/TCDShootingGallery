# CHAT CONTEXT: decisions and history from the planning chat (claude.ai)

This complements NEXT_STEPS.md. It records what was decided in the planning chat and why, so a new Claude has the reasoning as well as the result.

## Project
- TCD team project (4 people): a shooting gallery in Unreal Engine 5.8, Blueprints only, built with Claude Code and the Unreal MCP plugin. Faculty brief: moving targets with weak points, ricochet challenges, timed combos (VR optional; the team chose keyboard, mouse and gamepad).
- Repo: https://github.com/Collth/TCDShootingGallery. Originally `main` held only a .gitignore and `master` held Shreya's initial First Person template. `main` still holds only the .gitignore. Shreya's real scene (range environment, main menu, outdoor range) was merged into **`master`** (PRs #1 and #2 from `shreya-rangeScene`), so `master` is the team branch.
- Team: Daksh (guns, shooting, physics, gun sounds, crosshair/scope), Shreya, Colby (repo owner), Nandini.
  - Teammates own the characters (male/female chosen on a start menu; same first-person character with visible arms, UE5 mannequin skeleton), moving targets, scoring, UI, the bot mode, the leaderboard, the levels (indoor/outdoor; not yet decided whether you choose at the start or switch in-game), and the table already in the indoor scene.
- Team goals (baseline, then "wanted"):
  - Baseline: 1 character, 1 gun, stationary targets, 1 level, keyboard and mouse, crosshair, volume and shooting sound.
  - Wanted: male and female characters; pistol, AR and sniper; moving and small targets; up to 3 levels; controller support; arcade leaderboard; bot competition with easy/medium/hard; scope zoom; custom crosshair; hit and miss sounds.

## Key decisions (and why)
1. **Blueprints only, driven by Claude Code and the Unreal MCP plugin.** Claude Code needs the `ModelContextProtocol` and `AllToolsets` plugins enabled in the .uproject, and the server started from the Unreal console.
2. **Everything Daksh builds lives in `Content/Weapons`**, so it can't clash with teammates' files. Shared files touched: only BP_FirstPersonCharacter (one component). IMC_Default is always reverted before committing.
3. **Portable design.** The test level is NOT the final scene, so nothing was built in the level beyond 3 test targets and a table. The system is a single component (AC_WeaponSystem) plus pickups, with dispatchers for teammates' scoring and UI.
4. **Integration method.** Make a new branch, `daksh-integration`, FROM Shreya's branch, copy `Content/Weapons` and `Docs/Weapons` into it, then open a pull request into master for Shreya to merge. Don't merge branches directly: `main` has an unrelated history, and the binary assets can't be merged.
5. **Hands.** The guns should sit in the first-person hands. On the template arms, the CtrlRig_FPWarp rig overrides the pose and the AnimBP has no montage slot or IK, so hands are switched off for now. They'll be fitted on the real characters during integration. The skeleton sockets weren't added because the skeleton is shared with teammates.
6. **Physics** (Daksh's graded part):
   - Simulated bullets (not hitscan): gravity plus quadratic drag, 1/240 s semi-implicit Euler steps, and a line trace per step.
   - Real-world muzzle velocities. Because drop over 8–25 m indoors is only a few centimetres, there's an Arcade mode (velocity ×0.25) to make it visible indoors.
   - Recoil from bullet momentum and gun mass, with spring-damped recovery and spread bloom.
   - Metal ricochet: reflect the velocity below 35° to the surface, keep 60% of the speed, max 2 bounces.
   - The measured drop numbers are in PHYSICS.md, for the report.
7. **Scope.** The plan is a picture-in-picture scope (a render target on the lens) that only runs while aiming, because of the 4 GB GPU. P switches back to the overlay scope.
8. **Attachments.** Silencer, scopes (1.5x/4x/8x), grip and flashlight, from the Quaternius pack. There are no muzzle-brake models, so the silencer is the only muzzle attachment.

## Assets used
- Guns and attachments: Quaternius "Ultimate Gun Pack" (CC0). Raw files are in D:\Projects\ShootingAssets (Guns\, Attachments\).
- Sounds: the "THP Gun Kit" (thehighestproducers.com). It has no licence file, and many of the sounds are original Counter-Strike files (Valve), so it's fine for coursework but must not be used in a public release; credit it in the project. Also used: a freesound "hit something" sound (trollox_78) and a bullet-shells sound (freesound_community, cut into shell_drop_1/2/3).
- Clean CC0 alternative if needed: the Free Firearm Sound Library on opengameart.org.

## Problems we hit (and the fixes)
- **Performance:** the project ships with ray tracing, Lumen, virtual shadow maps and Substrate, which is too heavy for a GTX 1650 Ti (4 GB) and caused a texture pool over-budget warning. Fixed locally with scalability at Medium (`sg.*Quality 1`) and `r.Streaming.PoolSize 1500`. A project-wide switch (ray tracing off, GI None, screen-space reflections, regular shadow maps) was suggested but NOT applied, because it affects the whole team.
- **"Fire does nothing":** firing worked all along, but there were no targets or visual feedback. Fixed with debug lines (bDebugShots) and 3 placed targets.
- **Editor freeze** while saving several Blueprints. Rule: save one asset at a time, never during PIE, and use the 2-minute rule on MCP calls.
- **Editor crash** from Python-built Random Sound Cues. Fixed by allowing repeats on the Random nodes. Rule: never play several sounds at once in tests.
- **REINST_ stale guns:** S_WeaponData.WeaponClass had been made an Object reference; it must be a Class reference. Blueprint struct fields can't be added by the MCP tools, so Daksh created the structs by hand.
- **Sounds live in two places:** DT_Weapons sets each gun's sounds when it spawns, replacing the Blueprint defaults. Change sounds in DT_Weapons or the audio script.

## Daksh's preferences for working with Claude
- Wants paste-ready prompts and commands, step by step, with exact Windows paths (everything is on the D: drive, never C:).
- Wants honest assessments (time, risk, what won't work) rather than optimism.
- Short on time: prioritise a working game in the real scene over extra features. Order after integration: hands, then Prompt B leftovers, then Prompt C.
