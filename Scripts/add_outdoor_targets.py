"""Add scoring humanoid targets and invisible edge walls to Lvl_Outdoor.

Run with the editor closed:
UnrealEditor-Cmd.exe TCDShootingGallery.uproject -run=pythonscript -EnablePlugins=PythonScriptPlugin -script="<abs path to this file> <folder with target_humanoid.fbx and its textures>"
Use forward slashes in paths (the commandlet eats backslashes).

Targets are tagged "Target", which the weapon system's OnTargetHit (and the HUD score) listens for.
"""
import math
import os
import sys
import unreal

SRC_DIR = sys.argv[1]
MAP = "/Game/OutdoorRange/Lvl_Outdoor"
DEST = "/Game/OutdoorRange/Targets"
DISTANCES_M = [10, 20, 30, 45, 60]   # rows downrange from the PlayerStart
LATERAL_M = [-6, 0, 6]               # spread across each row
WALL_HEIGHT, WALL_THICKNESS = 1500.0, 100.0

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
levels.load_level(MAP)


def import_file(path, dest, static_mesh=False):
    task = unreal.AssetImportTask()
    if static_mesh:  # the FBX carries a skeleton + anim; we only want a prop. Interchange ignores task options, so use the legacy FBX importer.
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX False")
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.static_mesh_import_data.set_editor_property("combine_meshes", True)
        task.set_editor_property("options", ui)
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    return [lib.load_asset(p) for p in task.get_editor_property("imported_object_paths")]


# Mesh + material (the FBX does not link its textures).
mesh = next(a for a in import_file(os.path.join(SRC_DIR, "target_humanoid.fbx"), DEST, static_mesh=True) if isinstance(a, unreal.StaticMesh))
albedo = import_file(os.path.join(SRC_DIR, "target_humanoid_ALBEDO.png"), f"{DEST}/Textures")[0]
rough = import_file(os.path.join(SRC_DIR, "target_humanoid_ROUGHNESS.png"), f"{DEST}/Textures")[0]
mel = unreal.MaterialEditingLibrary
mat_path = f"{DEST}/M_HumanoidTarget"
if lib.does_asset_exist(mat_path):
    lib.delete_asset(mat_path)
mat = tools.create_asset("M_HumanoidTarget", DEST, unreal.Material, unreal.MaterialFactoryNew())
s1 = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -400, -100)
s1.set_editor_property("texture", albedo)
mel.connect_material_property(s1, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
s2 = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -400, 200)
s2.set_editor_property("texture", rough)
s2.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
mel.connect_material_property(s2, "R", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(mat)
lib.save_loaded_asset(mat)
for i in range(len(mesh.get_editor_property("static_materials"))):
    mesh.set_material(i, mat)
mesh.get_editor_property("body_setup").set_editor_property(
    "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)  # bullets hit the silhouette, not a box
lib.save_loaded_asset(mesh)

# Remove what an earlier run of this script placed.
for a in actors.get_all_level_actors():
    if a.get_folder_path() in ("OutdoorRange/Targets", "OutdoorRange/EdgeWalls"):
        actors.destroy_actor(a)

level_actors = actors.get_all_level_actors()
ground = next(a for a in level_actors if a.get_actor_label().lower().startswith("ground"))
g_origin, g_ext = ground.get_actor_bounds(False)
g_top = g_origin.z + g_ext.z
start = next(a for a in level_actors if isinstance(a, unreal.PlayerStart)).get_actor_location()
buildings = [a.get_actor_bounds(False) for a in level_actors
             if a.get_folder_path() == "OutdoorRange" and a != ground and "road" not in a.get_actor_label().lower()]


def blocked(x, y, margin=200.0):
    return any(abs(x - o.x) < e.x + margin and abs(y - o.y) < e.y + margin for o, e in buildings)


# Downrange = the open direction from the PlayerStart with the longest clear run.
def clear_run(yaw):
    dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    run = 0
    for d in range(200, 8000, 200):
        x, y = start.x + dx * d, start.y + dy * d
        if blocked(x, y) or abs(x - g_origin.x) > g_ext.x - 300 or abs(y - g_origin.y) > g_ext.y - 300:
            break
        run = d
    return run


yaw = max(range(0, 360, 15), key=clear_run)
fwd = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)
right = unreal.Vector(-fwd.y, fwd.x, 0)

# The target's thin axis is the way it faces; turn that axis toward the PlayerStart.
m_ext = mesh.get_bounding_box().max - mesh.get_bounding_box().min
face_offset = 0.0 if m_ext.x < m_ext.y else -90.0
base_z = g_top - mesh.get_bounding_box().min.z

def spawn_mesh(static_mesh, loc, rot):
    a = actors.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
    a.static_mesh_component.set_static_mesh(static_mesh)
    return a


placed = []
for dist in DISTANCES_M:
    for lat in LATERAL_M:
        p = start + fwd * (dist * 100.0) + right * (lat * 100.0 + (dist % 20) * 15.0)
        if blocked(p.x, p.y) or abs(p.x - g_origin.x) > g_ext.x - 300 or abs(p.y - g_origin.y) > g_ext.y - 300:
            continue
        t = spawn_mesh(mesh, unreal.Vector(p.x, p.y, base_z), unreal.Rotator(0, 0, yaw + 180 + face_offset))
        t.set_actor_label(f"Target_{dist}m_{len(placed) + 1}")
        t.set_folder_path("OutdoorRange/Targets")
        t.tags = ["Target"]
        placed.append(t.get_actor_label())

# Invisible walls on the four edges of the ground so the player cannot walk off.
cube = lib.load_asset("/Engine/BasicShapes/Cube.Cube")  # 100 cm cube with box collision
for name, offset, size in [
        ("North", unreal.Vector(g_ext.x, 0, 0), unreal.Vector(WALL_THICKNESS, g_ext.y * 2 + WALL_THICKNESS * 2, WALL_HEIGHT)),
        ("South", unreal.Vector(-g_ext.x, 0, 0), unreal.Vector(WALL_THICKNESS, g_ext.y * 2 + WALL_THICKNESS * 2, WALL_HEIGHT)),
        ("East", unreal.Vector(0, g_ext.y, 0), unreal.Vector(g_ext.x * 2 + WALL_THICKNESS * 2, WALL_THICKNESS, WALL_HEIGHT)),
        ("West", unreal.Vector(0, -g_ext.y, 0), unreal.Vector(g_ext.x * 2 + WALL_THICKNESS * 2, WALL_THICKNESS, WALL_HEIGHT))]:
    outward = unreal.Vector(math.copysign(WALL_THICKNESS / 2, offset.x) if offset.x else 0,
                            math.copysign(WALL_THICKNESS / 2, offset.y) if offset.y else 0, 0)
    loc = unreal.Vector(g_origin.x + offset.x + outward.x, g_origin.y + offset.y + outward.y, g_top + WALL_HEIGHT / 2)
    w = spawn_mesh(cube, loc, unreal.Rotator(0, 0, 0))
    w.set_actor_scale3d(size / 100.0)
    w.set_actor_label(f"EdgeWall_{name}")
    w.set_folder_path("OutdoorRange/EdgeWalls")
    w.set_actor_hidden_in_game(True)
    w.static_mesh_component.set_collision_profile_name("BlockAll")
    w.static_mesh_component.set_editor_property("cast_shadow", False)

assert placed, "build: no open ground downrange for targets"
levels.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log(f"add_outdoor_targets: downrange yaw {yaw} (clear {clear_run(yaw) / 100:.0f} m), {len(placed)} targets: {placed}; "
           f"mesh ext {m_ext}; walls around ground ext {g_ext} top {g_top}")
