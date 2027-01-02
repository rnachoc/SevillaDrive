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

from build_test_track import Track, assets, save
from street_materials import build_materials
from street_scene import MARK, fingerprint, import_pieces, place_bridge, place_street, place_trees, read_kit, sunset
from traffic_scene import place_parked, place_traffic

DATA = os.path.join(HERE, "..", "geo", "data", "out")
MESHES = "/Game/Sevilla/Meshes"
MAP_PATH = "/Game/Maps/Sevilla"
CM_TO_M = 0.01
START_HEIGHT_M = 0.6
FALL_DEPTH_M = 15.0
SMOOTH_MATERIALS = {"Calle", "Suelo", "Acera", "Tierra", "Cesped", "Albero", "Muelle", "CarrilBici", "Pintura", "Agua"}
NO_COLLISION = ("SM_Rio", "SM_Marcas")


def unchanged(mark: str) -> list[unreal.StaticMesh]:
    """Mallas ya importadas del mismo archivo, si están todas. La etiqueta acaba en cuántas eran."""
    found = [mesh for mesh in map(assets.load_asset, assets.list_assets(MESHES, recursive=True)) if assets.get_metadata_tag(mesh, MARK).startswith(mark)]
    return found if found and assets.get_metadata_tag(found[0], MARK) == f"{mark}:{len(found)}" else []


def import_meshes(materials: dict[str, unreal.MaterialInterface]) -> list[unreal.StaticMesh]:
    sharp = [name for name in materials if name not in SMOOTH_MATERIALS]
    meshes: list[unreal.StaticMesh] = []
    for name in ("ground", "buildings"):
        path = os.path.normpath(os.path.join(DATA, f"{name}.svq"))
        nanite = name != "ground"
        mark = fingerprint(path, sharp, nanite)
        if ready := unchanged(mark):
            meshes.extend(ready)
            continue
        imported = unreal.SevillaMeshImporter.import_meshes(path, MESHES, materials, sharp, nanite)
        if not imported:
            raise RuntimeError(f"No se pudo importar {path}")
        for mesh in imported:
            assets.set_metadata_tag(mesh, MARK, f"{mark}:{len(imported)}")
            save(mesh)
        meshes.extend(imported)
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
        if mesh.get_name().startswith(NO_COLLISION):
            component.set_collision_profile_name("NoCollision")


def place_route(track: Track, circuit: dict) -> None:
    points = [unreal.Vector(*point) for point in circuit["points_cm"]]
    route = track.spawn(unreal.CircuitRoute, label="Circuito")
    route.set_editor_property("points", points)
    start, ahead = points[0], points[2]
    yaw = unreal.MathLibrary.find_look_at_rotation(start, ahead).yaw
    track.spawn(unreal.PlayerStart, start.x * CM_TO_M, start.y * CM_TO_M, start.z * CM_TO_M + START_HEIGHT_M, yaw, label="Salida")


def build_map(meshes: list[unreal.StaticMesh], pieces: dict[str, unreal.StaticMesh], kit: dict, materials: dict[str, unreal.MaterialInterface], circuit: dict) -> int:
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    exists = assets.does_asset_exist(MAP_PATH)
    if not (levels.load_level(MAP_PATH) if exists else levels.new_level(MAP_PATH)):
        raise RuntimeError(f"No se pudo abrir {MAP_PATH}")
    track = Track({})
    track.clear()
    place_meshes(track, meshes)
    place_route(track, circuit)
    total = place_street(track, kit, pieces, materials) + place_trees(track, pieces, materials)
    place_bridge(track, kit, pieces, materials)
    total += place_parked(track, kit, pieces, materials)
    place_traffic(track, kit, pieces)
    sunset(track)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("kill_z", circuit["water_level_cm"] - FALL_DEPTH_M / CM_TO_M)
    if not levels.save_current_level():
        raise RuntimeError("No se pudo guardar el mapa")
    return total


def main() -> None:
    with open(os.path.join(DATA, "circuit.json"), encoding="utf-8") as file:
        circuit = json.load(file)
    kit = read_kit()
    materials = build_materials(kit["looks"])
    meshes, pieces = import_meshes(materials), import_pieces(kit, materials)
    total = build_map(meshes, pieces, kit, materials, circuit)
    delete_stale_meshes(meshes)
    unreal.log(f"Mapa de Sevilla generado con {len(meshes)} mallas y {total} piezas")


if __name__ == "__main__":
    main()
