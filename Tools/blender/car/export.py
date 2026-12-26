"""Saca el coche en FBX para Unreal, más los materiales y las medidas que necesita la física."""

import json
from collections.abc import Collection, Sequence
from pathlib import Path

import bpy

from . import body, scene, wheels

BODY_BOXES_M = [
    ((-2.38, -0.88, 0.19), (2.20, 0.88, 0.90)),
    ((-1.45, -0.62, 0.90), (0.50, 0.62, 1.40)),
]

# Lo que gira con la rueda: nombre, material y malla.
WHEEL_PIECES = [("Neumatico", "Neumatico", wheels.tyre), ("Llanta", "Llanta", wheels.rim), ("Filo", "Cromo", wheels.lip), ("Tornillos", "Tornillo", wheels.bolts), ("Tapa", "NegroBrillo", wheels.cap),
                ("Disco", "Disco", wheels.disc), ("Campana", "Tornillo", wheels.bell)]


# Piezas que van juntas en cada malla, por el principio de su nombre. Lo que no está aquí es de la carrocería.
PANELS = {
    "Interior": ("Aireadores", "AroPrincipal", "Asiento", "Bandeja", "Consola", "ForroTecho", "ForroCostado", "Mamparo", "Pantalla", "RadiosVolante", "Salpicadero", "SueloHabitaculo", "Volante"),
    "Bonnet": ("Capo",),
    "Boot": ("Maletero", "FondoMatricula", "Matricula_", "PortaMatriculaTrasera", "LuzMatricula", "MolduraMatricula", "Aleron"),
}
DOORS = {
    "F": ("PuertaDelantera", "MarcoDelantero", "ForroPuertaDelantera", "ForroMarcoDelantero", "TiradorDelantero", "InsertoDelantero", "Retrovisor", "Intermitente", "Espejo", "Brazo_"),
    "B": ("PuertaTrasera", "MarcoTrasero", "ForroPuertaTrasera", "ForroMarcoTrasero", "TiradorTrasero", "InsertoTrasero"),
}
LOCAL_BODY, LOCAL_WHEEL = "Emblema_", "Tapa_Emblema_"


def panel(name: str, material: str, glasses: Collection[str]) -> str:
    """Malla a la que va una pieza. El cristal va aparte porque Nanite no dibuja transparencias."""
    if name.startswith(LOCAL_BODY):
        return "LocalBody"
    if material in glasses:
        return "Glass"
    for corner, starts in DOORS.items():
        if name.startswith(starts):
            return f"Door{corner}{name[-1]}"
    return next((key for key, starts in PANELS.items() if f"{name}_".startswith(starts)), "Body")


def write(folder: Path, looks: dict[str, dict], glasses: dict[str, tuple]) -> None:
    """La rueda y la pinza salen una sola vez, en el origen y con la cara exterior hacia la derecha del coche."""
    folder.mkdir(parents=True, exist_ok=True)
    turning = ("Pinza_", *(f"{name}_" for name, *_ in WHEEL_PIECES))
    groups: dict[str, list[bpy.types.Object]] = {}
    for obj in bpy.data.objects:
        if obj.type == "MESH" and not obj.name.startswith(turning):
            groups.setdefault(panel(obj.name, obj.data.materials[0].name, glasses), []).append(obj)
    badge = bpy.data.objects.get(f"{LOCAL_WHEEL}FR")
    if badge:
        groups["LocalWheel"] = [_centered(badge, (body.AXLE_X, -body.TRACK_HALF, body.WHEEL_RADIUS))]
    groups["Wheel"] = [_single(name, look, make()) for name, look, make in WHEEL_PIECES]
    groups["Caliper"] = [_single("Pinza", "Pinza", wheels.caliper(0.0))]
    for name, objects in groups.items():
        _save(folder / f"SM_Car_{name}.fbx", objects)
    centers = {corner: (axle, side * body.TRACK_HALF, body.WHEEL_RADIUS)
               for corner, axle, side in (("FL", body.AXLE_X, 1), ("FR", body.AXLE_X, -1), ("BL", -body.AXLE_X, 1), ("BR", -body.AXLE_X, -1))}
    data = {"materials": looks, "glasses": glasses, "meshes": sorted(groups), "wheel_centers_m": centers, "wheel_radius_m": body.WHEEL_RADIUS, "body_boxes_m": BODY_BOXES_M}
    (folder / "car.json").write_text(json.dumps(data, indent=1), encoding="utf-8")


def _centered(source: bpy.types.Object, center: Sequence[float]) -> bpy.types.Object:
    points = [[v.co[k] - center[k] for k in range(3)] for v in source.data.vertices]
    return scene.add_mesh(f"{source.name}_Unreal", points, [tuple(p.vertices) for p in source.data.polygons], source.data.materials[0])


def _single(name: str, material: str, mesh: wheels.Mesh) -> bpy.types.Object:
    points, faces = mesh
    return scene.add_mesh(f"{name}_Unreal", points * [1, -1, 1], faces, bpy.data.materials[material])


def _save(path: Path, objects: Sequence[bpy.types.Object]) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                             mesh_smooth_type="OFF", use_triangles=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
