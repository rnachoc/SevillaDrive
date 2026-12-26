"""Genera el coche completo y lo guarda en Art/coche/coche.blend.

blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_car.py -- [--render CARPETA] [--export CARPETA]
"""

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from car import body, details, export, scene, wheels  # noqa: E402
from car.panels import Projector  # noqa: E402

BLEND = ROOT / "Art" / "coche" / "coche.blend"
MATERIALS = {
    "Pintura": dict(color=(0.006, 0.006, 0.007), roughness=0.10, coat=1.0),
    "Negro": dict(color=(0.010, 0.010, 0.011), roughness=0.18, coat=0.5),
    "Carbono": dict(color=(0.020, 0.020, 0.022), roughness=0.34, coat=0.6),
    "Hueco": dict(color=(0.004, 0.004, 0.004), roughness=0.75),
    "Junta": dict(color=(0.001, 0.001, 0.001), roughness=0.9),
    "Cristal": dict(color=(0.012, 0.014, 0.016), roughness=0.03, coat=1.0),
    "Cromo": dict(color=(0.42, 0.43, 0.45), roughness=0.16, metallic=1.0),
    "Espejo": dict(color=(0.80, 0.82, 0.85), roughness=0.02, metallic=1.0),
    "Faro": dict(color=(0.045, 0.050, 0.058), roughness=0.05, coat=1.0),
    "Lente": dict(color=(0.55, 0.62, 0.72), roughness=0.04, metallic=0.6, coat=1.0),
    "LuzBlanca": dict(color=(0.90, 0.95, 1.0), roughness=0.3, glow=5.0),
    "PilotoRojo": dict(color=(0.22, 0.003, 0.005), roughness=0.08, coat=1.0),
    "LuzRoja": dict(color=(1.0, 0.015, 0.012), roughness=0.3, glow=1.4),
    "Matricula": dict(color=(0.30, 0.30, 0.29), roughness=0.5),
    "Neumatico": dict(color=(0.012, 0.012, 0.012), roughness=0.80),
    "Llanta": dict(color=(0.014, 0.014, 0.015), roughness=0.20, metallic=0.3, coat=0.8),
    "Disco": dict(color=(0.30, 0.30, 0.31), roughness=0.35, metallic=1.0),
    "Pinza": dict(color=(0.45, 0.008, 0.008), roughness=0.25, coat=0.8),
}
VIEWS = {
    "delantera": ((6.4, 4.6, 1.50), (0.0, 0, 0.62), 60),
    "trasera": ((-6.4, 4.4, 1.85), (-0.1, 0, 0.62), 60),
    "lateral": ((-0.1, 11.5, 1.0), (-0.1, 0, 0.66), 76),
    "frente": ((8.5, 0, 0.95), (0, 0, 0.66), 90),
    "zaga": ((-8.5, 0, 1.25), (0, 0, 0.70), 90),
    "arriba": ((-0.1, 0.01, 11), (-0.1, 0, 0), 74),
}


def subtract(shell: bpy.types.Object, cutter: bpy.types.Object) -> None:
    modifier = shell.modifiers.new("Corte", "BOOLEAN")
    modifier.operation, modifier.solver, modifier.object = "DIFFERENCE", "EXACT", cutter
    modifier.material_mode = "TRANSFER"
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter)


def add_body(vertices: np.ndarray, faces: list, cuts: list[details.Part], materials: dict) -> None:
    """Carrocería con los pasos de rueda y las tomas de aire recortados."""
    shell = scene.add_mesh("Carroceria", vertices, faces, materials["Pintura"])
    shell.data.materials.append(materials["Hueco"])
    for axle in (body.AXLE_X, -body.AXLE_X):
        for side in (1, -1):
            points, sides = wheels.lathe([(0.0, body.ARCH_RADIUS), (0.60, body.ARCH_RADIUS)], 128)
            sides += [tuple(range(128)), tuple(range(128, 256))]
            subtract(shell, scene.add_mesh("Corte", points * [1, side, 1] + [axle, side * 0.60, body.WHEEL_RADIUS], sides, materials["Hueco"]))
    for cut in cuts:
        subtract(shell, scene.add_mesh(cut.name, cut.vertices, cut.faces, materials[cut.material]))
    shell.data.set_sharp_from_angle(angle=scene.SHARP_ANGLE)


def add_wheels(materials: dict) -> None:
    for axle, front in ((body.AXLE_X, True), (-body.AXLE_X, False)):
        for side, letter in ((1, "L"), (-1, "R")):
            corner = f"{'F' if front else 'B'}{letter}"
            pieces = (("Neumatico", wheels.tyre()), ("Llanta", wheels.rim()), ("Disco", wheels.disc()), ("Pinza", wheels.caliper(-1.2 if front else 1.2)))
            for name, (points, faces) in pieces:
                scene.add_mesh(f"{name}_{corner}", points * [1, side, 1] + [axle, side * body.TRACK_HALF, body.WHEEL_RADIUS], faces, materials[name])


def build() -> None:
    scene.reset()
    materials = {name: scene.material(name, **values) for name, values in MATERIALS.items()}
    vertices, faces = body.surface()
    projector = Projector(vertices, faces)
    add_body(vertices, faces, details.recesses(projector), materials)
    parts = details.glass(projector) + details.seams(projector) + details.front_end(projector) + details.rear_end(projector)
    parts += details.spoiler(projector) + details.aero() + details.trim(projector)
    for part in parts:
        scene.add_mesh(part.name, part.vertices, part.faces, materials[part.material], part.normals)
    add_wheels(materials)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", type=Path)
    parser.add_argument("--export", type=Path)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--width", type=int, default=1000)
    parser.add_argument("--views", nargs="*", default=list(VIEWS))
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    build()
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    print("triangulos", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
    if options.export:
        export.write(options.export, MATERIALS)
    if options.render:
        scene.studio()
        scene.setup_render(options.samples, (options.width, options.width * 9 // 16))
        for name in options.views:
            scene.shoot(options.render / f"{name}.png", *VIEWS[name])


if __name__ == "__main__":
    main()
