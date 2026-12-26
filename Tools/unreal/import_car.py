"""Importa el coche que genera Tools/blender/build_car.py y monta BP_SportsCar con él.

Uso: Tools/unreal/import_car.ps1, que antes lo genera en Blender.
"""

import json
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from build_test_track import CAR_MESHES, build_car, build_input, load_or_create, material_lib, save, tools

DATA = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "coche", "unreal"))
MATERIALS = "/Game/Cars/Materials"
M_TO_CM = 100.0
CLEAR_COAT_ROUGHNESS = 0.03
# Paso de 1/32 cm: las juntas y los cristales van a menos de 2 mm de la chapa.
NANITE_POSITION_PRECISION = 5
FALLBACK_TRIANGLES = 0.1
Property = unreal.MaterialProperty


def to_unreal(point: list[float]) -> unreal.Vector:
    """De Blender (metros, Y a la izquierda) a Unreal (centímetros, Y a la derecha)."""
    return unreal.Vector(point[0] * M_TO_CM, -point[1] * M_TO_CM, point[2] * M_TO_CM)


def build_material(name: str, look: dict) -> unreal.Material:
    material = load_or_create(MATERIALS, f"M_Car_{name}", unreal.Material, unreal.MaterialFactoryNew())
    material_lib.delete_all_material_expressions(material)
    coat = look.get("coat", 0.0)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLEAR_COAT if coat else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    color = material_lib.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    color.set_editor_property("constant", unreal.LinearColor(*look["color"], 1.0))
    material_lib.connect_material_property(color, "", Property.MP_BASE_COLOR)
    scalars = {Property.MP_ROUGHNESS: look["roughness"], Property.MP_METALLIC: look.get("metallic", 0.0)}
    if coat:
        # En este modelo los canales personalizados son la capa de barniz y su rugosidad.
        scalars.update({Property.MP_CUSTOM_DATA0: coat, Property.MP_CUSTOM_DATA1: CLEAR_COAT_ROUGHNESS})
    for index, (channel, value) in enumerate(scalars.items()):
        node = material_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200 + 100 * index)
        node.set_editor_property("r", value)
        if not material_lib.connect_material_property(node, "", channel):
            raise RuntimeError(f"No se pudo conectar {channel} en {name}")
    if "glow" in look:
        glow = material_lib.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -400, 700)
        glow.set_editor_property("constant", unreal.LinearColor(*(channel * look["glow"] for channel in look["color"]), 1.0))
        material_lib.connect_material_property(glow, "", Property.MP_EMISSIVE_COLOR)
    # Sin esta marca el juego empaquetado dibuja la copia simplificada en lugar de la malla completa.
    material_lib.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE, True)
    material_lib.recompile_material(material)
    if not material_lib.has_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE):
        raise RuntimeError(f"{name} no admite Nanite")
    save(material)
    return material


def import_mesh(name: str, materials: dict[str, unreal.Material]) -> unreal.StaticMesh:
    options = unreal.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    mesh_options = options.get_editor_property("static_mesh_import_data")
    mesh_options.set_editor_property("combine_meshes", True)
    mesh_options.set_editor_property("auto_generate_collision", False)
    mesh_options.set_editor_property("generate_lightmap_u_vs", False)
    mesh_options.set_editor_property("build_nanite", True)
    mesh_options.set_editor_property("remove_degenerates", False)
    mesh_options.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)

    source = os.path.join(DATA, f"{name}.fbx")
    path = f"{CAR_MESHES}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        # Se importa de cero: reimportar pide el origen, que se borra al guardar. build_car vuelve a enlazar la malla.
        if not unreal.EditorAssetLibrary.delete_asset(path):
            raise RuntimeError(f"No se pudo borrar {path}")
    task = unreal.AssetImportTask()
    for prop, value in {"filename": source, "destination_path": CAR_MESHES, "destination_name": name,
                        "automated": True, "replace_existing": True, "save": False, "options": options, "factory": unreal.FbxFactory()}.items():
        task.set_editor_property(prop, value)
    tools.import_asset_tasks([task])
    mesh = unreal.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"No se pudo importar {name}")

    for index, slot in enumerate(mesh.get_editor_property("static_materials")):
        mesh.set_material(index, materials[str(slot.get_editor_property("material_slot_name"))])
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("position_precision", NANITE_POSITION_PRECISION)
    nanite.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
    nanite.set_editor_property("fallback_percent_triangles", FALLBACK_TRIANGLES)
    mesh.set_editor_property("nanite_settings", nanite)
    unreal.SevillaCarBuilder.forget_import_source(mesh)
    box = mesh.get_bounding_box()
    unreal.log(f"{name}: {mesh.get_num_triangles(0)} triangulos, min {box.min}, max {box.max}")
    save(mesh)
    return mesh


def build_chassis(data: dict) -> None:
    centers = {f"Phys_Wheel_{corner}": to_unreal(center) for corner, center in data["wheel_centers_m"].items()}
    boxes = []
    for low, high in data["body_boxes_m"]:
        a, b = to_unreal(low), to_unreal(high)
        boxes.append(unreal.Box(unreal.Vector(a.x, b.y, a.z), unreal.Vector(b.x, a.y, b.z)))
    if unreal.SevillaCarBuilder.build_chassis(CAR_MESHES, centers, boxes) is None:
        raise RuntimeError("No se pudo crear el chasis")
    for name in ("SK_Car", "PA_Car", "SKM_Car"):
        save(unreal.load_asset(f"{CAR_MESHES}/{name}"))


def main() -> None:
    with open(os.path.join(DATA, "car.json"), encoding="utf-8") as file:
        data = json.load(file)
    materials = {name: build_material(name, look) for name, look in data["materials"].items()}
    for name in ("SM_Car_Body", "SM_Car_Wheel", "SM_Car_Caliper"):
        import_mesh(name, materials)
    build_chassis(data)
    build_car(*build_input())
    unreal.log("Coche importado")


if __name__ == "__main__":
    main()
