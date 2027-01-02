"""Importa los peatones que exporta Tools/blender/build_people.py y los entrega al tráfico del mapa."""

import json
import os

import unreal

from build_test_track import load_or_create, save, tools

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "gente"))
PEOPLE = "/Game/Sevilla/Gente"
Property = unreal.MaterialProperty
material_lib = unreal.MaterialEditingLibrary


def master(name: str, hair: bool) -> unreal.Material:
    material = load_or_create(PEOPLE, name, unreal.Material, unreal.MaterialFactoryNew())
    material_lib.delete_all_material_expressions(material)
    material.set_editor_property("two_sided", True)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED if hair else unreal.BlendMode.BLEND_OPAQUE)
    color = material_lib.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
    color.set_editor_property("parameter_name", "Color")
    rough = material_lib.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -400, 300)
    rough.set_editor_property("parameter_name", "Rugosidad")
    rough.set_editor_property("default_value", 0.75)
    material_lib.connect_material_property(color, "RGB", Property.MP_BASE_COLOR)
    material_lib.connect_material_property(rough, "", Property.MP_ROUGHNESS)
    if hair:
        material_lib.connect_material_property(color, "A", Property.MP_OPACITY_MASK)
    material_lib.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    material_lib.recompile_material(material)
    save(material)
    return material


def run_task(source: str, name: str, options: unreal.FbxImportUI | None = None) -> None:
    task = unreal.AssetImportTask()
    values = {"filename": os.path.join(SOURCE, source), "destination_path": PEOPLE, "destination_name": name, "automated": True, "replace_existing": True, "save": False}
    if options:
        values |= {"options": options, "factory": unreal.FbxFactory()}
    for prop, value in values.items():
        task.set_editor_property(prop, value)
    tools.import_asset_tasks([task])


def skeletal_options(kind: unreal.FBXImportType, skeleton: unreal.Skeleton | None = None) -> unreal.FbxImportUI:
    options = unreal.FbxImportUI()
    for prop, value in {"automated_import_should_detect_type": False, "mesh_type_to_import": kind, "import_materials": False, "import_textures": False,
                        "import_as_skeletal": True, "create_physics_asset": False, "import_mesh": kind == unreal.FBXImportType.FBXIT_SKELETAL_MESH,
                        "import_animations": kind == unreal.FBXImportType.FBXIT_ANIMATION}.items():
        options.set_editor_property(prop, value)
    if skeleton:
        options.set_editor_property("skeleton", skeleton)
    return options


def import_asset(source: str, name: str, options: unreal.FbxImportUI, kind: type) -> unreal.Object:
    run_task(source, name, options)
    asset = unreal.load_asset(f"{PEOPLE}/{name}")
    if not isinstance(asset, kind):
        raise RuntimeError(f"No se pudo importar {name} de {source}")
    save(asset)
    return asset


def instance(texture_name: str, masters: dict[bool, unreal.Material]) -> unreal.MaterialInterface:
    run_task(f"{texture_name}.png", texture_name)
    texture = unreal.load_asset(f"{PEOPLE}/{texture_name}")
    save(texture)
    hair = texture_name.startswith("T_Pelo")
    result = load_or_create(PEOPLE, f"MI_{texture_name[2:]}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    material_lib.set_material_instance_parent(result, masters[hair])
    material_lib.set_material_instance_texture_parameter_value(result, "Color", texture)
    material_lib.set_material_instance_scalar_parameter_value(result, "Rugosidad", 0.55 if texture_name.startswith("T_Piel") else 0.8)
    save(result)
    return result


def import_person(name: str, data: dict, materials: dict[str, unreal.MaterialInterface]) -> dict:
    # Se importa de cero: reimportar exige que el esqueleto no haya cambiado.
    for asset in (f"SKM_{name}", f"SKM_{name}_Skeleton", *(f"A_{name}_{clip}" for clip in data["seconds"])):
        if unreal.EditorAssetLibrary.does_asset_exist(f"{PEOPLE}/{asset}"):
            unreal.EditorAssetLibrary.delete_asset(f"{PEOPLE}/{asset}")
    mesh = import_asset(f"SKM_{name}.fbx", f"SKM_{name}", skeletal_options(unreal.FBXImportType.FBXIT_SKELETAL_MESH), unreal.SkeletalMesh)
    # La lista de Python guarda copias: hay que devolverla entera.
    slots = list(mesh.get_editor_property("materials"))
    for slot in slots:
        slot.set_editor_property("material_interface", materials[data["textures"][str(slot.get_editor_property("material_slot_name"))]])
    mesh.set_editor_property("materials", slots)
    save(mesh)
    skeleton = mesh.get_editor_property("skeleton")
    save(skeleton)
    result = {"mesh": mesh}
    for clip in data["seconds"]:
        source = f"SKM_{name}.fbx" if clip == "Andar" else f"A_{name}_{clip}.fbx"
        result[clip] = import_asset(source, f"A_{name}_{clip}", skeletal_options(unreal.FBXImportType.FBXIT_ANIMATION, skeleton), unreal.AnimSequence)
    bounds = mesh.get_bounds()
    unreal.log(f"{name}: caja {bounds.box_extent}, andar {result['Andar'].get_editor_property('sequence_length'):.2f} s")
    return result


def place_people(traffic: unreal.Actor) -> None:
    listing = os.path.join(SOURCE, "gente.json")
    if not os.path.exists(listing):
        unreal.log_warning("Sin peatones: falta Art/gente (Tools/blender/build_people.py --export).")
        return
    with open(listing, encoding="utf-8") as file:
        people = json.load(file)
    masters = {False: master("M_Peaton", False), True: master("M_PeatonPelo", True)}
    materials = {name: instance(name, masters) for name in sorted({t for data in people.values() for t in data["textures"].values()})}
    for name, data in people.items():
        assets = import_person(name, data, materials)
        speed = {clip: data["stride"][clip] / data["seconds"][clip] * 100.0 for clip in ("Andar", "Correr")}
        unreal.SevillaTrafficBuilder.add_person_model(traffic, assets["mesh"], assets["Andar"], assets["Correr"], assets["Esperar"], speed["Andar"], speed["Correr"])
