"""Genera las piezas de la calle: renders de revisión y FBX para Unreal.

blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_street.py -- [--review] [--export] [--only Nombre ...]
"""

import argparse
import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from car import scene  # noqa: E402
from car.export import _save  # noqa: E402
from car.parts import Part  # noqa: E402
from street import amenities, bridge, bullring, facade, fittings, fixtures, galleries, lamps, landmarks, palms, plants, shopfronts, shops, statues, tower, trees, vehicles  # noqa: E402
from street.leaves import Mesh  # noqa: E402

OUT = ROOT / "Art" / "calle"
STUDIO_M = 4.0
Maker = Callable[[], list[Part]]

KIT: dict[str, Maker] = {
    "Ventana": facade.window, "Reja": facade.grille, "Balcon": facade.balcony, "Balconera": facade.tall_window, "ArcoVentana": facade.arched_window, "ArcoBalcon": facade.arched_balcony,
    "Cierro": facade.bay_window, "Corrido": facade.long_balcony, "CorridoLado": facade.long_balcony_end, "Portal": facade.doorway, "Garaje": facade.garage, "PortonArco": facade.arched_gate, "EstatuaEcuestre": statues.rider_statue, "EstatuaHombre": statues.man_statue, "EstatuaDama": statues.lady_statue, "Tienda": facade.shop,
    "Toldo": facade.awning, "Alero": facade.eave, "BarandaAzotea": facade.roof_rail, "Remate": facade.finial, "FarolMural": facade.wall_lantern, "Maceta": facade.flowerpot, "Farola": lamps.street_lamp, "FarolaPuente": lamps.bridge_lamp,
    "BarandillaPuente": lamps.bridge_railing, "Pilarote": lamps.bridge_pedestal, "Barandilla": lamps.railing, "Bolardo": lamps.bollard, "Sombrilla": lamps.parasol, "Mesa": lamps.table, "Banco": lamps.bench,
    **galleries.PIECES, **bullring.PIECES, **fittings.PIECES, **fixtures.PIECES, **amenities.PIECES, **trees.PIECES, **palms.PIECES, **plants.PIECES,
    **bridge.PIECES, **landmarks.PIECES, **tower.PIECES, **shopfronts.PIECES, **shops.PIECES, **vehicles.PIECES,
}
# Comercios inventados.
FONTS = ("YesevaOne", "AbrilFatface", "BebasNeue", "Pacifico", "Limelight")
SIGNS = ("Bar El Altozano", "Taberna La Orilla", "Casa Curro", "Heladería Azahar", "Cerámica La Cava", "Bodega Santa Ana", "Freiduría El Muelle", "Café Alameda",
         "Bar La Noria", "Taberna El Cántaro", "Mesón Los Arcos", "Azulejos El Torno", "Loza Marisma", "Papelería Tinta Fina", "Librería El Faro", "Zapatería Compás",
         "Ultramarinos Rocío", "Frutería La Huerta", "Mercería Encaje", "Farmacia Ribera", "Confitería Canela", "Floristería Jazmín", "Telas Zahara", "Regalos Alborada",
         "Bar Los Geranios", "Tetería El Zoco", "Joyería Nácar", "Óptica Mirador", "Peluquería Rizos", "Panadería Espiga", "Ferretería El Yunque", "Juguetería Trompo")
