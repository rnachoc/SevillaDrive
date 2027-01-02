"""Coches aparcados, tráfico y semáforos del mapa."""

import os

import unreal

from audio_scene import place_sounds
from build_test_track import Track
from import_car import to_unreal
from people_scene import place_people
from street_scene import DATA, add, holder, read, transform

# Qué aparca en Betis y con qué frecuencia; ni taxis ni autobuses.
PARKED = ("CocheCompacto", "CocheBerlina", "CocheCompacto", "CocheTodocamino", "CocheCompacto", "CocheBerlina", "CocheTodocamino", "CocheFurgoneta")
PAINTS = ((0.72, 0.72, 0.70), (0.28, 0.29, 0.30), (0.72, 0.72, 0.70), (0.07, 0.075, 0.08), (0.015, 0.045, 0.16), (0.72, 0.72, 0.70), (0.008, 0.008, 0.009), (0.30, 0.015, 0.012), (0.28, 0.29, 0.30), (0.40, 0.33, 0.22), (0.08, 0.008, 0.012))
UNLIT = {"LuzCruce": "Galvanizado", "PilotoTrafico": "LuzApagadaRoja"}
SIZES = ("length", "overhang", "base", "width", "height", "wheel", "wheel_scale")
# De la cara de la rueda al costado del coche, en cm.
TRACK_CM = 12.5


def wheels(size: dict, car: unreal.Transform) -> list[unreal.Transform]:
    result = []
    for x in (0.5, -0.5):
        for side in (-1.0, 1.0):
            place = unreal.Vector(x * size["base"], side * (size["width"] * 0.5 - TRACK_CM), size["wheel"])
            local = unreal.Transform(place, unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0 if side > 0 else 0.0), unreal.Vector(size["wheel_scale"], 1.0, size["wheel_scale"]))
            result.append(unreal.MathLibrary.compose_transforms(local, car))
    return result


def place_parked(track: Track, kit: dict, meshes: dict, materials: dict) -> int:
    """Coches quietos en las plazas de street.json. Qué coche hay en cada una es inventado."""
    rows = read("street.json").get("Aparcado", [])
    actor = holder(track, "Aparcados")
    cars: dict[str, list[tuple[unreal.Transform, tuple[float, float, float]]]] = {}
    tyres: list[unreal.Transform] = []
    for index, (x, y, z, yaw, _) in enumerate(rows):
        name = PARKED[(index * 5 + index // 7) % len(PARKED)]
        # street.json gira las piezas para que miren con +Y; los coches miran con +X.
        car = transform(name, unreal.Vector(x, y, z), yaw + 90.0, 1.0)
        cars.setdefault(name, []).append((car, PAINTS[(index * 7 + index // 5) % len(PAINTS)]))
        tyres.extend(wheels(kit["vehicles"][name], car))
    for name, group in cars.items():
        component = add(actor, name, [car for car, _ in group], meshes, materials)
        # Aparcado, con las luces apagadas.
        for slot, entry in enumerate(meshes[name].get_editor_property("static_materials")):
            if off := UNLIT.get(str(entry.get_editor_property("material_slot_name"))):
                component.set_material(slot, materials[off])
        component.set_num_custom_data_floats(4)
        for instance, (_, color) in enumerate(group):
            for channel, value in enumerate(color):
                component.set_custom_data_value(instance, channel, value, False)
    if tyres:
        add(actor, "RuedaTrafico", tyres, meshes, materials)
    return len(rows)


def place_traffic(track: Track, kit: dict, meshes: dict) -> None:
    builder = unreal.SevillaTrafficBuilder
    actor = track.spawn(unreal.TrafficSystem, label="Trafico")
    with open(os.path.join(DATA, "traffic.json"), encoding="utf-8") as file:
        if not builder.load_traffic(actor, file.read()):
            raise RuntimeError("No se pudo cargar traffic.json")
    for name, size in kit["vehicles"].items():
        builder.add_traffic_model(actor, meshes[name], meshes[size["wheel_mesh"]], [size[key] for key in SIZES], size["weight"], name == "Autobus", name == "CocheTaxi")
    place_people(actor)
    place_sounds(actor)
    builder.set_signal_lenses(actor, [meshes[f"Lente{color}"] for color in ("Roja", "Ambar", "Verde")])
    urban = read("urban.json")
    for piece, index, controller, phase in read("traffic.json")["posts"]:
        x, y, z, yaw, factor = urban[piece][index]
        post = transform(piece, unreal.Vector(x, y, z), yaw, factor)
        for head in kit["signals"].get(piece, []):
            for color, (px, py, pz, radius) in enumerate(head):
                place = post.transform_location(to_unreal([px, py, pz]))
                builder.add_signal_head(actor, unreal.Transform(place, unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), unreal.Vector(radius, 1.0, radius)), color, controller, phase)
