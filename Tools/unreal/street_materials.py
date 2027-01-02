"""Materiales del mapa: superficies con textura, piezas de la calle, vidrios, río y resto de edificios."""

import os
from typing import NamedTuple

import unreal

from build_test_track import MATERIALS as COMMON
from build_test_track import load, load_or_create, material_lib, save, tools
from street_shaders import CURTAIN, GLOSS, INSIDE, LEAVES, LINEN, LIT, PANE, PANE_COVER, RELIEF, RIPPLED, RIVER, ROOM, ROOM_ROUGH, SHINE, SHOP, TINTED, WALLS, WAVES, WIND

HERE = os.path.dirname(os.path.abspath(__file__))
TEXTURE_FILES = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "texturas"))
TEXTURES = "/Game/Sevilla/Texturas"
SURFACES = "/Game/Sevilla/Materiales"
Property = unreal.MaterialProperty
# Color lineal medio de cada textura: se divide por él para poder teñirla.
MEANS = {
    "asphalt_pit_lane": (0.055, 0.045, 0.036),
    "bark_willow_02": (0.242, 0.190, 0.147),
    "beige_wall_001": (0.340, 0.262, 0.188),
    "blue_plaster_wall": (0.171, 0.309, 0.404),
    "chinese_hackberry_bark": (0.090, 0.064, 0.034),
    "clay_roof_tiles_02": (0.309, 0.085, 0.026),
    "clean_asphalt": (0.059, 0.061, 0.062),
    "cobblestone_floor_08": (0.299, 0.273, 0.229),
    "concrete_pavement_02": (0.240, 0.199, 0.159),
    "concrete_wall_008": (0.266, 0.237, 0.161),
    "granite_tile": (0.076, 0.077, 0.077),
    "granite_tile_04": (0.165, 0.130, 0.094),
    "gravelly_sand": (0.289, 0.160, 0.074),
    "green_metal_rust": (0.050, 0.074, 0.034),
    "japanese_camphor_bark": (0.368, 0.244, 0.162),
    "japanese_sycamore": (0.339, 0.298, 0.234),
    "leafy_grass": (0.318, 0.234, 0.104),
    "oak_veneer_01": (0.359, 0.210, 0.097),
    "painted_plaster_wall": (0.407, 0.366, 0.350),
    "palm_bark": (0.099, 0.076, 0.059),
    "palm_tree_bark": (0.341, 0.288, 0.230),
    "plastered_wall": (0.436, 0.392, 0.335),
    "red_brick_03": (0.152, 0.097, 0.080),
    "rough_linen": (0.285, 0.408, 0.613),
    "sandstone_blocks_05": (0.445, 0.345, 0.244),
    "white_plaster_02": (0.270, 0.245, 0.197),
}
PAINTS = {
    "Blanco": (0.76, 0.74, 0.69), "Albero": (0.60, 0.34, 0.075), "Granate": (0.20, 0.028, 0.025), "Gris": (0.42, 0.44, 0.45), "Crema": (0.66, 0.55, 0.37),
    "Celeste": (0.36, 0.49, 0.62), "Amarillo": (0.68, 0.44, 0.10), "Rosa": (0.62, 0.30, 0.24), "Ocre": (0.44, 0.19, 0.065), "Verde": (0.04, 0.09, 0.055),
}
# Textura de cada pintura de fachada: enjalbegado, mortero o pintura lisa. Contraste y relieve van con ella.
PAINT_TEXTURES = {"cal": ("blue_plaster_wall", 2.0, 0.55, 0.7, 0.95, 0.35), "mortero": ("plastered_wall", 2.0, 0.8, 1.0, 0.95, 0.30), "lisa": ("beige_wall_001", 3.0, 1.0, 1.0, 1.15, 0.28), "rugosa": ("painted_plaster_wall", 1.6, 0.6, 0.8, 0.95, 0.35)}
PAINT_KINDS = {"Blanco": "cal", "Celeste": "cal", "Rosa": "cal", "Albero": "mortero", "Amarillo": "mortero", "Gris": "mortero", "Crema": "lisa", "Granate": "lisa", "Verde": "lisa", "Ocre": "rugosa"}


