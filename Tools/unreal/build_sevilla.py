"""Crea el mapa de Sevilla con los datos de Tools/geo/data/out.

Uso: Tools/unreal/build_sevilla.ps1, que antes regenera los datos.

Se puede repetir: sustituye las mallas y el mapa, y borra las mallas que ya no están en los datos.
"""

import json
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from build_test_track import MATERIALS, Track, assets, constant_material, load, save

DATA = os.path.join(HERE, "..", "geo", "data", "out")
MESHES = "/Game/Sevilla/Meshes"
MAP_PATH = "/Game/Maps/Sevilla"
CM_TO_M = 0.01
START_HEIGHT_M = 0.6
FALL_DEPTH_M = 15.0
SHARP_MATERIALS = ["Muro", "Edificio"]


def build_materials() -> dict[str, unreal.MaterialInterface]:
    physical = load(f"{MATERIALS}/PM_Asphalt")
    colors = {
        "Suelo": ((0.30, 0.27, 0.22), 0.9),
        "Muro": ((0.38, 0.35, 0.30), 0.9),
        "Agua": ((0.02, 0.07, 0.07), 0.15),
        "Edificio": ((0.62, 0.56, 0.46), 0.85),
    }
    materials = {name: constant_material(f"M_Blockout{name}", *look) for name, look in colors.items()}
    for material in materials.values():
        material.set_editor_property("phys_material", physical)
        save(material)
    return {"Calle": load(f"{MATERIALS}/M_TestAsphalt"), **materials}


def import_meshes(materials: dict[str, unreal.MaterialInterface]) -> list[unreal.StaticMesh]:
    meshes: list[unreal.StaticMesh] = []
    for name in ("ground", "buildings"):
        path = os.path.normpath(os.path.join(DATA, f"{name}.svq"))
        imported = unreal.SevillaMeshImporter.import_meshes(path, MESHES, materials, SHARP_MATERIALS)
        if not imported:
            raise RuntimeError(f"No se pudo importar {path}")
        meshes.extend(imported)
    for mesh in meshes:
        save(mesh)
    return meshes


def delete_stale_meshes(meshes: list[unreal.StaticMesh]) -> None:
    current = {mesh.get_path_name() for mesh in meshes}
    for path in assets.list_assets(MESHES, recursive=True):
        if path not in current and not assets.delete_asset(path):
            raise RuntimeError(f"No se pudo borrar {path}")


def place_meshes(track: Track, meshes: list[unreal.StaticMesh]) -> None:
    for mesh in meshes:
        actor = track.spawn(unreal.StaticMeshActor, label=mesh.get_name())
        component = actor.static_mesh_component
        component.set_static_mesh(mesh)
        if mesh.get_name() == "SM_Rio":
            component.set_collision_profile_name("NoCollision")


def place_route(track: Track, circuit: dict) -> None:
    points = [unreal.Vector(*point) for point in circuit["points_cm"]]
    route = track.spawn(unreal.CircuitRoute, label="Circuito")
    route.set_editor_property("points", points)
    start, ahead = points[0], points[2]
    yaw = unreal.MathLibrary.find_look_at_rotation(start, ahead).yaw
    track.spawn(unreal.PlayerStart, start.x * CM_TO_M, start.y * CM_TO_M, start.z * CM_TO_M + START_HEIGHT_M, yaw, label="Salida")


def build_map(meshes: list[unreal.StaticMesh], circuit: dict) -> None:
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    exists = assets.does_asset_exist(MAP_PATH)
    if not (levels.load_level(MAP_PATH) if exists else levels.new_level(MAP_PATH)):
        raise RuntimeError(f"No se pudo abrir {MAP_PATH}")
    track = Track({})
    track.clear()
    place_meshes(track, meshes)
    place_route(track, circuit)
    track.lighting()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("kill_z", circuit["water_level_cm"] - FALL_DEPTH_M / CM_TO_M)
    if not levels.save_current_level():
        raise RuntimeError("No se pudo guardar el mapa")


def main() -> None:
    with open(os.path.join(DATA, "circuit.json"), encoding="utf-8") as file:
        circuit = json.load(file)
    meshes = import_meshes(build_materials())
    build_map(meshes, circuit)
    delete_stale_meshes(meshes)
    unreal.log(f"Mapa de Sevilla generado con {len(meshes)} mallas")


if __name__ == "__main__":
    main()
