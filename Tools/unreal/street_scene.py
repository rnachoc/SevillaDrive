"""Piezas, farolas y luz de atardecer del mapa de Sevilla."""

import hashlib
import json
import os

import unreal

from build_test_track import Track, assets, save
from import_car import FALLBACK_TRIANGLES, import_mesh, to_unreal

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "calle"))
DATA = os.path.normpath(os.path.join(HERE, "..", "geo", "data", "out"))
PIECES = "/Game/Sevilla/Piezas"
Shape = unreal.NaniteShapePreservation
# Se alargan solo a lo largo; el resto se escala entero.
STRETCHED = {"Corrido", "Barandilla", "BarandillaPuente", "BarandaAzotea", "Balaustrada", "Mirador", "Terraza", "Alero", "PuenteVano", "Cables", "BarandillaPaseo", "BarandillaAltozano"}
# Chocan con toda su caja.
SOLID = {"Bolardo", "Pilarote", "Barandilla", "BarandillaPuente", "BarandillaPaseo", "BarandillaAltozano", "Banco", "BolardoFino", "Quiosco", "Mupi", "Reciclaje", "Contenedor", "EstatuaEcuestre", "EstatuaHombre", "EstatuaDama", "CocheCompacto", "CocheBerlina", "CocheTodocamino", "CocheFurgoneta"}
# Chocan con un poste centrado: medio ancho y altura, en cm.
POSTS = {"Farola": (12, 300), "FarolaPuente": (25, 300), "Sombrilla": (6, 220), "Mesa": (40, 75),
         "FarolaAlta": (12, 800), "FarolaDoble": (33, 300), "FarolaAltozano": (26, 300), "Semaforo": (6, 330), "SemaforoBaculo": (8, 450), "SemaforoBaculoD": (8, 450), "PosteParada": (4, 270), "Mastil": (8, 600), "MastilRojo": (8, 600), "SenalPaso": (4, 270), "SenalAparcar": (4, 270), "SenalVelocidad": (4, 270), "Papelera": (18, 110), "Buzon": (22, 130), "Noray": (18, 44)}
# Medio ancho del tronco y altura, en cm, del árbol sin escalar.
TRUNKS = {"Naranjo": (9, 180), "Tipuana": (17, 260), "Jacaranda": (13, 250), "Platano": (19, 350), "Frondoso": (16, 260), "Arbolito": (6, 120), "Cipres": (14, 300), "Pino": (17, 480), "Datilera": (17, 600), "Canaria": (33, 500), "Washingtonia": (24, 700), "Palmito": (10, 220)}
# Chocan con su forma exacta.
EXACT = {"Marquesina", "EstacionBici", "Aparcabicis", "TorreOro", "PuertaPrincipe", "PuentePila", "PuenteEstriboTriana", "PuenteEstriboSevilla", "CapillaCarmen", "FaroTriana", "MurosOrilla"}
# Candelas, alcance en cm y distancia a la que deja de dibujarse la luz.
LAMPS = {"FarolaAlta": (170.0, 2400.0, 30000.0), "FarolaDoble": (40.0, 1600.0, 22000.0), "FarolaAltozano": (70.0, 1900.0, 26000.0), "Farola": (26.0, 1600.0, 22000.0), "FarolaPuente": (10.0, 1300.0, 26000.0), "FarolMural": (5.0, 700.0, 9000.0)}
LAMP_COLOR = unreal.Color(r=255, g=186, b=112, a=255)
# Sol del 21 de junio a 4° sobre el horizonte, acimut 296,6°, visto desde Sevilla (37,38° N).
SUN_YAW, SUN_PITCH, SUN_LUX = 26.6, -4.0, 9.0
EXPOSURE_BIAS = -0.2
# Etiqueta con la huella del archivo del que sale cada pieza: si no ha cambiado, no se reimporta.
MARK = "Huella"
# Parte de cada árbol que siempre está en memoria: sin ella, al acercarse aparece a bloques hasta que carga.
RESIDENT_KB = 2048
LEAFY = {"Maceta", "Jardinera"}
GRASS = {"Cesped", "Matojo"}
# Transparentes: sin Nanite, y dejan de dibujarse entre estas dos distancias.
PANES = {"Luna"}
PANE_REACH_CM = (7000, 9000)
# El viento solo se calcula cerca, y su sombra no se rehace en cada fotograma.
WIND_DISTANCE_CM = 6000


def read(name: str) -> dict:
    with open(os.path.join(DATA, name), encoding="utf-8") as file:
        return json.load(file)


def read_kit() -> dict:
    with open(os.path.join(KIT, "kit.json"), encoding="utf-8") as file:
        return json.load(file)