class Look(NamedTuple):
    """Aspecto de una superficie. `size` es el lado de la textura en metros y `detail`, el grano que se ve de cerca."""

    texture: str
    size: float
    tint: tuple[float, float, float]
    contrast: float = 1.0
    relief: float = 1.0
    rough: float = 1.0
    stains: float = 0.4
    detail: str = "plastered_wall"
    detail_size: float = 0.9
    grain: float = 0.35


def paint_look(name: str) -> Look:
    texture, size, contrast, relief, rough, stains = PAINT_TEXTURES[PAINT_KINDS[name]]
    return Look(texture, size, PAINTS[name], contrast, relief, rough, stains)


def bark(texture: str, size: float, tint: tuple[float, float, float], relief: float = 1.0) -> Look:
    return Look(texture, size, tint, 1.0, relief, 1.0, 0.25, grain=0.0)


def road(tint: tuple[float, float, float], contrast: float = 1.0, relief: float = 1.0, stains: float = 0.55) -> Look:
    return Look("clean_asphalt", 3.0, tint, contrast, relief, 1.25, stains, "asphalt_pit_lane", 1.0, 0.9)


SURFACE_LOOKS = {
    "Calle": road((0.075, 0.074, 0.072)),
    "CarrilBici": road((0.05, 0.13, 0.075)),
    "Pintura": road((0.55, 0.55, 0.52), 0.8, 0.8, 0.4),
    "Suelo": Look("concrete_pavement_02", 1.8, (0.30, 0.265, 0.225), 0.9, 1.0, 1.1, 0.5),
    "Acera": Look("granite_tile_04", 2.0, (0.30, 0.265, 0.225), 0.9, 1.0, 1.05, 0.5),
    "Granito": Look("granite_tile", 3.0, (0.30, 0.29, 0.28), 0.8, 0.8, 1.3, 0.4, "asphalt_pit_lane", 0.7, 0.5),
    "Muelle": Look("cobblestone_floor_08", 2.5, (0.25, 0.22, 0.17), 1.0, 1.0, 1.3, 0.5),
    "Tierra": Look("white_plaster_02", 5.0, (0.13, 0.14, 0.06), 1.0, 1.0, 1.0, 0.9),
    "Cesped": Look("leafy_grass", 2.2, (0.095, 0.120, 0.038), 0.7, 1.2, 1.0, 0.8, "gravelly_sand", 0.9, 0.3),
    "Albero": Look("gravelly_sand", 2.4, (0.52, 0.30, 0.10), 0.6, 0.8, 1.1, 0.6, grain=0.2),
    "TierraAlcorque": Look("gravelly_sand", 1.4, (0.15, 0.095, 0.055), 1.0, 1.2, 1.1, 0.4),
    "Fundicion": Look("green_metal_rust", 0.8, (0.055, 0.052, 0.050), 0.7, 1.0, 1.0, 0.5, grain=0.2),
    "Tapial": Look("concrete_wall_008", 3.2, (0.44, 0.345, 0.23), 1.0, 1.3, 1.1, 0.9),
    "LadrilloTorre": Look("red_brick_03", 1.1, (0.37, 0.255, 0.16), 0.8, 1.0, 1.4, 0.6),
    "Muro": Look("sandstone_blocks_05", 3.0, (0.36, 0.31, 0.23), stains=0.6),
    "Piedra": Look("sandstone_blocks_05", 3.0, (0.42, 0.34, 0.23), 0.5, 0.5, 1.0, 0.5),
    "MuroBlanco": Look("blue_plaster_wall", 2.0, (0.70, 0.68, 0.62), 0.6, 0.8, 1.0, 0.5),
    "MuroAlbero": Look("plastered_wall", 2.0, (0.56, 0.32, 0.07), 0.8, 1.0, 1.0, 0.45),
    "Azotea": Look("granite_tile_04", 1.0, (0.30, 0.13, 0.07), 0.8, 0.8, 1.2, 0.6),
    "RevocoLadrillo": Look("red_brick_03", 1.3, (0.27, 0.10, 0.055), 0.8, 1.0, 1.5, 0.3),
    "RevocoTostado": Look("red_brick_03", 1.3, (0.33, 0.235, 0.135), 0.8, 1.0, 1.5, 0.3),
    "LadrilloTallado": Look("red_brick_03", 1.0, (0.29, 0.115, 0.06), 0.7, 0.8, 1.5, 0.3),
    "Sillar": Look("sandstone_blocks_05", 4.0, (0.42, 0.34, 0.23), 0.9, 1.0, 1.0, 0.6),
    "Tablero": Look("concrete_wall_008", 2.7, (0.33, 0.29, 0.23), 0.9, 1.0, 1.0, 0.6),
    "Enfoscado": Look("plastered_wall", 2.0, (0.64, 0.50, 0.40), 0.8, 1.0, 0.95, 0.35),
    "Recerco": Look("beige_wall_001", 3.0, (0.60, 0.34, 0.075), stains=0.3),
    "Jamba": Look("beige_wall_001", 3.0, (0.72, 0.70, 0.65), stains=0.25),
    "Teja": Look("plastered_wall", 0.8, (0.40, 0.175, 0.085), 1.0, 1.0, 0.95, 0.9),
    "Barro": Look("plastered_wall", 0.8, (0.40, 0.14, 0.06), 0.8, 0.8, 0.9, 0.5),
    "Hierro": Look("green_metal_rust", 0.8, (0.016, 0.017, 0.019), 0.45, 1.0, 0.95, 0.4, grain=0.15),
    "HierroGranate": Look("green_metal_rust", 0.8, (0.14, 0.030, 0.025), 0.5, 1.0, 0.95, 0.4, grain=0.15),
    "HierroGris": Look("green_metal_rust", 0.8, (0.46, 0.44, 0.37), 0.4, 1.0, 1.1, 0.4, grain=0.15),
    "Persiana": Look("beige_wall_001", 3.0, (0.62, 0.60, 0.54), rough=0.95, stains=0.3, grain=0.1),
    "CarpinteriaClara": Look("oak_veneer_01", 1.8, (0.70, 0.69, 0.65), 0.18, 0.6, 0.85, 0.2, grain=0.0),
    "CortezaNaranjo": bark("chinese_hackberry_bark", 0.7, (0.135, 0.115, 0.085)),
    "CortezaTipuana": bark("bark_willow_02", 1.0, (0.115, 0.090, 0.068), 1.2),
    "CortezaJacaranda": bark("japanese_camphor_bark", 0.9, (0.165, 0.130, 0.098)),
    "CortezaPlatano": bark("japanese_sycamore", 1.2, (0.34, 0.32, 0.26)),
    "CortezaPalmera": bark("palm_bark", 0.8, (0.115, 0.090, 0.066), 1.3),
    "CortezaWashingtonia": bark("palm_tree_bark", 1.0, (0.24, 0.205, 0.16)),
    **{f"Revoco{name}": paint_look(name) for name in PAINTS},
}
# Luz que deja pasar la hoja de cada especie: las finas, más.
TREE_LEAVES = {"HojaMaceta": 0.6, "Flor": 0.8, "HojaNaranjo": 0.55, "HojaTipuana": 0.95, "HojaJacaranda": 1.0, "HojaPlatano": 0.95, "HojaFrondoso": 0.6, "HojaArbolito": 0.85, "HojaCipres": 0.2, "HojaPino": 0.3, "HojaPalma": 0.45, "HojaAbanico": 0.6, "HojaSeca": 0.3, "HojaHierba": 0.7, "HojaPaja": 0.5}
# Brillo propio de cada luz.
GLOWS = {"LuzFarol": 8.0, "LuzVerde": 3.0, "LuzRoja": 5.0, "LuzAmbar": 5.0, "LuzCruce": 3.0, "LuzTaxi": 2.0, "PilotoTrafico": 0.6}
WOODS = {"Verde": (0.022, 0.075, 0.035), "Madera": (0.13, 0.055, 0.022), "Blanca": (0.62, 0.61, 0.57), "Negra": (0.018, 0.018, 0.018), "Azul": (0.05, 0.11, 0.27), "Granate": (0.14, 0.02, 0.018)}
# Maderas barnizadas: enseñan la veta. El resto va pintado y solo se nota el relieve.
VARNISHED = {"Madera"}
STRIPED = {"Verde", "Rojo"}
CANVAS = {"Naranja": (0.62, 0.20, 0.03), "Verde": (0.03, 0.13, 0.07), "Rojo": (0.32, 0.03, 0.025), "Crudo": (0.62, 0.55, 0.42)}
# Brillo y color de la luz de cada clase de comercio: bares, loza, género sobre madera y género sobre pared clara.
SHOP_LIGHTS = ((0.24, (1.0, 0.58, 0.27)), (0.30, (1.0, 0.72, 0.42)), (0.28, (1.0, 0.66, 0.34)), (0.32, (1.0, 0.84, 0.62)))
BUILDINGS = {"Blanco": (0.70, 0.67, 0.60), "Crema": (0.60, 0.50, 0.35), "Albero": (0.52, 0.32, 0.11)}



