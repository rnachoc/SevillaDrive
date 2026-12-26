"""Saca el coche en FBX para Unreal, más los materiales y las medidas que necesita la física."""

import json
from collections.abc import Sequence
from pathlib import Path

import bpy

from . import body, scene, wheels

BODY_BOXES_M = [
    ((-2.38, -0.88, 0.19), (2.20, 0.88, 0.90)),
    ((-1.45, -0.62, 0.90), (0.50, 0.62, 1.40)),
]


def write(folder: Path, looks: dict[str, dict]) -> None:
    """La rueda y la pinza salen una sola vez, en el origen y con la cara exterior hacia la derecha del coche."""
    folder.mkdir(parents=True, exist_ok=True)
    pieces = ("Neumatico_", "Llanta_", "Disco_", "Pinza_")
    shell = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(pieces)]
    _save(folder / "SM_Car_Body.fbx", shell)
    _save(folder / "SM_Car_Wheel.fbx", [_single(name, mesh) for name, mesh in (("Neumatico", wheels.tyre()), ("Llanta", wheels.rim()), ("Disco", wheels.disc()))])
    _save(folder / "SM_Car_Caliper.fbx", [_single("Pinza", wheels.caliper(0.0))])
    centers = {corner: (axle, side * body.TRACK_HALF, body.WHEEL_RADIUS)
               for corner, axle, side in (("FL", body.AXLE_X, 1), ("FR", body.AXLE_X, -1), ("BL", -body.AXLE_X, 1), ("BR", -body.AXLE_X, -1))}
    data = {"materials": looks, "wheel_centers_m": centers, "wheel_radius_m": body.WHEEL_RADIUS, "body_boxes_m": BODY_BOXES_M}
    (folder / "car.json").write_text(json.dumps(data, indent=1), encoding="utf-8")


def _single(material: str, mesh: wheels.Mesh) -> bpy.types.Object:
    points, faces = mesh
    return scene.add_mesh(f"{material}_Unreal", points * [1, -1, 1], faces, bpy.data.materials[material])


def _save(path: Path, objects: Sequence[bpy.types.Object]) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                             mesh_smooth_type="OFF", use_triangles=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