def species(name: str) -> str:
    """Nombre del árbol sin el número de variante."""
    return name.rstrip("0123456789")


def collision_boxes(name: str, mesh: unreal.StaticMesh) -> list[unreal.Box]:
    if name in EXACT:
        return []
    post = POSTS.get(name) or TRUNKS.get(species(name))
    if post:
        half, height = post
        return [unreal.Box(unreal.Vector(-half, -half, 0), unreal.Vector(half, half, height))]
    box = mesh.get_bounding_box()
    return [unreal.Box(box.min, box.max)]


def fingerprint(path: str, *settings: object) -> str:
    """Huella de un archivo y de los ajustes con los que se importa."""
    with open(path, "rb") as file:
        return hashlib.sha256(file.read() + repr(settings).encode()).hexdigest()


def import_pieces(kit: dict, materials: dict[str, unreal.MaterialInterface]) -> dict[str, unreal.StaticMesh]:
    meshes = {}
    for name in kit["pieces"]:
        planted = species(name) in TRUNKS or name in GRASS
        # Sin conservar el área, las copas se quedan sin hojas de lejos.
        shape = Shape.VOXELIZE if planted else Shape.PRESERVE_AREA if name in LEAFY else Shape.NONE
        path = f"{PIECES}/SM_{name}"
        mark = fingerprint(os.path.join(KIT, f"SM_{name}.fbx"), shape, RESIDENT_KB if planted else 0, name in EXACT, POSTS.get(name), TRUNKS.get(species(name)), kit["pieces"][name].get("own_uvs", False))
        if assets.does_asset_exist(path) and assets.get_metadata_tag(assets.load_asset(path), MARK) == mark:
            meshes[name] = assets.load_asset(path)
            continue
        mesh = import_mesh(f"SM_{name}", materials, PIECES, name not in PANES, KIT, 1.0 if name in EXACT else FALLBACK_TRIANGLES, shape, RESIDENT_KB if planted else 0)
        if not unreal.SevillaStreetBuilder.prepare_piece(mesh, collision_boxes(name, mesh), kit["pieces"][name].get("own_uvs", False)):
            raise RuntimeError(f"No se pudo preparar {name}")
        assets.set_metadata_tag(mesh, MARK, mark)
        save(mesh)
        meshes[name] = mesh
    for path in assets.list_assets(PIECES, recursive=True):
        if path not in {mesh.get_path_name() for mesh in meshes.values()} and not assets.delete_asset(path):
            raise RuntimeError(f"No se pudo borrar {path}")
    return meshes


def paint(component: unreal.InstancedStaticMeshComponent, mesh: unreal.StaticMesh, variant: list[str], materials: dict[str, unreal.MaterialInterface]) -> None:
    """Cambia los colores de los recercos, la carpintería y las lonas según la fachada."""
    for index, slot in enumerate(mesh.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name"))
        if name == "Recerco" and variant:
            component.set_material(index, materials[f"Revoco{variant[0]}"])
        elif name == "Lona" and variant:
            component.set_material(index, materials[f"Lona{variant[0]}"])
        elif name in ("Carpinteria", "Madera") and len(variant) > 1:
            component.set_material(index, materials[f"Madera{variant[1]}"])
        elif name == "VidrioComercio" and len(variant) > 2:
            component.set_material(index, materials[f"Comercio{variant[2]}"])


def transform(name: str, position: unreal.Vector, yaw: float, factor: float) -> unreal.Transform:
    scale = unreal.Vector(factor, 1.0, 1.0) if name in STRETCHED else unreal.Vector(factor, factor, factor)
    return unreal.Transform(position, unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), scale)


def add(actor: unreal.Actor, key: str, transforms: list[unreal.Transform], meshes: dict, materials: dict) -> unreal.InstancedStaticMeshComponent:
    name, *variant = key.split("|")
    solid = name in SOLID or name in POSTS or name in EXACT or species(name) in TRUNKS
    component = unreal.SevillaStreetBuilder.add_instances(actor, meshes[name], transforms, solid)
    if component is None:
        raise RuntimeError(f"No se pudo colocar {key}")
    paint(component, meshes[name], variant, materials)
    return component


def lamp(track: Track, name: str, position: unreal.Vector) -> None:
    candelas, reach, visible = LAMPS[name]
    actor = track.spawn(unreal.PointLight, position.x / 100.0, position.y / 100.0, position.z / 100.0, label=f"Luz {name}")
    light = actor.point_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    for prop, value in {"intensity": candelas, "attenuation_radius": reach, "light_color": LAMP_COLOR, "source_radius": 10.0, "max_draw_distance": visible, "max_distance_fade_range": visible * 0.2}.items():
        light.set_editor_property(prop, value)