def node(material: unreal.Material, kind: type, **values: object) -> unreal.MaterialExpression:
    result = material_lib.create_material_expression(material, kind, -400, 0)
    for name, value in values.items():
        result.set_editor_property(name, value)
    return result


def wire(source: unreal.MaterialExpression, channel: unreal.MaterialProperty, output: str = "") -> None:
    if not material_lib.connect_material_property(source, output, channel):
        raise RuntimeError(f"No se pudo conectar {channel}")


def link(source: unreal.MaterialExpression, target: unreal.MaterialExpression, name: str, output: str = "") -> None:
    if not material_lib.connect_material_expressions(source, output, target, name):
        raise RuntimeError(f"No se pudo conectar {name}")


def custom(material: unreal.Material, code: str, size: int, **sources: unreal.MaterialExpression) -> unreal.MaterialExpression:
    inputs = []
    for name in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    result = node(material, unreal.MaterialExpressionCustom, code=code, inputs=inputs, output_type=getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
    for name, source in sources.items():
        link(source, result, name)
    return result


def scalar(material: unreal.Material, name: str, value: float) -> unreal.MaterialExpression:
    return node(material, unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)


def vector(material: unreal.Material, name: str, value: tuple[float, float, float]) -> unreal.MaterialExpression:
    return node(material, unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*value, 1.0))