# Tabla y letras de cada rótulo, por turno.
BOARDS = (("Rotulo", "Letras"), ("RotuloCrema", "LetrasNegras"), ("RotuloVerde", "Letras"), ("RotuloAzul", "LetrasBlancas"), ("RotuloGranate", "LetrasBlancas"))
# (color lineal, rugosidad, metal, brillo propio)
LOOKS: dict[str, tuple[tuple[float, float, float], float, float, float]] = {
    "Jamba": ((0.72, 0.70, 0.66), 0.85, 0, 0), "Recerco": ((0.62, 0.36, 0.08), 0.85, 0, 0), "Carpinteria": ((0.05, 0.09, 0.05), 0.45, 0, 0), "CarpinteriaClara": ((0.70, 0.69, 0.65), 0.45, 0, 0),
    "Madera": ((0.13, 0.055, 0.022), 0.5, 0, 0), "MaderaGranate": ((0.14, 0.02, 0.018), 0.45, 0, 0), "MuroBlanco": ((0.70, 0.68, 0.62), 0.85, 0, 0), "MuroAlbero": ((0.56, 0.32, 0.07), 0.85, 0, 0), "Vidrio": ((0.02, 0.025, 0.03), 0.06, 0, 0), "VidrioComercio": ((0.30, 0.20, 0.10), 0.08, 0, 0.5), "Persiana": ((0.62, 0.60, 0.54), 0.6, 0, 0),
    "Hierro": ((0.012, 0.012, 0.014), 0.45, 0.6, 0), "HierroGranate": ((0.14, 0.030, 0.025), 0.45, 0.2, 0), "HierroGris": ((0.46, 0.44, 0.37), 0.55, 0.1, 0), "Granito": ((0.33, 0.32, 0.31), 0.7, 0, 0), "Laton": ((0.60, 0.42, 0.16), 0.3, 1, 0),
    "Lona": ((0.70, 0.66, 0.55), 0.9, 0, 0), "Rotulo": ((0.06, 0.045, 0.03), 0.5, 0, 0), "Letras": ((0.80, 0.66, 0.34), 0.5, 0, 0), "RotuloCrema": ((0.62, 0.56, 0.43), 0.5, 0, 0), "RotuloVerde": ((0.018, 0.065, 0.035), 0.4, 0, 0), "RotuloAzul": ((0.022, 0.055, 0.17), 0.25, 0, 0), "RotuloGranate": ((0.13, 0.016, 0.018), 0.4, 0, 0), "LetrasNegras": ((0.02, 0.018, 0.016), 0.5, 0, 0), "LetrasBlancas": ((0.72, 0.70, 0.64), 0.5, 0, 0), "LuzFarol": ((1.0, 0.72, 0.38), 0.3, 0, 3), "Barro": ((0.40, 0.14, 0.06), 0.8, 0, 0),
    "HojaMaceta": ((0.055, 0.145, 0.028), 0.55, 0, 0), "Flor": ((0.70, 0.025, 0.045), 0.6, 0, 0), "Naranja": ((0.80, 0.25, 0.01), 0.45, 0, 0),
    "HojaNaranjo": ((0.030, 0.085, 0.014), 0.42, 0, 0), "HojaTipuana": ((0.070, 0.145, 0.026), 0.55, 0, 0), "HojaJacaranda": ((0.062, 0.135, 0.030), 0.55, 0, 0), "HojaPlatano": ((0.085, 0.165, 0.030), 0.60, 0, 0), "HojaFrondoso": ((0.034, 0.085, 0.020), 0.45, 0, 0),
    "HojaArbolito": ((0.065, 0.140, 0.032), 0.55, 0, 0), "HojaCipres": ((0.022, 0.055, 0.020), 0.65, 0, 0), "HojaPino": ((0.040, 0.090, 0.022), 0.60, 0, 0), "HojaPalma": ((0.060, 0.110, 0.040), 0.50, 0, 0), "HojaAbanico": ((0.055, 0.120, 0.025), 0.50, 0, 0), "HojaHierba": ((0.075, 0.135, 0.026), 0.60, 0, 0), "HojaPaja": ((0.30, 0.225, 0.095), 0.75, 0, 0), "HojaSeca": ((0.26, 0.17, 0.08), 0.80, 0, 0),
    "CortezaNaranjo": ((0.17, 0.15, 0.11), 0.9, 0, 0), "CortezaTipuana": ((0.13, 0.10, 0.075), 0.9, 0, 0), "CortezaJacaranda": ((0.20, 0.15, 0.11), 0.9, 0, 0), "CortezaPlatano": ((0.36, 0.34, 0.28), 0.85, 0, 0), "CortezaPalmera": ((0.13, 0.10, 0.075), 0.9, 0, 0), "CortezaWashingtonia": ((0.27, 0.23, 0.18), 0.9, 0, 0),
    "Aluminio": ((0.55, 0.55, 0.56), 0.35, 1, 0), "Mimbre": ((0.32, 0.20, 0.09), 0.7, 0, 0), "Sillar": ((0.42, 0.33, 0.21), 0.85, 0, 0), "Tablero": ((0.30, 0.18, 0.12), 0.8, 0, 0), "Teja": ((0.42, 0.19, 0.09), 0.85, 0, 0), "Enfoscado": ((0.68, 0.55, 0.45), 0.85, 0, 0), "Sombra": ((0.015, 0.015, 0.018), 0.3, 0, 0), "Esfera": ((0.75, 0.74, 0.70), 0.4, 0, 0),
    "LadrilloTallado": ((0.36, 0.13, 0.055), 0.85, 0, 0), "Azulejo": ((0.16, 0.22, 0.34), 0.2, 0, 0), "Roca": ((0.16, 0.14, 0.11), 0.9, 0, 0),
    "Tapial": ((0.48, 0.385, 0.265), 0.9, 0, 0), "LadrilloTorre": ((0.40, 0.285, 0.185), 0.9, 0, 0), "AzulejoVerde": ((0.03, 0.20, 0.13), 0.2, 0, 0), "Dorado": ((0.56, 0.36, 0.075), 0.35, 0, 0), "MaderaTorre": ((0.075, 0.038, 0.022), 0.6, 0, 0), "VidrioTorre": ((0.02, 0.025, 0.03), 0.08, 0, 0), "Hueco": ((0.012, 0.011, 0.010), 0.9, 0, 0),
    "Chasis": ((0.018, 0.018, 0.018), 0.55, 0, 0), "Galvanizado": ((0.38, 0.39, 0.40), 0.45, 1, 0), "GrisFarola": ((0.12, 0.125, 0.13), 0.45, 0.3, 0), "Fundicion": ((0.055, 0.052, 0.050), 0.55, 0.8, 0), "TierraAlcorque": ((0.13, 0.085, 0.050), 0.95, 0, 0),
    "ChapaVerde": ((0.018, 0.060, 0.035), 0.45, 0, 0), "ChapaAmarilla": ((0.72, 0.42, 0.015), 0.45, 0, 0), "LuzApagadaRoja": ((0.12, 0.008, 0.006), 0.25, 0, 0), "LuzApagadaAmbar": ((0.14, 0.055, 0.005), 0.25, 0, 0), "LuzApagadaVerde": ((0.006, 0.09, 0.03), 0.25, 0, 0), "LuzRoja": ((0.90, 0.03, 0.02), 0.25, 0, 5.0), "LuzAmbar": ((0.95, 0.40, 0.01), 0.25, 0, 5.0), "LuzVerde": ((0.05, 1.0, 0.45), 0.3, 0, 3),
    "SenalAzul": ((0.010, 0.075, 0.33), 0.35, 0, 0), "SenalBlanca": ((0.78, 0.78, 0.76), 0.35, 0, 0), "SenalRoja": ((0.52, 0.012, 0.012), 0.35, 0, 0), "SenalNegra": ((0.012, 0.012, 0.012), 0.4, 0, 0),
    "Zinc": ((0.42, 0.43, 0.43), 0.5, 1, 0), "Chapa": ((0.62, 0.61, 0.57), 0.5, 0, 0), "Goma": ((0.02, 0.02, 0.02), 0.6, 0, 0),
    "Interior": ((0.5, 0.4, 0.3), 0.6, 0, 0), "Luna": ((0.10, 0.12, 0.14), 0.05, 0, 0),
    "PinturaTrafico": ((0.30, 0.31, 0.33), 0.28, 0.35, 0), "LunaTrafico": ((0.012, 0.014, 0.016), 0.06, 0, 0), "LuzCruce": ((0.90, 0.88, 0.80), 0.2, 0, 4.0), "PilotoTrafico": ((0.30, 0.008, 0.006), 0.2, 0, 0.6),
    "LlantaTrafico": ((0.34, 0.35, 0.36), 0.32, 0.9, 0), "RojoBus": ((0.42, 0.018, 0.016), 0.3, 0, 0), "LuzTaxi": ((0.10, 0.75, 0.20), 0.3, 0, 2.0),
}


