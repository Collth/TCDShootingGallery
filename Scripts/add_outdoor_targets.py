"""Add scoring pop-up targets (BP_PopupTarget) and invisible edge walls to Lvl_Outdoor.
BP_PopupTarget is built in the editor (Content/OutdoorRange/Targets); this script only places it.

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
# (distance from spawn, number of targets). 50 m runs off the round map from this spawn, so 40 m is the far band.
BANDS_M = [(10, 2), (20, 2), (25, 2), (30, 2), (35, 2), (40, 2), (50, 2)]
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


def import_target():
    mesh = next(a for a in import_file(os.path.join(SRC_DIR, "target_humanoid.fbx"), DEST, static_mesh=True) if isinstance(a, unreal.StaticMesh))
    albedo = import_file(os.path.join(SRC_DIR, "target_humanoid_ALBEDO.png"), f"{DEST}/Textures")[0]
    rough = import_file(os.path.join(SRC_DIR, "target_humanoid_ROUGHNESS.png"), f"{DEST}/Textures")[0]
    mel = unreal.MaterialEditingLibrary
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
    return mesh, mat


# Mesh + material (the FBX does not link its textures). On a rerun, reuse what is already imported.
mat_path = f"{DEST}/M_HumanoidTarget"
if lib.does_asset_exist(f"{DEST}/target_humanoid") and lib.does_asset_exist(mat_path):
    mesh, mat = lib.load_asset(f"{DEST}/target_humanoid"), lib.load_asset(mat_path)
else:
    mesh, mat = import_target()

# Remove what an earlier run of this script placed.
for a in actors.get_all_level_actors():
    if a.get_folder_path() in ("OutdoorRange/Targets", "OutdoorRange/EdgeWalls"):
        actors.destroy_actor(a)

level_actors = actors.get_all_level_actors()
ground = next(a for a in level_actors if a.get_actor_label().lower().startswith("ground"))
g_origin, g_ext = ground.get_actor_bounds(False)
g_top = g_origin.z + g_ext.z
player_start = next(a for a in level_actors if isinstance(a, unreal.PlayerStart))
start = player_start.get_actor_location()
radius = g_ext.x  # the ground is a round disc, not a square


def off_ground(x, y, margin=300.0):
    return math.hypot(x - g_origin.x, y - g_origin.y) > radius - margin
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
        if blocked(x, y) or off_ground(x, y):
            break
        run = d
    return run


yaw = max(range(0, 360, 15), key=clear_run)
fwd = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)
right = unreal.Vector(-fwd.y, fwd.x, 0)

# Spawn looking downrange, at the targets.
player_start.set_actor_rotation(unreal.Rotator(0, 0, yaw), False)


# Which way the printed silhouette faces, in mesh space: area-weighted normal of the triangles whose UVs
# sit on the right half of the albedo (the left half is the plywood).
def printed_face_yaw(static_mesh):
    total = unreal.Vector(0, 0, 0)
    for section in range(static_mesh.get_num_sections(0)):
        verts, tris, normals, uvs, _ = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(static_mesh, 0, section)[:5]
        for i in range(0, len(tris), 3):
            idx = tris[i:i + 3]
            if sum(uvs[j].x for j in idx) / 3 > 0.5:
                for j in idx:
                    total += normals[j]
    assert total.length() > 0, "add_outdoor_targets: no printed faces found on the target mesh"
    return math.degrees(math.atan2(total.y, total.x))


m_ext = mesh.get_bounding_box().max - mesh.get_bounding_box().min
face_yaw = printed_face_yaw(mesh)
base_z = g_top - mesh.get_bounding_box().min.z

def spawn_mesh(static_mesh, loc, rot):
    a = actors.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
    a.static_mesh_component.set_static_mesh(static_mesh)
    return a


def line_of_sight(p):
    """No building between the spawn and p (2D check against building bounds)."""
    d = math.hypot(p.x - start.x, p.y - start.y)
    for s in range(100, int(d) - 100, 100):
        f = s / d
        if blocked(start.x + (p.x - start.x) * f, start.y + (p.y - start.y) * f, margin=-100.0):  # corners may hide part of a target
            return False
    return True


# Pop-up targets (BP_PopupTarget: stand 2-4 s, flat 1-3 s, a hit knocks it flat) spread across a 180 degree
# view in distance bands; evenly spaced by angle inside each band.
popup_class = lib.load_blueprint_class(f"{DEST}/BP_PopupTarget")
placed = []
for dist, count in BANDS_M:
    spots = []
    for off in range(-90, 91, 5):
        a = math.radians(yaw + off)
        p = start + unreal.Vector(math.cos(a), math.sin(a), 0) * (dist * 100.0)
        if not blocked(p.x, p.y, margin=150.0) and not off_ground(p.x, p.y) and line_of_sight(p):
            spots.append(p)
    for k in range(min(count, len(spots))):
        p = spots[round(k * (len(spots) - 1) / max(count - 1, 1))] if count > 1 else spots[len(spots) // 2]
        to_player = math.degrees(math.atan2(start.y - p.y, start.x - p.x))
        t = actors.spawn_actor_from_class(popup_class, unreal.Vector(p.x, p.y, g_top), unreal.Rotator(0, 0, to_player - face_yaw))
        t.set_actor_label(f"PopupTarget_{dist}m_{len(placed) + 1}")
        t.set_folder_path("OutdoorRange/Targets")
        t.tags = ["Target"]
        placed.append(t.get_actor_label())

# Invisible ring of walls just inside the edge of the round ground so the player cannot walk off.
cube = lib.load_asset("/Engine/BasicShapes/Cube.Cube")  # 100 cm cube with box collision
SEGMENTS = 36
ring_r = radius - WALL_THICKNESS
seg_len = 2 * math.pi * ring_r / SEGMENTS * 1.1  # overlap so there are no gaps between segments
for i in range(SEGMENTS):
    ang = 360.0 * i / SEGMENTS
    loc = unreal.Vector(g_origin.x + ring_r * math.cos(math.radians(ang)),
                        g_origin.y + ring_r * math.sin(math.radians(ang)), g_top + WALL_HEIGHT / 2)
    w = spawn_mesh(cube, loc, unreal.Rotator(0, 0, ang + 90))  # local X along the tangent
    w.set_actor_scale3d(unreal.Vector(seg_len, WALL_THICKNESS, WALL_HEIGHT) / 100.0)
    w.set_actor_label(f"EdgeWall_{i:02d}")
    w.set_folder_path("OutdoorRange/EdgeWalls")
    w.set_actor_hidden_in_game(True)
    w.static_mesh_component.set_collision_profile_name("BlockAll")
    w.static_mesh_component.set_editor_property("cast_shadow", False)

assert placed, "build: no open ground downrange for targets"
levels.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log(f"add_outdoor_targets: downrange yaw {yaw} (clear {clear_run(yaw) / 100:.0f} m), {len(placed)} targets: {placed}; "
           f"mesh ext {m_ext}, printed face yaw {face_yaw:.0f}; PlayerStart yaw {yaw}; {SEGMENTS} wall segments, ring r {ring_r:.0f}")
