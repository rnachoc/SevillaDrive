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
MATERIALS = "/Game/Cars/Surfaces"
LOCAL_MESHES = "/Game/Cars/Local"
M_TO_CM = 100.0
CLEAR_COAT_ROUGHNESS = 0.03
GLASS_ROUGHNESS = 0.02
# Reciben la posición en la pieza (P) y la distancia a la cámara (D), en centímetros, y devuelven un factor.
HASH = "float3 c = floor(P * 25.0); float h = frac(sin(dot(c, float3(12.9898, 78.233, 37.719))) * 43758.5453);"
FINISHES = {
    "metalizado": HASH + " return 0.5 + 2.5 * lerp(0.2, h * h * h * h, saturate(1.0 - D / 700.0));",
    "grano": HASH + " return 0.9 + 0.2 * lerp(0.5, h, saturate(1.0 - D / 400.0));",
    "trenzado": "float2 t = floor(float2(P.y, P.x + P.z) * 2.5); float turn = fmod(t.x + t.y + 8000.0, 4.0); return 0.45 + 1.3 * lerp(0.5, turn < 2.0 ? 1.0 : 0.0, saturate(1.0 - D / 900.0));",
}
# Paso de 1/32 cm: las juntas y los cristales van a menos de 2 mm de la chapa.
NANITE_POSITION_PRECISION = 5
FALLBACK_TRIANGLES = 0.1
Property = unreal.MaterialProperty


def to_unreal(point: list[float]) -> unreal.Vector:
    """De Blender (metros, Y a la izquierda) a Unreal (centímetros, Y a la derecha)."""
    return unreal.Vector(point[0] * M_TO_CM, -point[1] * M_TO_CM, point[2] * M_TO_CM)


def node(material: unreal.Material, kind: type, **values: object) -> unreal.MaterialExpression:
    result = material_lib.create_material_expression(material, kind, -400, 0)
    for name, value in values.items():
        result.set_editor_property(name, value)
    return result


def wire(source: unreal.MaterialExpression, channel: unreal.MaterialProperty) -> None:
    if not material_lib.connect_material_property(source, "", channel):
        raise RuntimeError(f"No se pudo conectar {channel}")


def multiply(material: unreal.Material, a: unreal.MaterialExpression, b: unreal.MaterialExpression) -> unreal.MaterialExpression:
    result = node(material, unreal.MaterialExpressionMultiply)
    if not (material_lib.connect_material_expressions(a, "", result, "A") and material_lib.connect_material_expressions(b, "", result, "B")):
        raise RuntimeError("No se pudo multiplicar")
    return result


def finish_mask(material: unreal.Material, finish: str) -> unreal.MaterialExpression:
    """Escamas, trenzado o grano según la posición en la pieza. De lejos se funden en su media para que no parpadeen."""
    inputs = []
    for name in ("P", "D"):
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    mask = node(material, unreal.MaterialExpressionCustom, code=FINISHES[finish], inputs=inputs, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description=finish)
    for kind, name in ((unreal.MaterialExpressionLocalPosition, "P"), (unreal.MaterialExpressionPixelDepth, "D")):
        if not material_lib.connect_material_expressions(node(material, kind), "", mask, name):
            raise RuntimeError(f"No se pudo conectar {name}")
    return mask


def new_material(name: str) -> unreal.Material:
    material = load_or_create(MATERIALS, f"M_Car_{name}", unreal.Material, unreal.MaterialFactoryNew())
    material_lib.delete_all_material_expressions(material)
    return material