# Dónde van las lentes de cada semáforo, cabeza a cabeza: (x, y, z, radio) en metros.
SIGNAL_LENSES = {
    "Semaforo": [fixtures.head_lenses(0.0, 2.35, 0.21, -0.25)],
    **{name: [fixtures.head_lenses(side * 3.95, 5.05, 0.30, -0.24), fixtures.head_lenses(0.0, 2.35, 0.21, -0.27)] for name, side in (("SemaforoBaculo", -1.0), ("SemaforoBaculoD", 1.0))},
}


def paint(neutral: bool) -> dict[str, bpy.types.Material]:
    if neutral:
        clay = scene.material("Neutro", (0.42, 0.42, 0.42), 0.55)
        return {name: clay for name in LOOKS}
    looks = {name: scene.material(name, color, rough, metal, glow=glow) for name, (color, rough, metal, glow) in LOOKS.items()}
    lit(looks["Interior"])
    return looks


def lit(material: bpy.types.Material) -> None:
    """Enseña el color ya iluminado de los interiores, que viaja en sus coordenadas."""
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    split = [tree.nodes.new("ShaderNodeSeparateXYZ") for _ in range(2)]
    for layer, node in zip(("Textura", "Copa"), split):
        source = tree.nodes.new("ShaderNodeUVMap")
        source.uv_map = layer
        tree.links.new(source.outputs["UV"], node.inputs["Vector"])
    color = tree.nodes.new("ShaderNodeCombineColor")
    for output, target in ((split[0].outputs["X"], "Red"), (split[0].outputs["Y"], "Green"), (split[1].outputs["X"], "Blue")):
        tree.links.new(output, color.inputs[target])
    tree.links.new(color.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1.0
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)