def holder(track: Track, label: str) -> unreal.Actor:
    """Actor vacío del que cuelgan las piezas."""
    actor = track.spawn(unreal.StaticMeshActor, label=label)
    actor.static_mesh_component.set_collision_profile_name("NoCollision")
    return actor


def sway(component: unreal.InstancedStaticMeshComponent) -> None:
    component.set_editor_property("world_position_offset_disable_distance", WIND_DISTANCE_CM)
    component.set_editor_property("shadow_cache_invalidation_behavior", unreal.ShadowCacheInvalidationBehavior.STATIC)


def place_street(track: Track, kit: dict, meshes: dict, materials: dict) -> int:
    total = 0
    for label, file in (("Calle Betis", "street.json"), ("Mobiliario", "urban.json"), ("Fachadas", "facades.json")):
        actor = holder(track, label)
        for key, rows in read(file).items():
            name = key.split("|")[0]
            # Los coches aparcados los pone traffic_scene.
            if name == "Aparcado":
                continue
            transforms = [transform(name, unreal.Vector(x, y, z), yaw, factor) for x, y, z, yaw, factor in rows]
            component = add(actor, key, transforms, meshes, materials)
            if name in GRASS:
                sway(component)
            if name in PANES:
                component.set_cull_distances(*PANE_REACH_CM)
                component.set_editor_property("cast_shadow", False)
            if name.startswith(("Interior", "Vitrina")):
                # La luz ya va calculada y queda detrás de la fachada: ni sombras ni trazado de rayos.
                for prop in ("cast_shadow", "visible_in_ray_tracing", "affect_distance_field_lighting", "affect_dynamic_indirect_lighting"):
                    component.set_editor_property(prop, False)
            total += len(rows)
            for spot in kit["lights"].get(name, []):
                for place in transforms:
                    lamp(track, name, place.transform_location(to_unreal(spot)))
    return total


def place_trees(track: Track, meshes: dict, materials: dict) -> int:
    """Árboles del inventario municipal. El último dato de cada uno es su altura en metros."""
    actor = holder(track, "Arbolado")
    total = 0
    for name, rows in read("trees.json").items():
        tall = meshes[name].get_bounding_box().max.z
        component = add(actor, name, [transform(name, unreal.Vector(x, y, z), yaw, height * 100.0 / tall) for x, y, z, yaw, height in rows], meshes, materials)
        sway(component)
        total += len(rows)
    return total


def place_bridge(track: Track, kit: dict, meshes: dict, materials: dict) -> None:
    data = read("bridge.json")
    actor = holder(track, "Puente de Triana")
    actor.set_actor_location_and_rotation(unreal.Vector(*data["origin_cm"]), unreal.Rotator(roll=0.0, pitch=data["pitch"], yaw=data["yaw"]), False, False)
    groups: dict[str, list[unreal.Transform]] = {}
    for name, x, y, z, yaw, factor in kit["bridge"]:
        groups.setdefault(name, []).append(transform(name, to_unreal([x, y, z]), -yaw, factor))
    for name, transforms in groups.items():
        add(actor, name, transforms, meshes, materials)
        for spot in kit["lights"].get(name, []):
            for place in transforms:
                lamp(track, name, actor.get_actor_transform().transform_location(place.transform_location(to_unreal(spot))))


def sunset(track: Track) -> None:
    sun = track.spawn(unreal.DirectionalLight, z=50.0, yaw=SUN_YAW, pitch=SUN_PITCH, label="Sol")
    light = sun.light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("intensity", SUN_LUX)
    light.set_editor_property("atmosphere_sun_light", True)
    track.spawn(unreal.SkyAtmosphere, label="Atmosfera")
    sky = track.spawn(unreal.SkyLight, z=10.0, label="Cielo")
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.light_component.set_editor_property("real_time_capture", True)
    fog = track.spawn(unreal.ExponentialHeightFog, label="Bruma")
    for prop, value in {"fog_density": 0.012, "fog_height_falloff": 0.10, "enable_volumetric_fog": True, "volumetric_fog_extinction_scale": 0.6, "volumetric_fog_distance": 12000.0}.items():
        fog.component.set_editor_property(prop, value)
    volume = track.spawn(unreal.PostProcessVolume, label="Exposicion")
    volume.set_editor_property("unbound", True)
    settings = volume.get_editor_property("settings")
    settings.set_editor_property("override_auto_exposure_bias", True)
    settings.set_editor_property("auto_exposure_bias", EXPOSURE_BIAS)
    volume.set_editor_property("settings", settings)