def import_texture(name: str, kind: str) -> unreal.Texture2D:
    task = unreal.AssetImportTask()
    for prop, value in {"filename": os.path.join(TEXTURE_FILES, f"{name}_{kind}.jpg"), "destination_path": TEXTURES, "destination_name": f"T_{name}_{kind}", "automated": True, "replace_existing": True, "save": False}.items():
        task.set_editor_property(prop, value)
    path = f"{TEXTURES}/T_{name}_{kind}"
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        tools.import_asset_tasks([task])
    texture = load(path)
    compression = {"diffuse": "TC_DEFAULT", "nor_dx": "TC_NORMALMAP", "arm": "TC_MASKS"}[kind]
    texture.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, compression))
    texture.set_editor_property("srgb", kind == "diffuse")
    texture.set_editor_property("virtual_texture_streaming", False)
    unreal.SevillaStreetBuilder.forget_texture_source(texture)
    save(texture)
    return texture


def sample(material: unreal.Material, texture: unreal.Texture2D, kind: str, uv: unreal.MaterialExpression, parameter: str = "") -> unreal.MaterialExpression:
    sampler = {"diffuse": "SAMPLERTYPE_COLOR", "nor_dx": "SAMPLERTYPE_NORMAL", "arm": "SAMPLERTYPE_MASKS"}[kind]
    values = {"texture": texture, "sampler_type": getattr(unreal.MaterialSamplerType, sampler)}
    if parameter:
        values["parameter_name"] = parameter
    result = node(material, unreal.MaterialExpressionTextureSampleParameter2D if parameter else unreal.MaterialExpressionTextureSample, **values)
    link(uv, result, "UVs")
    return result


def begin(name: str) -> unreal.Material:
    material = load_or_create(SURFACES, name, unreal.Material, unreal.MaterialFactoryNew())
    material_lib.delete_all_material_expressions(material)
    return material


