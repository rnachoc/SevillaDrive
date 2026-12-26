"""Genera el coche completo y lo guarda en Art/coche/coche.blend.

blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_car.py -- [--export CARPETA]

Las imágenes de comprobación las hace review.py.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from car import body, cabin, export, front, layout, rear, scene, shell, side, wheels  # noqa: E402
from car.panels import Projector  # noqa: E402

BLEND = ROOT / "Art" / "coche" / "coche.blend"
MATERIALS = {
    "Pintura": dict(color=(0.0050, 0.0050, 0.0062), roughness=0.34, metallic=0.9, coat=1.0, finish="metalizado"),
    "Negro": dict(color=(0.010, 0.010, 0.011), roughness=0.18, coat=0.5),
    "Carbono": dict(color=(0.016, 0.016, 0.018), roughness=0.34, coat=1.0, finish="trenzado"),
    "Hueco": dict(color=(0.004, 0.004, 0.004), roughness=0.75, two_sided=True),
    "Junta": dict(color=(0.001, 0.001, 0.001), roughness=0.9),
    "Interior": dict(color=(0.018, 0.018, 0.020), roughness=0.65, finish="grano", two_sided=True),
    "Cuero": dict(color=(0.022, 0.021, 0.021), roughness=0.42, finish="grano"),
    "Plastico": dict(color=(0.012, 0.012, 0.012), roughness=0.55, finish="grano"),
    "Cromo": dict(color=(0.72, 0.73, 0.75), roughness=0.10, metallic=1.0),
    "Espejo": dict(color=(0.80, 0.82, 0.85), roughness=0.02, metallic=1.0),
    "NegroBrillo": dict(color=(0.006, 0.006, 0.006), roughness=0.08, coat=1.0),
    "Reflector": dict(color=(0.16, 0.165, 0.175), roughness=0.22, metallic=1.0),
    "ReflectorRojo": dict(color=(0.42, 0.012, 0.012), roughness=0.25, metallic=0.7),
    "Catadioptrico": dict(color=(0.35, 0.004, 0.006), roughness=0.12, coat=1.0),
    "Led": dict(color=(0.75, 0.82, 0.90), roughness=0.10, coat=1.0, glow=0.35),
    "Lente": dict(color=(0.55, 0.62, 0.72), roughness=0.04, metallic=0.6, coat=1.0),
    "LuzBlanca": dict(color=(0.90, 0.95, 1.0), roughness=0.3, glow=5.0),
    "LuzRoja": dict(color=(1.0, 0.015, 0.012), roughness=0.3, glow=1.4),
    "Matricula": dict(color=(0.30, 0.30, 0.29), roughness=0.5),
    "Neumatico": dict(color=(0.013, 0.013, 0.013), roughness=0.78, finish="grano"),
    "Llanta": dict(color=(0.014, 0.014, 0.015), roughness=0.20, metallic=0.3, coat=0.8),
    "Tornillo": dict(color=(0.10, 0.10, 0.105), roughness=0.30, metallic=1.0),
    "Disco": dict(color=(0.42, 0.42, 0.43), roughness=0.32, metallic=1.0),
    "Pinza": dict(color=(0.45, 0.008, 0.008), roughness=0.25, coat=0.8),
}
GLASSES = {"Cristal": (0.30, 0.33, 0.34), "Parabrisas": (0.74, 0.79, 0.78), "Optica": (0.93, 0.95, 0.97), "OpticaRoja": (0.86, 0.10, 0.10)}

def add_body(sheet: shell.Sheet, materials: dict) -> None:
    """Carrocería en piezas independientes, con sus cristales, faros y fondos."""
    for name, piece in layout.pieces(sheet).items():
        for label, vertices, faces, normals in shell.whole(piece):
            scene.add_mesh(label, vertices, faces, materials[layout.MATERIALS.get(name, "Pintura")], normals)


def add_wheels(materials: dict) -> None:
    for axle, front in ((body.AXLE_X, True), (-body.AXLE_X, False)):
        for sign, letter in ((1, "L"), (-1, "R")):
            corner = f"{'F' if front else 'B'}{letter}"
            pieces = [*export.WHEEL_PIECES, ("Pinza", "Pinza", lambda: wheels.caliper(-1.2 if front else 1.2))]
            for name, look, make in pieces:
                points, faces = make()
                scene.add_mesh(f"{name}_{corner}", points * [1, sign, 1] + [axle, sign * body.TRACK_HALF, body.WHEEL_RADIUS], faces, materials[look])


def build() -> None:
    scene.reset()
    materials = {name: scene.material(name, **values) for name, values in MATERIALS.items()} | {name: scene.glass(name, tint) for name, tint in GLASSES.items()}
    sheet = shell.Sheet(body.sheet())
    projector = Projector(sheet)
    add_body(sheet, materials)
    parts = front.front_end(projector) + side.side_trim(projector) + rear.rear_end(projector) + cabin.cabin()
    # Piezas que cada uno añade en su copia y no se publican.
    if importlib.util.find_spec("car.local"):
        from car import local
        parts += local.parts(projector)
    for part in parts:
        scene.add_mesh(part.name, part.vertices, part.faces, materials[part.material], part.normals)
    add_wheels(materials)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    build()
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    print("triangulos", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
    if options.export:
        export.write(options.export, MATERIALS, GLASSES)


if __name__ == "__main__":
    main()