def lettering(text: str, material: bpy.types.Material, font: str) -> bpy.types.Object:
    """Letras en relieve, centradas en la tabla del rótulo."""
    curve = bpy.data.curves.new("Letras", "FONT")
    curve.font = bpy.data.fonts.load(str(ROOT / "Art" / "fuentes" / f"{font}-Regular.ttf"), check_existing=True)
    curve.body, curve.align_x, curve.align_y, curve.size, curve.extrude, curve.resolution_u = text, "CENTER", "CENTER", 0.24, 0.006, 3
    source = bpy.data.objects.new("Letras", curve)
    bpy.context.collection.objects.link(source)
    bpy.context.view_layer.update()
    mesh = source.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    fit = min(1.95 / source.dimensions.x, 0.27 / source.dimensions.y)
    points = [(v.co.x * fit, -0.045 - v.co.z, v.co.y * fit + 0.22) for v in mesh.vertices]
    result = scene.add_mesh("Letras", points, [tuple(p.vertices) for p in mesh.polygons], material)
    bpy.data.objects.remove(source)
    return result


def add_uvs(obj: bpy.types.Object, source: Mesh) -> None:
    corners = np.empty(len(obj.data.loops), dtype=np.int32)
    obj.data.loops.foreach_get("vertex_index", corners)
    for name, values in (("Textura", source.uv), ("Copa", source.extra)):
        obj.data.uv_layers.new(name=name).data.foreach_set("uv", values[corners].astype(np.float32).ravel())


def planar_uvs(obj: bpy.types.Object) -> None:
    """Coordenadas en metros, como las que pone Unreal a las piezas sin hojas."""
    data = obj.data
    points, normals, owners = np.empty(len(data.loops), dtype=np.int32), np.empty(len(data.polygons) * 3), np.repeat(np.arange(len(data.polygons)), [p.loop_total for p in data.polygons])
    data.loops.foreach_get("vertex_index", points)
    data.polygons.foreach_get("normal", normals)
    places = np.array([v.co for v in data.vertices])[points] * [1, -1, 1]
    normal = normals.reshape(-1, 3)[owners] * [1, -1, 1]
    along = np.column_stack([-normal[:, 1], normal[:, 0]])
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-6)
    uv = np.where(np.abs(normal[:, 2:]) >= 0.7, places[:, :2], np.column_stack([np.sum(places[:, :2] * along, axis=1), -places[:, 2]]))
    data.uv_layers.new(name="Textura").data.foreach_set("uv", uv.astype(np.float32).ravel())