def finish(material: unreal.Material, physical: unreal.PhysicalMaterial, planted: bool = False, opaque: bool = True) -> unreal.Material:
    """`planted` marca los materiales de los árboles, que Nanite dibuja con vóxeles a lo lejos. Nanite no admite los transparentes."""
    material.set_editor_property("phys_material", physical)
    for usage in (*([unreal.MaterialUsage.MATUSAGE_NANITE] if opaque else []), unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, *([unreal.MaterialUsage.MATUSAGE_VOXELS] if planted else [])):
        material_lib.set_base_material_usage(material, usage, True)
        if not material_lib.has_material_usage(material, usage):
            raise RuntimeError(f"{material.get_name()} no admite {usage}")
    material_lib.recompile_material(material)
    save(material)
    return material


def scaled_uv(material: unreal.Material, factor: unreal.MaterialExpression) -> unreal.MaterialExpression:
    return custom(material, "return UV * K;", 2, UV=node(material, unreal.MaterialExpressionTextureCoordinate), K=factor)


def surface_master(textures: dict[tuple[str, str], unreal.Texture2D]) -> unreal.Material:
    material = begin("M_Superficie")
    uv = scaled_uv(material, scalar(material, "Repeticiones", 0.33))
    color, normal, arm = (sample(material, textures["painted_plaster_wall", kind], kind, uv, name) for kind, name in (("diffuse", "Color"), ("nor_dx", "Normales"), ("arm", "ARM")))
    close = scaled_uv(material, scalar(material, "RepeticionesGrano", 1.1))
    fine, bumps = (sample(material, textures["plastered_wall", kind], kind, close, name) for kind, name in (("diffuse", "Grano"), ("nor_dx", "NormalesGrano")))
    big, small = (sample(material, textures["white_plaster_02", "diffuse"], "diffuse", scaled_uv(material, node(material, unreal.MaterialExpressionConstant, r=factor))) for factor in (0.047, 0.31))
    depth, grain, stains = node(material, unreal.MaterialExpressionPixelDepth), scalar(material, "FuerzaGrano", 0.35), scalar(material, "Manchas", 0.4)
    wire(custom(material, TINTED, 3, D=color, M=big, M2=small, E=fine, Z=depth, Tint=vector(material, "Tinte", (0.5, 0.5, 0.5)), Mean=vector(material, "Media", (0.4, 0.4, 0.4)), Fine=scalar(material, "MediaGrano", 0.39),
                Contrast=scalar(material, "Contraste", 1.0), Grain=grain, Stains=stains, R=node(material, unreal.MaterialExpressionPerInstanceRandom)), Property.MP_BASE_COLOR)
    wire(custom(material, RELIEF, 3, N=normal, F=bumps, Z=depth, K=scalar(material, "Relieve", 1.0), Grain=grain), Property.MP_NORMAL)
    wire(custom(material, GLOSS, 1, A=arm, M=big, K=scalar(material, "Rugosidad", 1.0), Stains=stains), Property.MP_ROUGHNESS)
    wire(arm, Property.MP_AMBIENT_OCCLUSION, "R")
    return material


def piece_master(name: str) -> unreal.Material:
    material = begin(name)
    color = vector(material, "Color", (0.5, 0.5, 0.5))
    wire(color, Property.MP_BASE_COLOR)
    wire(scalar(material, "Rugosidad", 0.5), Property.MP_ROUGHNESS)
    wire(scalar(material, "Metal", 0.0), Property.MP_METALLIC)
    wire(custom(material, "return C * G;", 3, C=vector(material, "Luz", (1.0, 0.62, 0.28)), G=scalar(material, "Brillo", 0.0)), Property.MP_EMISSIVE_COLOR)
    return material


def car_paint_master() -> unreal.Material:
    """Pintura de los coches de tráfico: el color de cada uno viaja en los tres primeros datos de su instancia."""
    material = begin("M_PinturaTrafico")
    color = node(material, unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=0, const_default_value=unreal.LinearColor(0.30, 0.31, 0.33, 1.0))
    wire(color, Property.MP_BASE_COLOR)
    wire(scalar(material, "Rugosidad", 0.28), Property.MP_ROUGHNESS)
    wire(scalar(material, "Metal", 0.35), Property.MP_METALLIC)
    return material


