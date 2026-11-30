"""Build Lvl_Outdoor from an FBX/GLB scene, and an empty Lvl_MainMenu for the range picker.

Run with the editor closed:
UnrealEditor-Cmd.exe TCDShootingGallery.uproject -run=pythonscript -EnablePlugins=PythonScriptPlugin -script="<abs path to this file> <abs path to model> [<abs path to textures folder>]"
Delete Content/OutdoorRange first to rebuild.
"""
import os
import sys
import unreal

SRC = sys.argv[1]
TEX_DIR = sys.argv[2] if len(sys.argv) > 2 else ""
# The FBX does not link its textures: material slot name -> image file in TEX_DIR.
SLOT_TEXTURES = {"buildings": "Atlas_by_Hamza.png", "road": "road.jpg", "ground": "ground.jpg"}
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
    if cls is unreal.DirectionalLight:  # overcast: weak, very soft sun
        a.light_component.set_editor_property("atmosphere_sun_light", True)
        a.light_component.set_editor_property("intensity", 2.5)
        a.light_component.set_editor_property("light_source_angle", 25.0)
    if cls is unreal.ExponentialHeightFog:  # grey haze hides the horizon
        fog = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fog.set_editor_property("fog_density", 0.08)
        fog.set_editor_property("fog_height_falloff", 0.08)
        fog.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.42, 0.43, 0.45, 1.0))

# Fixed exposure instead of auto exposure, so the concrete reads light grey like the Sketchfab preview.
pp = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
pp.set_editor_property("unbound", True)
settings = pp.get_editor_property("settings")
for k, v in {"override_auto_exposure_method": True, "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
             "override_auto_exposure_bias": True, "auto_exposure_bias": 10.0,
             "override_color_saturation": True, "color_saturation": unreal.Vector4(0.85, 0.85, 0.85, 1.0)}.items():
    settings.set_editor_property(k, v)
pp.set_editor_property("settings", settings)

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

tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
materials = {}
for slot, image in SLOT_TEXTURES.items():
    path = os.path.join(TEX_DIR, image)
    if not TEX_DIR or not os.path.isfile(path):
        continue
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", f"{DEST}/Textures")
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    tex = unreal.EditorAssetLibrary.load_asset(task.get_editor_property("imported_object_paths")[0])
    mat = tools.create_asset(f"M_{slot.capitalize()}", f"{DEST}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    sample = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", tex)
    mel.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mat.set_editor_property("two_sided", True)  # Blender export: the ground's normals face down
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    materials[slot] = mat

textured = 0
for a in kept:
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = comp.static_mesh
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            names = {str(sm.get_editor_property("material_slot_name")).lower()}
            if sm.get_editor_property("material_interface"):
                names.add(sm.get_editor_property("material_interface").get_name().lower())
            mat = next((materials[k] for k in materials if k in names), None)
            if mat:
                mesh.set_material(i, mat)
                textured += 1
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)

# PlayerStart on the widest piece (assumed to be the ground), at the open spot nearest its centre.
def footprint(a):
    _, ext = a.get_actor_bounds(False)
    return ext.x * ext.y
ground = max(kept, key=footprint)
g_origin, g_ext = ground.get_actor_bounds(False)
others = [a.get_actor_bounds(False) for a in kept if a != ground]


def blocked(x, y, margin=150.0):
    return any(abs(x - o.x) < e.x + margin and abs(y - o.y) < e.y + margin for o, e in others)


candidates = sorted(((g_origin.x + dx, g_origin.y + dy) for dx in range(-4000, 4001, 250) for dy in range(-4000, 4001, 250)),
                    key=lambda p: (p[0] - g_origin.x) ** 2 + (p[1] - g_origin.y) ** 2)
x, y = next((p for p in candidates if not blocked(*p)), (g_origin.x, g_origin.y))
start = unreal.Vector(x, y, g_origin.z + g_ext.z + 100.0)
actors.spawn_actor_from_class(unreal.PlayerStart, start)

levels.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
lo = [a.get_actor_bounds(False) for a in kept]
unreal.log(f"build_outdoor_range: {len(kept)} mesh actors, {len(new) - len(kept)} empties removed, {meshes} meshes "
           f"{len(materials)} materials, {textured} slots textured, "
           f"complex-as-simple, ground={ground.get_actor_label()} ext={g_ext}, PlayerStart at {start}")
