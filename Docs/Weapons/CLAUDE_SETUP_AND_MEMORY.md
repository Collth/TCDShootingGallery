# Claude setup and project memory (to recreate this working setup on a new account)

## 1. What's installed and used

### Unreal Engine plugins (enabled in the .uproject; local only, never committed)
| Plugin | Why |
|---|---|
| `ModelContextProtocol` | Runs the MCP server inside the Unreal Editor, which is how Claude Code controls the editor |
| `AllToolsets` | Provides the tools (Blueprints, actors, assets, materials, widgets and so on). Without it, the server exposes no tools. |
| `ModelingToolsEditorMode`, `GameplayStateTree` | Already in the project from the template |

Per session: in the Unreal console run `ModelContextProtocol.StartServer`. If `.mcp.json` is missing, also run `ModelContextProtocol.GenerateClientConfig ClaudeCode`.
Optional auto-start: add this to `Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini`:
```ini
[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]
bAutoStartServer=True
```
`.mcp.json` (next to the .uproject) contains:
```json
{ "mcpServers": { "unreal-mcp": { "type": "http", "url": "http://127.0.0.1:8000/mcp" } } }
```

### Claude Code
- Install: `irm https://claude.ai/install.ps1 | iex` (PowerShell). Check with `claude --version`. Switch account with `/logout`, then `/login`.
- Start: `cd D:\Projects\TCDShootingGallery` then `claude --add-dir D:\Projects\ShootingAssets`. Resume the last session with `claude --continue`.
- Check the connection: `/mcp` must show **unreal-mcp** as connected.

### Claude plugins and skills used (install them on the new account)
| Plugin | Skills inside | Used for |
|---|---|---|
| **unreal-engine-skills-for-claude-code** | `unreal-mcp`, `create-toolset`, `unreal-skill` | Driving the live Unreal editor through MCP. This is the important one. |
| superpowers (optional) | brainstorming, systematic-debugging, writing-plans, verification-before-completion and others | General workflow discipline |

To install on the new account: in Claude Code run `/plugin`, search "unreal", and install **unreal-engine-skills-for-claude-code**. Alternatively, add it from the plugin settings on claude.ai. The exact menu wording may differ.

### Planning chat (claude.ai)
The planning was done in a claude.ai Project called **"Graphics Team Project"**, with web search, access to Daksh's laptop through the Claude desktop app (folders D:\Projects\ShootingAssets and D:\Projects\TCDShootingGallery), and memory. To recreate it on a new account: create a Project with the same description and upload Docs/Weapons/*.md as project files.

## 2. Project memory (what Claude knew going in)
- Daksh Singla (GitHub: dakshSingla1904), MSc Computer Science (AR/VR) at Trinity College Dublin.
- Project: "VR/Standard Shooting Gallery", a group project (Standard option, not VR). Daksh is the **Physics Programmer**.
  - Team: Nandini Lashkari (SFX Artist), Colby Anderson (Gameplay Programmer; owns the repo), Shreya Setty (3D Artist; owns the real scene).
- Built in Unreal 5.8 with Blueprints, using Claude and the Claude Unreal plugin. Repo: github.com/Collth/TCDShootingGallery.
- His part: shooting, gun and bullet assets, gun/bullet/hit/miss sounds, crosshair (including a custom crosshair), scope zoom, physics, and some graphics work.
- Additions he chose: weapon table, swappable attachments, a proper (picture-in-picture) scope, shell drops, bullet drop with gravity and air resistance, and proper recoil.
- Team scope:
  - Baseline: one animated character, one gun, stationary targets, one level, keyboard and mouse, crosshair, adjustable volume.
  - Wanted: male and female characters, pistol/AR/sniper, moving targets, up to 3 levels, controller support, arcade leaderboard, bot competition (easy/medium/hard).
- Uses ready-made assets only (no time to make his own).
- The final game lives in Shreya's scene. Daksh builds on his own branch and integrates at the end. Teammates own the characters (first-person male/female with visible hands, chosen on a start menu), moving targets, scoring, UI, and the indoor/outdoor ranges (the indoor scene already has a weapon table).
- Laptop: Windows, NVIDIA GTX 1650 Ti (4 GB VRAM). Unreal, the project and all assets are on the **D: drive**, never C:. Git and Git LFS are installed.

## 3. How Daksh wants Claude to work
- Paste-ready prompts and commands, step by step, with exact paths. Don't make him hunt through menus; give console commands or a Claude Code prompt instead.
- Honest views on time, risk and feasibility, never sugarcoated.
- Short on time: a working game in the real scene matters most; extra features come after.
- Never push to main or master. Commit and push to his branch after each finished task.
- Keep his work inside Content/Weapons and touch teammates' files as little as possible.

See also: NEXT_STEPS.md (what to do next), CHAT_CONTEXT.md (decisions and history), and the other files in Docs/Weapons (the technical docs).