def tail_light_master() -> unreal.Material:
    """Piloto trasero: el cuarto dato de la instancia vale uno al frenar."""
    material = begin("M_Piloto")
    wire(vector(material, "Color", (0.30, 0.008, 0.006)), Property.MP_BASE_COLOR)
    wire(scalar(material, "Rugosidad", 0.2), Property.MP_ROUGHNESS)
    brake = node(material, unreal.MaterialExpressionPerInstanceCustomData, data_index=3, const_default_value=0.0)
    wire(custom(material, "return float3(1.0, 0.02, 0.01) * (0.5 + 5.0 * B);", 3, B=brake), Property.MP_EMISSIVE_COLOR)
    return material


def leaf_master() -> unreal.Material:
    """Hoja con nervio, tono propio y viento. La segunda coordenada trae el sitio en la copa y cuánto se mueve."""
    material = begin("M_HojaArbol")
    material.set_editor_property("two_sided", True)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    crown = node(material, unreal.MaterialExpressionTextureCoordinate, coordinate_index=1)
    color = custom(material, LEAVES, 3, UV=node(material, unreal.MaterialExpressionTextureCoordinate), Crown=crown, Tint=vector(material, "Color", (0.05, 0.12, 0.02)), Old=scalar(material, "Secas", 0.03),
                   R=node(material, unreal.MaterialExpressionPerInstanceRandom), F=node(material, unreal.MaterialExpressionTwoSidedSign))
    wire(color, Property.MP_BASE_COLOR)
    wire(scalar(material, "Rugosidad", 0.5), Property.MP_ROUGHNESS)
    wire(scalar(material, "Reflejo", 0.4), Property.MP_SPECULAR)
    wire(custom(material, "return C * float3(1.05, 1.25, 0.45) * K;", 3, C=color, K=scalar(material, "Traslucidez", 0.8)), Property.MP_SUBSURFACE_COLOR)
    wire(custom(material, "return lerp(0.35, 1.0, smoothstep(0.35, 0.95, Crown.x));", 1, Crown=crown), Property.MP_AMBIENT_OCCLUSION)
    wire(custom(material, WIND, 3, P=node(material, unreal.MaterialExpressionWorldPosition), T=node(material, unreal.MaterialExpressionTime), Crown=crown), Property.MP_WORLD_POSITION_OFFSET)
    return material


def interior(name: str, inside: str, skin: str, glow: float) -> unreal.Material:
    """Vidrio con el interior trazado detrás. No es transparente: refleja la calle y enseña la habitación."""
    material = begin(name)
    view = {"UV": node(material, unreal.MaterialExpressionTextureCoordinate), "N": node(material, unreal.MaterialExpressionVertexNormalWS), "V": node(material, unreal.MaterialExpressionCameraVectorWS), "R": node(material, unreal.MaterialExpressionPerInstanceRandom)}
    wire(custom(material, skin, 3, **view), Property.MP_BASE_COLOR)
    wire(scalar(material, "Rugosidad", 0.06), Property.MP_ROUGHNESS)
    lamp = vector(material, "Luz", (1.0, 0.66, 0.34))
    extra = {"C": lamp, "G": scalar(material, "Brillo", glow), "Ware": scalar(material, "Genero", 0.0)} if inside == SHOP else {"Lamp": lamp, "Lit": scalar(material, "Encendidas", glow)}
    wire(custom(material, inside, 3, **view, **extra), Property.MP_EMISSIVE_COLOR)
    return material


def room_master() -> unreal.Material:
    """Interiores de los comercios, con la luz ya calculada en Blender."""
    material = begin("M_Interior")
    first, second = node(material, unreal.MaterialExpressionTextureCoordinate), node(material, unreal.MaterialExpressionTextureCoordinate, coordinate_index=1)
    wire(custom(material, ROOM, 3, A=first, B=second, K=scalar(material, "Base", 0.25)), Property.MP_BASE_COLOR)
    wire(custom(material, ROOM, 3, A=first, B=second, K=scalar(material, "Brillo", 0.45)), Property.MP_EMISSIVE_COLOR)
    wire(custom(material, ROOM_ROUGH, 1, B=second), Property.MP_ROUGHNESS)
    return material


