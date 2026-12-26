"""Imágenes de comprobación del coche ya generado, en materiales neutros o en los finales.

blender -b --factory-startup --python-exit-code 1 -P Tools/blender/review.py -- --out CARPETA [--neutral] [--public] [--views ...]
"""

import argparse
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from car import export, scene  # noqa: E402

BLEND = ROOT / "Art" / "coche" / "coche.blend"
# Posición de la cámara, punto al que mira y focal.
VIEWS = {
    "frontal": ((8.5, 0, 0.95), (0, 0, 0.66), 95),
    "trasera": ((-8.5, 0, 1.25), (0, 0, 0.70), 95),
    "lateral": ((-0.1, 9.6, 1.0), (-0.1, 0, 0.66), 66),
    "frontal-tres-cuartos": ((6.4, 4.6, 1.35), (0.05, 0, 0.62), 58),
    "trasero-tres-cuartos": ((-6.4, 4.4, 1.60), (-0.1, 0, 0.62), 58),
    "rueda": ((2.6, 3.2, 0.55), (1.42, 0.8, 0.345), 90),
    "faro": ((4.2, 2.2, 1.0), (1.95, 0.62, 0.66), 105),
    "parrilla": ((4.8, 0.9, 0.85), (2.2, 0, 0.55), 75),
}
DARK, CLEAR = ("Hueco", "Junta"), ("Cristal", "Parabrisas")


def neutralize() -> None:
    """Gris liso en todo el coche: sin pintura ni reflejos que tapen los defectos."""
    clay, dark, clear = (scene.material(name, (value,) * 3, rough) for name, value, rough in (("Neutro", 0.42, 0.45), ("NeutroOscuro", 0.05, 0.6), ("NeutroCristal", 0.13, 0.12)))
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            for slot in obj.material_slots:
                slot.material = dark if slot.material.name in DARK else clear if slot.material.name in CLEAR else clay


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--neutral", action="store_true")
    parser.add_argument("--public", action="store_true", help="oculta las piezas propias de esta copia")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--views", nargs="*", default=list(VIEWS))
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    if options.public:
        for obj in bpy.data.objects:
            obj.hide_render = obj.name.startswith((export.LOCAL_BODY, export.LOCAL_WHEEL))
    if options.neutral:
        neutralize()
    scene.studio()
    scene.setup_render(options.samples, (options.width, options.width * 9 // 16))
    for name in options.views:
        scene.shoot(options.out / f"{name}.png", *VIEWS[name])


if __name__ == "__main__":
    main()