def build_material(name: str, look: dict) -> unreal.Material:
    material = new_material(name)
    coat = look.get("coat", 0.0)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLEAR_COAT if coat else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    material.set_editor_property("two_sided", look.get("two_sided", False))
    color = node(material, unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*look["color"], 1.0))
    roughness = node(material, unreal.MaterialExpressionConstant, r=look["roughness"])
    finish = look.get("finish")
    if finish == "grano":
        roughness = multiply(material, roughness, finish_mask(material, finish))
    elif finish:
        color = multiply(material, color, finish_mask(material, finish))
    wire(color, Property.MP_BASE_COLOR)
    wire(roughness, Property.MP_ROUGHNESS)
    wire(node(material, unreal.MaterialExpressionConstant, r=look.get("metallic", 0.0)), Property.MP_METALLIC)
    if coat:
        # En este modelo los canales personalizados son la capa de barniz y su rugosidad.
        wire(node(material, unreal.MaterialExpressionConstant, r=coat), Property.MP_CUSTOM_DATA0)
        wire(node(material, unreal.MaterialExpressionConstant, r=CLEAR_COAT_ROUGHNESS), Property.MP_CUSTOM_DATA1)
    if "glow" in look:
        wire(node(material, unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*(channel * look["glow"] for channel in look["color"]), 1.0)), Property.MP_EMISSIVE_COLOR)
    # Sin esta marca el juego empaquetado dibuja la copia simplificada en lugar de la malla completa.
    material_lib.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE, True)
    material_lib.recompile_material(material)
    if not material_lib.has_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE):
        raise RuntimeError(f"{name} no admite Nanite")
    save(material)
    return material


def build_glass(name: str, tint: list[float]) -> unreal.Material:
    """Vidrio fino: tiñe lo que hay detrás y refleja el entorno."""
    material = new_material(name)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
    material.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    for channel, value in ((Property.MP_OPACITY, 0.0), (Property.MP_ROUGHNESS, GLASS_ROUGHNESS), (Property.MP_SPECULAR, 0.5)):
        wire(node(material, unreal.MaterialExpressionConstant, r=value), channel)
    color = node(material, unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*tint, 1.0))
    output = node(material, unreal.MaterialExpressionThinTranslucentMaterialOutput)
    if not material_lib.connect_material_expressions(color, "", output, "TransmittanceColor"):
        raise RuntimeError(f"No se pudo teñir {name}")
    material_lib.recompile_material(material)
    save(material)
    return material


def import_mesh(name: str, materials: dict[str, unreal.Material], folder: str = CAR_MESHES, nanite: bool = True, data: str = DATA,
                fallback: float = FALLBACK_TRIANGLES, shape: unreal.NaniteShapePreservation = unreal.NaniteShapePreservation.NONE, resident_kb: int = 0) -> unreal.StaticMesh:
    options = unreal.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    mesh_options = options.get_editor_property("static_mesh_import_data")
    mesh_options.set_editor_property("combine_meshes", True)
    mesh_options.set_editor_property("auto_generate_collision", False)
    mesh_options.set_editor_property("generate_lightmap_u_vs", False)
    mesh_options.set_editor_property("build_nanite", False)
    mesh_options.set_editor_property("remove_degenerates", False)
    mesh_options.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)

    source = os.path.join(data, f"{name}.fbx")
    path = f"{folder}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        # Se importa de cero: reimportar pide el origen, que se borra al guardar. build_car vuelve a enlazar la malla.
        if not unreal.EditorAssetLibrary.delete_asset(path):
            raise RuntimeError(f"No se pudo borrar {path}")
    task = unreal.AssetImportTask()
    for prop, value in {"filename": source, "destination_path": folder, "destination_name": name,
                        "automated": True, "replace_existing": True, "save": False, "options": options, "factory": unreal.FbxFactory()}.items():
        task.set_editor_property(prop, value)
    tools.import_asset_tasks([task])
    mesh = unreal.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"No se pudo importar {name}")

    for index, slot in enumerate(mesh.get_editor_property("static_materials")):
        mesh.set_material(index, materials[str(slot.get_editor_property("material_slot_name"))])
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", nanite)
    settings.set_editor_property("position_precision", NANITE_POSITION_PRECISION)
    settings.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
    settings.set_editor_property("fallback_percent_triangles", fallback)
    settings.set_editor_property("shape_preservation", shape)
    settings.set_editor_property("target_minimum_residency_in_kb", resident_kb)
    mesh.set_editor_property("nanite_settings", settings)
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
    materials = {name: build_material(name, look) for name, look in data["materials"].items()} | {name: build_glass(name, tint) for name, tint in data["glasses"].items()}
    for name in data["meshes"]:
        import_mesh(f"SM_Car_{name}", materials, LOCAL_MESHES if name.startswith("Local") else CAR_MESHES, name != "Glass")
    build_chassis(data)
    build_car(*build_input())
    unreal.log("Coche importado")


if __name__ == "__main__":
    main()