def pane_master() -> unreal.Material:
    """Luna transparente. Sin iluminación propia: es lo más barato que deja ver el interior y refleja algo."""
    material = begin("M_Luna")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    view = {"N": node(material, unreal.MaterialExpressionVertexNormalWS), "V": node(material, unreal.MaterialExpressionCameraVectorWS)}
    wire(custom(material, PANE, 3, **view, K=scalar(material, "Brillo", 1.0)), Property.MP_EMISSIVE_COLOR)
    wire(custom(material, PANE_COVER, 1, **view), Property.MP_OPACITY)
    return material


def canvas_master(textures: dict[tuple[str, str], unreal.Texture2D]) -> unreal.Material:
    """Lona de los toldos: trama, rayas y algo de luz a través."""
    material = begin("M_Lona")
    material.set_editor_property("two_sided", True)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    plain = node(material, unreal.MaterialExpressionTextureCoordinate)
    weave = scaled_uv(material, node(material, unreal.MaterialExpressionConstant, r=2.2))
    stains = sample(material, textures["white_plaster_02", "diffuse"], "diffuse", scaled_uv(material, node(material, unreal.MaterialExpressionConstant, r=0.4)))
    color = custom(material, LINEN, 3, UV=plain, D=sample(material, textures["rough_linen", "diffuse"], "diffuse", weave), M=stains, Mean=vector(material, "Media", MEANS["rough_linen"]), Tint=vector(material, "Tinte", (0.6, 0.55, 0.42)), Stripes=scalar(material, "Rayas", 0.0))
    wire(color, Property.MP_BASE_COLOR)
    wire(node(material, unreal.MaterialExpressionConstant, r=0.9), Property.MP_ROUGHNESS)
    wire(sample(material, textures["rough_linen", "nor_dx"], "nor_dx", weave), Property.MP_NORMAL)
    wire(custom(material, "return C * 0.45;", 3, C=color), Property.MP_SUBSURFACE_COLOR)
    return material


def building_master(textures: dict[tuple[str, str], unreal.Texture2D]) -> unreal.Material:
    material = begin("M_Edificio")
    uv = node(material, unreal.MaterialExpressionTextureCoordinate)
    normal = node(material, unreal.MaterialExpressionVertexNormalWS)
    third = scaled_uv(material, node(material, unreal.MaterialExpressionConstant, r=0.33))
    roof = sample(material, textures["clay_roof_tiles_02", "diffuse"], "diffuse", third)
    plaster = sample(material, textures["painted_plaster_wall", "diffuse"], "diffuse", third)
    wire(custom(material, WALLS, 3, UV=uv, N=normal, Roof=roof, D=plaster, Tint=vector(material, "Tinte", BUILDINGS["Blanco"])), Property.MP_BASE_COLOR)
    wire(custom(material, SHINE, 1, UV=uv, N=normal), Property.MP_ROUGHNESS)
    wire(custom(material, LIT, 3, UV=uv, N=normal), Property.MP_EMISSIVE_COLOR)
    return material


def water() -> unreal.Material:
    material = begin("M_Rio")
    material.set_editor_property("tangent_space_normal", False)
    depth, place, time = node(material, unreal.MaterialExpressionPixelDepth), node(material, unreal.MaterialExpressionWorldPosition), node(material, unreal.MaterialExpressionTime)
    wire(custom(material, RIVER, 3, P=place, V=node(material, unreal.MaterialExpressionCameraVectorWS), T=time), Property.MP_BASE_COLOR)
    wire(custom(material, RIPPLED, 1, P=place, D=depth, T=time), Property.MP_ROUGHNESS)
    wire(node(material, unreal.MaterialExpressionConstant, r=0.35), Property.MP_SPECULAR)
    wire(custom(material, WAVES, 3, P=place, D=depth, T=time), Property.MP_NORMAL)
    return material


