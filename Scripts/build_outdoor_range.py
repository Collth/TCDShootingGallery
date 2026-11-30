"""Build Lvl_Outdoor from an FBX/GLB scene, and an empty Lvl_MainMenu for the range picker.

Run with the editor closed:
UnrealEditor-Cmd.exe TCDShootingGallery.uproject -run=pythonscript -EnablePlugins=PythonScriptPlugin -script="<abs path to this file> <abs path to model>"
"""
import sys
import unreal

SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\shrey\Downloads\shooting+env.FBX"
DEST = "/Game/OutdoorRange"
OUTDOOR_MAP = "/Game/OutdoorRange/Lvl_Outdoor"
MENU_MAP = "/Game/Menu/Lvl_MainMenu"

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

# Menu level: empty, the range-picker widget is added from its Level Blueprint.
if not unreal.EditorAssetLibrary.does_asset_exist(MENU_MAP):
    levels.new_level(MENU_MAP, False)
    levels.save_current_level()

if unreal.EditorAssetLibrary.does_asset_exist(OUTDOOR_MAP):
    raise RuntimeError(f"build_outdoor_range: {OUTDOOR_MAP} exists; delete it first to rebuild")
levels.new_level(OUTDOOR_MAP, False)
world = unreal.EditorLevelLibrary.get_editor_world()

for cls in (unreal.DirectionalLight, unreal.SkyAtmosphere, unreal.SkyLight, unreal.ExponentialHeightFog):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, -40, -30))
    if cls is unreal.SkyLight:
        a.light_component.set_editor_property("real_time_capture", True)
    if cls is unreal.DirectionalLight:
        a.light_component.set_editor_property("atmosphere_sun_light", True)

before = {a.get_path_name() for a in actors.get_all_level_actors()}
params = unreal.ImportAssetParameters()
params.set_editor_property("is_automated", True)
params.set_editor_property("replace_existing", True)
params.set_editor_property("import_level", unreal.EditorLevelUtils.get_levels(world)[0])
manager = unreal.InterchangeManager.get_interchange_manager_scripted()
if not manager.import_scene(DEST, unreal.InterchangeManager.create_source_data(SRC), params):
    raise RuntimeError(f"build_outdoor_range: import_scene failed for {SRC}")
manager.wait_until_all_tasks_done(False)

# Flat actors, same reason as build_shooting_range.py: no attach parents to go missing.
new = [a for a in actors.get_all_level_actors() if a.get_path_name() not in before]
for a in new:
    a.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
kept = [a for a in new if any(c.static_mesh for c in a.get_components_by_class(unreal.StaticMeshComponent))]
for a in new:
    if a not in kept:
        actors.destroy_actor(a)
for a in kept:
    a.set_folder_path("OutdoorRange")
if not kept:
    raise RuntimeError("build_outdoor_range: import produced no mesh actors")

meshes = 0
for path in unreal.EditorAssetLibrary.list_assets(DEST, recursive=True):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if isinstance(asset, unreal.StaticMesh) and asset.get_editor_property("body_setup"):
        asset.get_editor_property("body_setup").set_editor_property(
            "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
        meshes += 1

# PlayerStart on top of the widest piece (assumed to be the ground), at its centre.
def footprint(a):
    _, ext = a.get_actor_bounds(False)
    return ext.x * ext.y
ground = max(kept, key=footprint)
g_origin, g_ext = ground.get_actor_bounds(False)
start = unreal.Vector(g_origin.x, g_origin.y, g_origin.z + g_ext.z + 100.0)
actors.spawn_actor_from_class(unreal.PlayerStart, start)

levels.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
lo = [a.get_actor_bounds(False) for a in kept]
unreal.log(f"build_outdoor_range: {len(kept)} mesh actors, {len(new) - len(kept)} empties removed, {meshes} meshes "
           f"complex-as-simple, ground={ground.get_actor_label()} ext={g_ext}, PlayerStart at {start}")
