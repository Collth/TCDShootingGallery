"""Arcade-style stepped movement for the range targets, as a looping Level Sequence.

Each "Target*" actor snakes over a grid in the XY plane: it jumps COLS steps sideways along X,
hops one row along +Y (toward the shooter), reverses, and after ROWS rows snakes back to the start.
Keys use constant interpolation, so targets snap from cell to cell with no tweening.

Run with the editor closed:
UnrealEditor-Cmd.exe TCDShootingGallery.uproject -run=pythonscript -EnablePlugins=PythonScriptPlugin -script="<abs path to this file>"
"""
import unreal

MAP = "/Game/FirstPerson/Lvl_FirstPerson"
SEQ_DIR, SEQ_NAME = "/Game/ShootingRange/Sequences", "LS_TargetMarch"
FPS = 30
STEP_FRAMES = 12      # one jump every 0.4 s
COLS, STEP_X = 4, 40.0  # 4 cells x 40 cm sideways: 120 cm sweep, lanes are 175 cm apart
ROWS, STEP_Y = 3, 100.0  # 3 rows, 1 m apart, toward the shooter (+Y)

# Closed loop over the grid: snake forward through the rows, then snake back.
forward = [(c if r % 2 == 0 else COLS - 1 - c, r) for r in range(ROWS) for c in range(COLS)]
path = forward + forward[-2:0:-1]
assert path[0] == (0, 0) and len(set(path)) == COLS * ROWS
assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(path, path[1:] + path[:1])), "every jump is one cell"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
targets = sorted((a for a in actors.get_all_level_actors()
                  if isinstance(a, unreal.StaticMeshActor)
                  and a.get_actor_label().startswith("Target")
                  and not a.get_actor_label().startswith("TargetRail")),
                 key=lambda a: a.get_actor_label())
if not targets:
    raise RuntimeError("build_target_movement: no Target actors in the level")

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
old = f"{SEQ_DIR}/{SEQ_NAME}"
stale = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.LevelSequenceActor)
         and (a.get_actor_label().startswith(SEQ_NAME) or (a.get_sequence() and a.get_sequence().get_name() == SEQ_NAME))]
# shortcut: a headless save does not delete a destroyed actor's external file; after a rerun, delete the old
# LevelSequenceActor .uasset under __ExternalActors__ by hand (or rerun with the editor open), upgrade if this gets rerun often.
for a in stale:  # before deleting the asset, while the players still reference it
    actors.destroy_actor(a)
if unreal.EditorAssetLibrary.does_asset_exist(old):
    unreal.EditorAssetLibrary.delete_asset(old)

seq = asset_tools.create_asset(SEQ_NAME, SEQ_DIR, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(FPS, 1))
end = len(path) * STEP_FRAMES
seq.set_playback_start(0)
seq.set_playback_end(end)

# Parts of one target (e.g. "Target" board + "Target_Top") sit together: group them so they move as one.
GROUP_RADIUS = 150.0
groups = []  # (anchor location, member actors)
for t in targets:
    loc = t.get_actor_location()
    g = next((g for g in groups if abs(g[0].x - loc.x) < GROUP_RADIUS and abs(g[0].y - loc.y) < GROUP_RADIUS), None)
    if g:
        g[1].append(t)
    else:
        groups.append((loc, [t]))

for gi, (anchor, members) in enumerate(groups):
  shift = (gi * 7) % len(path)  # stagger groups so they don't move in lockstep
  for t in members:
    t.modify()
    t.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    loc, rot, scale = t.get_actor_location(), t.get_actor_rotation(), t.get_actor_scale3d()
    origin_x = loc.x - (COLS - 1) * STEP_X / 2  # grid centred sideways on where the part was placed
    track = seq.add_possessable(t).add_track(unreal.MovieScene3DTransformTrack)
    section = track.add_section()
    section.set_range(0, end)
    ch = section.get_all_channels()  # loc x,y,z, rot x,y,z, scale x,y,z
    for c, v in zip(ch[2:], [loc.z, rot.roll, rot.pitch, rot.yaw, scale.x, scale.y, scale.z]):
        c.set_default(v)
    for step in range(len(path) + 1):  # +1: key the loop end so the last cell holds its full beat
        col, row = path[(step + shift) % len(path)]
        frame = unreal.FrameNumber(step * STEP_FRAMES)
        ch[0].add_key(frame, origin_x + col * STEP_X, interpolation=unreal.MovieSceneKeyInterpolation.CONSTANT)
        ch[1].add_key(frame, loc.y + row * STEP_Y, interpolation=unreal.MovieSceneKeyInterpolation.CONSTANT)

unreal.EditorAssetLibrary.save_loaded_asset(seq)

player = actors.spawn_actor_from_class(unreal.LevelSequenceActor, unreal.Vector(0, 0, 0))
player.set_actor_label(SEQ_NAME)
player.set_editor_property("is_spatially_loaded", False)
player.set_sequence(seq)
settings = player.get_editor_property("playback_settings")
settings.set_editor_property("auto_play", True)
settings.set_editor_property("loop_count", unreal.MovieSceneSequenceLoopCount(value=-1))
player.set_editor_property("playback_settings", settings)

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log(f"build_target_movement: removed {len(stale)} old players; {len(targets)} parts in {len(groups)} groups, {len(path)} steps/loop, "
           f"{end / FPS:.1f}s loop: {[[(t.get_actor_label(), round(t.get_actor_location().x), round(t.get_actor_location().y)) for t in m] for _, m in groups]}")