def build(name: str, looks: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    sign = int(name[6:]) if name.startswith("Rotulo") else 0
    board, letters = BOARDS[sign % len(BOARDS)]
    parts = facade.sign_board(board) if name.startswith("Rotulo") else KIT[name]()
    objects = [scene.add_mesh(f"{name}_{p.name}", p.vertices, p.faces, looks[p.material], p.normals) for p in parts]
    for obj, source in zip(objects, parts):
        if isinstance(source, Mesh):
            add_uvs(obj, source)
        elif any(isinstance(p, Mesh) for p in parts):
            planar_uvs(obj)
    if name.startswith("Rotulo"):
        objects.append(lettering(SIGNS[sign], looks[letters], FONTS[sign * 3 % len(FONTS) if sign % 4 else sign // 4 % len(FONTS)]))
    return objects


def review(names: Sequence[str], folder: Path, neutral: bool) -> None:
    """Una imagen por pieza, en tres cuartos y encajada en el cuadro."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        scene.reset()
        scene.studio()
        scene.setup_render(48, (560, 560))
        objects = build(name, paint(neutral))
        points = np.array([tuple(corner) for obj in objects for corner in obj.bound_box])
        low, high = points.min(axis=0), points.max(axis=0)
        # El plató mide 18 m de radio: las piezas grandes se reducen.
        size = float((high - low).max())
        fit = min(1.0, STUDIO_M / size)
        for obj in objects:
            obj.scale, obj.location.z = (fit,) * 3, -low[2] * fit
        center = (low + high) / 2 * fit - (0, 0, low[2] * fit)
        scene.shoot(folder / f"{name}.png", center + np.array([0.9, -1.9, 0.25]) * size * fit, center, 62)


def review_bridge(folder: Path, neutral: bool) -> None:
    """El puente montado, desde los puntos de vista de las fotos de referencia."""
    folder.mkdir(parents=True, exist_ok=True)
    scene.reset()
    scene.setup_render(40, (1280, 720))
    looks = paint(neutral)
    originals = {name: build(name, looks) for name in dict.fromkeys(row[0] for row in bridge.places())}
    for name, x, y, z, turn, stretch in bridge.places():
        for source in originals[name]:
            copy = bpy.data.objects.new(source.name, source.data)
            copy.location, copy.rotation_euler, copy.scale = (x, y, z), (0, 0, np.radians(turn)), (stretch, 1, 1)
            bpy.context.collection.objects.link(copy)
    for source in (obj for group in originals.values() for obj in group):
        bpy.data.objects.remove(source)
    world = bpy.data.worlds.new("Cielo")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
    bpy.context.scene.world = world
    sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.5, 0.01, (np.radians(48), 0, np.radians(-35))
    bpy.context.collection.objects.link(sun)
    z = bridge.WATER_Z
    scene.add_mesh("Agua", [(-60, -200, z), (240, -200, z), (240, 200, z), (-60, 200, z)], [(0, 1, 2, 3)], scene.material("Agua", (0.05, 0.09, 0.05), 0.08))
    for name, eye, target, lens in (row for row in (("alzado", (76, -120, -5), (76, 0, -5), 28), ("vano", (32, -36, -9.3), (31, 0, -4.5), 28), ("triana", (-3, -26, -2.5), (40, 0, -5.5), 26), ("debajo", (143, -10.5, -9.0), (95, 1, -4.0), 24),
                                    ("sevilla", (122, -34, -6.5), (152, 0, -5.0), 28), ("tablero", (2, -1.8, 1.4), (60, 1.5, 0.8), 24), ("pila", (62, -22, -7.0), (53, -7, -4.5), 32), ("farola", (47, -3.5, 1.7), (53, -8.7, 2.6), 26), ("altozano", (31, -21, -8.0), (-1, -4, 0.5), 27)) if not os.environ.get("VISTAS") or row[0] in os.environ["VISTAS"].split()):
        scene.shoot(folder / f"{name}.png", eye, target, lens)


def export(names: Sequence[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name in names:
        scene.reset()
        objects = build(name, paint(False))
        counts[name] = {"triangles": sum(len(p.vertices) - 2 for obj in objects for p in obj.data.polygons), "materials": sorted({obj.data.materials[0].name for obj in objects}), "own_uvs": any(obj.data.uv_layers for obj in objects)}
        _save(OUT / f"SM_{name}.fbx", objects)
    lights = lamps.LIGHTS | amenities.LIGHTS
    known = json.loads((OUT / "kit.json").read_text(encoding="utf-8"))["pieces"] if (OUT / "kit.json").exists() else {}
    known = {name: data for name, data in known.items() if name in KIT or name.startswith("Rotulo")}
    looks = {name: {"color": color, "roughness": rough, "metallic": metal, "glow": glow} for name, (color, rough, metal, glow) in LOOKS.items()}
    (OUT / "kit.json").write_text(json.dumps({"pieces": known | counts, "lights": lights, "bridge": bridge.places(), "vehicles": vehicles.sizes(), "signals": SIGNAL_LENSES, "looks": looks}, indent=1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--review", type=Path)
    parser.add_argument("--bridge", type=Path)
    parser.add_argument("--neutral", action="store_true")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--only", nargs="*")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    names = options.only or [*KIT, *(f"Rotulo{k}" for k in range(len(SIGNS)))]
    if options.review:
        review(names, options.review, options.neutral)
    if options.bridge:
        review_bridge(options.bridge, options.neutral)
    if options.export:
        export(names)


if __name__ == "__main__":
    main()
