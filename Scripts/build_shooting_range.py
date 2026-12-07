"""Import ShootingRange.glb into Lvl_FirstPerson as flat, always-loaded StaticMeshActors with walkable collision.

Run with the editor closed:
UnrealEditor-Cmd.exe TCDShootingGallery.uproject -run=pythonscript -EnablePlugins=PythonScriptPlugin -script="<abs path to this file> <abs path to .glb>"

Flat (no attach parents) on purpose: World Partition saves each actor in its own file, and a deleted
parent leaves children that fail to load.
"""
import sys
import unreal

GLB = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\shrey\Downloads\ShootingRange.glb"
DEST = "/Game/ShootingRange"
MAP = "/Game/FirstPerson/Lvl_FirstPerson"
FOLDER = "ShootingRange"

world = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
before = {a.get_path_name() for a in actors.get_all_level_actors()}

params = unreal.ImportAssetParameters()
params.set_editor_property("is_automated", True)
params.set_editor_property("replace_existing", True)
params.set_editor_property("import_level", unreal.EditorLevelUtils.get_levels(world)[0])
manager = unreal.InterchangeManager.get_interchange_manager_scripted()
if not manager.import_scene(DEST, unreal.InterchangeManager.create_source_data(GLB), params):
    raise RuntimeError(f"build_shooting_range: import_scene failed for {GLB}")
manager.wait_until_all_tasks_done(False)

new = [a for a in actors.get_all_level_actors() if a.get_path_name() not in before]
for a in new:
    a.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)

kept, empty = [], []
for a in new:
    has_mesh = any(c.static_mesh for c in a.get_components_by_class(unreal.StaticMeshComponent))
    (kept if has_mesh else empty).append(a)
for a in empty:
    actors.destroy_actor(a)
for a in kept:
    a.set_folder_path(FOLDER)
    a.set_editor_property("is_spatially_loaded", False)

meshes = 0
for path in unreal.EditorAssetLibrary.list_assets(DEST, recursive=True):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if isinstance(asset, unreal.StaticMesh) and asset.get_editor_property("body_setup"):
        asset.get_editor_property("body_setup").set_editor_property(
            "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        meshes += 1


def bounds(group):
    lo, hi = None, None
    for a in group:
        origin, ext = a.get_actor_bounds(False)
        a_lo, a_hi = origin - ext, origin + ext
        lo = a_lo if lo is None else unreal.Vector(min(lo.x, a_lo.x), min(lo.y, a_lo.y), min(lo.z, a_lo.z))
        hi = a_hi if hi is None else unreal.Vector(max(hi.x, a_hi.x), max(hi.y, a_hi.y), max(hi.z, a_hi.z))
    return lo, hi


# PlayerStart: on the floor, at the end away from the bullet traps, facing them.
floors = [a for a in kept if "floor" in a.get_actor_label().lower()] or kept
traps = [a for a in kept if "bullettrap" in a.get_actor_label().lower()]
lo, hi = bounds(floors)
center = (lo + hi) * 0.5
start = unreal.Vector(center.x, center.y, hi.z + 100.0)
yaw = 0.0
if traps:
    t_lo, t_hi = bounds(traps)
    target = (t_lo + t_hi) * 0.5
    along_x = abs(target.x - center.x) > abs(target.y - center.y)
    if along_x:
        start.x = lo.x + 200.0 if target.x > center.x else hi.x - 200.0
    else:
        start.y = lo.y + 200.0 if target.y > center.y else hi.y - 200.0
    yaw = unreal.MathLibrary.find_look_at_rotation(start, unreal.Vector(target.x, target.y, start.z)).yaw
# Curated spawn (polish pass, 2026-12-07): just in front of the booths, centred on the lanes,
# facing downrange with a clear view of all marching targets (no partition in the way).
start = unreal.Vector(400.0, -800.0, -10.0)
yaw = -90.0
player_starts = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
for ps in player_starts:
    ps.set_actor_location_and_rotation(start, unreal.Rotator(0.0, 0.0, yaw), False, True)

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log(f"build_shooting_range: {len(kept)} mesh actors placed, {len(empty)} empty nodes removed, "
           f"{meshes} meshes complex-as-simple, floors={len(floors)} traps={len(traps)}, "
           f"PlayerStart x{len(player_starts)} -> {start} yaw {yaw:.0f}, range bounds {bounds(kept)}")