def instance(name: str, parent: unreal.Material, scalars: dict[str, float], vectors: dict[str, tuple[float, float, float]], textures: dict[str, unreal.Texture2D] | None = None) -> unreal.MaterialInstanceConstant:
    result = load_or_create(SURFACES, f"MI_{name}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    material_lib.set_material_instance_parent(result, parent)
    for key, value in scalars.items():
        material_lib.set_material_instance_scalar_parameter_value(result, key, value)
    for key, value in vectors.items():
        material_lib.set_material_instance_vector_parameter_value(result, key, unreal.LinearColor(*value, 1.0))
    for key, texture in (textures or {}).items():
        material_lib.set_material_instance_texture_parameter_value(result, key, texture)
    material_lib.update_material_instance(result)
    save(result)
    return result


def surface(name: str, master: unreal.Material, look: Look, textures: dict[tuple[str, str], unreal.Texture2D]) -> unreal.MaterialInterface:
    scalars = {"Repeticiones": 1.0 / look.size, "Contraste": look.contrast, "Relieve": look.relief, "Rugosidad": look.rough, "Manchas": look.stains,
               "RepeticionesGrano": 1.0 / look.detail_size, "FuerzaGrano": look.grain, "MediaGrano": MEANS[look.detail][1]}
    maps = {"Color": textures[look.texture, "diffuse"], "Normales": textures[look.texture, "nor_dx"], "ARM": textures[look.texture, "arm"], "Grano": textures[look.detail, "diffuse"], "NormalesGrano": textures[look.detail, "nor_dx"]}
    return instance(name, master, scalars, {"Tinte": look.tint, "Media": MEANS[look.texture]}, maps)


def wood_look(name: str) -> Look:
    varnished = name in VARNISHED
    return Look("oak_veneer_01", 1.2, WOODS[name], 1.0 if varnished else 0.22, 1.0, 0.75 if varnished else 0.9, 0.35, grain=0.0)


def pieces(looks: dict[str, dict], done: set[str], textures: dict[tuple[str, str], unreal.Texture2D]) -> dict[str, unreal.MaterialInterface]:
    physical = load(f"{COMMON}/PM_Asphalt")
    solid, tree = finish(piece_master("M_Pieza"), physical, True), finish(leaf_master(), physical, True)
    result = {"VidrioComercio": finish(interior("M_Escaparate", SHOP, "return 0.012;", 0.30), physical), "Vidrio": finish(interior("M_Vidrio", INSIDE, CURTAIN, 0.22), physical),
              "Interior": finish(room_master(), physical, True), "Luna": finish(pane_master(), physical, opaque=False),
              "PinturaTrafico": finish(car_paint_master(), physical), "PilotoTrafico": finish(tail_light_master(), physical)}
    for name, look in looks.items():
        if name in done or name in result:
            continue
        if name in TREE_LEAVES:
            result[name] = instance(name, tree, {"Rugosidad": look["roughness"], "Secas": 0.0 if name in ("HojaSeca", "HojaPaja", "Flor") else 0.03, "Traslucidez": TREE_LEAVES[name]}, {"Color": look["color"]})
        else:
            result[name] = instance(name, solid, {"Rugosidad": look["roughness"], "Metal": look["metallic"], "Brillo": GLOWS.get(name, 0.0)}, {"Color": look["color"]} | ({"Luz": look["color"]} if name in GLOWS and name != "LuzFarol" else {}))
    result |= {f"Comercio{ware}": instance(f"Comercio{ware}", result["VidrioComercio"], {"Genero": ware, "Brillo": glow}, {"Luz": color}) for ware, (glow, color) in enumerate(SHOP_LIGHTS)}
    canvas = finish(canvas_master(textures), physical)
    return result | {f"Lona{name}": instance(f"Lona{name}", canvas, {"Rayas": float(name in STRIPED)}, {"Tinte": color}) for name, color in CANVAS.items()}


def build_materials(looks: dict[str, dict]) -> dict[str, unreal.MaterialInterface]:
    """Todos los materiales del mapa, por el nombre que llevan en los datos."""
    physical = load(f"{COMMON}/PM_Asphalt")
    textures = {(name, kind): import_texture(name, kind) for name in MEANS for kind in ("diffuse", "nor_dx", "arm")}
    master = finish(surface_master(textures), physical, True)
    known = SURFACE_LOOKS | {f"Madera{name}": wood_look(name) for name in WOODS} | {"Madera": wood_look("Madera"), "Carpinteria": wood_look("Verde")}
    result = {name: surface(name, master, look, textures) for name, look in known.items()}
    result |= pieces(looks, set(result), textures)
    building = finish(building_master(textures), physical)
    result |= {f"Edificio{name}": instance(f"Edificio{name}", building, {}, {"Tinte": color}) for name, color in BUILDINGS.items()}
    return result | {"Agua": finish(water(), physical)}
