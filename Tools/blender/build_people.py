"""Peatones con esqueleto y animaciones propias, a partir de los personajes CC0 de MakeHuman.

Necesita MPFB y sus paquetes en Art/mpfb/user: lo prepara Tools/blender/setup_people.ps1.
BLENDER_USER_RESOURCES=Art/mpfb/user blender -b --python-exit-code 1 -P Tools/blender/build_people.py -- [--review carpeta] [--export] [--only Nombre ...]
"""

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402

from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.user_default.mpfb.services.targetservice import TargetService  # noqa: E402
from car import scene  # noqa: E402
from people import gait  # noqa: E402

OUT = ROOT / "Art" / "gente"
PACKS = ROOT / "Art" / "mpfb" / "user" / "extensions" / ".user" / "user_default" / "mpfb" / "data"
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
CLIPS = tuple(gait.SECONDS)
# Brazos caídos y dedos algo cerrados: la pose de reposo que se exporta.
# Hacia dónde apuntan brazo y antebrazo: (hacia fuera, hacia delante, hacia abajo).
UPPER_ARM, FOREARM = (0.13, -0.02, 1.0), (0.07, 0.16, 1.0)
FINGER_CURL = 22.0
CONTACT = ("foot_l", "foot_r", "ball_l", "ball_r")
# Se exporta en centímetros: en metros, Unreal pone un 100 en la raíz del esqueleto que las animaciones no respetan.
TO_CM = 100.0


class Person(NamedTuple):
    gender: float
    age: float
    weight: float
    height: float
    skin: str
    hair: str
    brows: str
    clothes: tuple[str, ...]
    races: tuple[float, float, float] = (0.0, 1.0, 0.0)
    muscle: float = 0.5


PEOPLE = {
    "Curro": Person(1.0, 0.50, 0.50, 0.52, "young_caucasian_male", "short02", "eyebrow001", ("male_casualsuit01", "shoes01")),
    "Manuel": Person(1.0, 0.72, 0.62, 0.46, "middleage_caucasian_male", "short04", "eyebrow002", ("male_casualsuit02", "shoes03")),
    "Antonio": Person(1.0, 0.88, 0.60, 0.40, "old_caucasian_male", "short04", "eyebrow006", ("male_elegantsuit01", "shoes02")),
    "Ousmane": Person(1.0, 0.50, 0.45, 0.60, "young_african_male", "afro01", "eyebrow001", ("male_casualsuit06", "shoes01"), (0.0, 0.0, 1.0), 0.6),
    "Rocio": Person(0.0, 0.50, 0.46, 0.50, "young_caucasian_female", "ponytail01", "eyebrow010", ("female_casualsuit01", "shoes05")),
    "Carmen": Person(0.0, 0.70, 0.60, 0.44, "middleage_caucasian_female", "bob02", "eyebrow011", ("female_elegantsuit01", "shoes06")),
    "Lucia": Person(0.0, 0.52, 0.42, 0.55, "young_caucasian_female2", "long01", "eyebrow012", ("female_casualsuit02", "shoes04")),
    "Mei": Person(0.0, 0.50, 0.45, 0.46, "young_asian_female", "bob01", "eyebrow010", ("female_sportsuit01", "shoes01"), (1.0, 0.0, 0.0)),
}


def settings(path: Path) -> dict[str, str]:
    """Pares clave y valor de un material de MakeHuman."""
    pairs = (line.split(None, 1) for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip() and line[0] not in "#/")
    return {p[0]: p[1].strip() for p in pairs if len(p) == 2}


def look(kind: str, folder: Path, mhmat: Path) -> bpy.types.Material:
    """Material con la textura de color; `kind` decide el tipo en Unreal."""
    texture = folder / settings(mhmat)["diffuseTexture"]
    result = bpy.data.materials.new(f"{kind}_{texture.stem.removesuffix('_diffuse')}")
    result.use_nodes = True
    tree = result.node_tree
    shader, image = tree.nodes["Principled BSDF"], tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(texture), check_existing=True)
    tree.links.new(image.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.55 if kind == "Piel" else 0.8
    if kind == "Pelo":
        tree.links.new(image.outputs["Alpha"], shader.inputs["Alpha"])
    return result


def dress(person: Person, body: bpy.types.Object) -> list[bpy.types.Object]:
    skin = PACKS / "skins" / person.skin
    body.data.materials.clear()
    body.data.materials.append(look("Piel", skin, next(skin.glob("*.mhmat"))))
    for polygon in body.data.polygons:
        polygon.material_index = 0
    result = [body]
    wanted = [("eyes", "low-poly", "Eyes", "Ropa"), ("eyebrows", person.brows, "Eyebrows", "Pelo"), ("hair", person.hair, "Hair", "Pelo"), *(("clothes", name, "Clothes", "Ropa") for name in person.clothes)]
    for group, name, kind, finish in wanted:
        folder = PACKS / group / name
        piece = HumanService.add_mhclo_asset(str(next(folder.glob("*.mhclo"))), body, asset_type=kind, subdiv_levels=0, material_type="NONE")
        source = PACKS / "eyes" / "materials" if group == "eyes" else folder
        piece.data.materials.clear()
        piece.data.materials.append(look(finish, source, source / "brown.mhmat" if group == "eyes" else next(folder.glob("*.mhmat"))))
        result.append(piece)
    return result


def turn(bone: bpy.types.PoseBone, spin: Quaternion) -> None:
    """Gira un hueso respecto a los ejes del personaje, no a los suyos."""
    rest = bone.bone.matrix_local.to_3x3().to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = rest.inverted() @ spin @ rest


def relax(rig: bpy.types.Object) -> None:
    for side, sign in (("l", 1.0), ("r", -1.0)):
        spins = []
        for name, (out, ahead, down) in (("upperarm", UPPER_ARM), ("lowerarm", FOREARM)):
            bone = rig.pose.bones[f"{name}_{side}"]
            along = rig.pose.bones[f"{'lowerarm' if name == 'upperarm' else 'hand'}_{side}"].bone.head_local - bone.bone.head_local
            # El personaje mira hacia -Y.
            spin = along.rotation_difference(Vector((out * sign, -ahead, -down)))
            turn(bone, spins[0].inverted() @ spin if spins else spin)
            spins.append(spin)
        for finger in FINGERS[1:]:
            for joint in ("01", "02", "03"):
                bone = rig.pose.bones[f"{finger}_{joint}_{side}"]
                across = rig.pose.bones[f"index_01_{side}"].bone.head_local - rig.pose.bones[f"pinky_01_{side}"].bone.head_local
                turn(bone, Quaternion(across.normalized(), np.radians(FINGER_CURL) * sign))
    bpy.context.view_layer.update()


def bake(name: str, pieces: list[bpy.types.Object], rig: bpy.types.Object) -> bpy.types.Object:
    """Una sola malla en la pose de reposo, sin las partes tapadas y con los dedos unidos a la mano."""
    graph = bpy.context.evaluated_depsgraph_get()
    copies = []
    for piece in pieces:
        mesh = bpy.data.meshes.new_from_object(piece.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        mesh.transform(piece.matrix_world)
        copy = bpy.data.objects.new(piece.name, mesh)
        bpy.context.collection.objects.link(copy)
        if not copy.vertex_groups:
            for group in piece.vertex_groups:
                copy.vertex_groups.new(name=group.name)
        copies.append(copy)
    for layer in (copy.data.uv_layers for copy in copies):
        layer[0].name = "UV"
        while len(layer) > 1:
            layer.remove(layer[-1])
    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    result = copies[0]
    result.name = name
    bones = {bone.name for bone in rig.data.bones}
    _merge_fingers(result, bones)
    for piece in pieces:
        bpy.data.objects.remove(piece)
    for polygon in result.data.polygons:
        polygon.use_smooth = True
    return result


def _merge_fingers(body: bpy.types.Object, bones: set[str]) -> None:
    names = {group.index: group.name for group in body.vertex_groups}
    hands = {side: body.vertex_groups.get(f"hand_{side}") or body.vertex_groups.new(name=f"hand_{side}") for side in "lr"}
    for vertex in body.data.vertices:
        for side in "lr":
            extra = sum(g.weight for g in vertex.groups if names[g.group].startswith(FINGERS) and names[g.group].endswith(f"_{side}"))
            if extra:
                hands[side].add([vertex.index], extra, "ADD")
    for group in list(body.vertex_groups):
        if group.name not in bones or group.name.startswith(FINGERS):
            body.vertex_groups.remove(group)


def settle(rig: bpy.types.Object, body: bpy.types.Object) -> None:
    """La pose actual pasa a ser la de reposo y se quitan los huesos de los dedos."""
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone in list(rig.data.edit_bones):
        if bone.name.startswith(FINGERS):
            rig.data.edit_bones.remove(bone)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    low = min(v.co.z for v in body.data.vertices)
    body.data.transform(Matrix.Translation((0, 0, -low)))
    rig.data.transform(Matrix.Translation((0, 0, -low)))
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig


def create(name: str) -> tuple[bpy.types.Object, bpy.types.Object]:
    person = PEOPLE[name]
    macro = TargetService.get_default_macro_info_dict() | {"gender": person.gender, "age": person.age, "weight": person.weight, "height": person.height, "muscle": person.muscle,
                                                            "race": dict(zip(("asian", "caucasian", "african"), person.races))}
    human = HumanService.create_human(macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(human, "game_engine")
    pieces = dress(person, human)
    relax(rig)
    body = bake(name, pieces, rig)
    settle(rig, body)
    rig.name = "Armature"
    return rig, body


def soles(body: bpy.types.Object) -> dict[str, np.ndarray]:
    """Puntos de la suela que siguen a cada pie, en reposo."""
    points = np.array([v.co for v in body.data.vertices])
    result = {}
    for side, sign in (("l", 1), ("r", -1)):
        near = points[(points[:, 2] < 0.035) & (points[:, 0] * sign > 0)]
        result[side] = near
    return result


def lowest(rig: bpy.types.Object, ground: dict[str, np.ndarray]) -> dict[str, tuple[float, float]]:
    """Altura mínima de cada suela y su posición adelante, según la pose."""
    result = {}
    for side, points in ground.items():
        ball = rig.pose.bones[f"ball_{side}"]
        split = ball.bone.head_local.y
        spots = []
        # El personaje mira hacia -Y: la puntera está por delante de la articulación.
        for bone, chosen in ((rig.pose.bones[f"foot_{side}"], points[points[:, 1] >= split]), (ball, points[points[:, 1] < split])):
            move = np.array(bone.matrix @ bone.bone.matrix_local.inverted())
            spots.append(chosen @ move[:3, :3].T + move[:3, 3])
        every = np.vstack(spots)
        k = int(np.argmin(every[:, 2]))
        result[side] = (float(every[k, 2]), float(np.array(rig.pose.bones[f"foot_{side}"].matrix)[1, 3]))
    return result


def animate(rig: bpy.types.Object, clip: str, ground: dict[str, np.ndarray], unit: float = 1.0) -> float:
    """Graba un ciclo y devuelve lo que avanza sin que patine el pie de apoyo. `unit` son unidades por metro."""
    frames = round(gait.SECONDS[clip] * gait.FPS)
    rig.animation_data_create()
    action = bpy.data.actions.new(clip)
    rig.animation_data.action = action
    pelvis = rig.pose.bones["pelvis"]
    rest = pelvis.bone.matrix_local.to_3x3().to_quaternion()
    steps, before = [], None
    for frame in range(frames + 1):
        phase = frame / frames
        for bone in rig.pose.bones:
            bone.rotation_mode, bone.location = "QUATERNION", (0, 0, 0)
            flex, side, twist = gait.pose(clip, phase).get(bone.name, (0.0, 0.0, 0.0))
            turn(bone, Euler((-np.radians(flex), np.radians(side), np.radians(twist))).to_quaternion())
        bpy.context.view_layer.update()
        feet = lowest(rig, ground)
        side = min(feet, key=lambda s: feet[s][0])
        # En la carrera hay un vuelo entre apoyos.
        lift = unit * 0.045 * max(0.0, np.sin(4 * np.pi * (phase - 0.36))) if clip == "Correr" else 0.0
        pelvis.location = rest.inverted() @ Vector((0, 0, lift - feet[side][0]))
        for bone in rig.pose.bones:
            bone.keyframe_insert("rotation_quaternion", frame=frame)
        pelvis.keyframe_insert("location", frame=frame)
        if before and before[0] == side and lift < 0.004 * unit:
            steps.append(feet[side][1] - before[1])
        before = (side, feet[side][1])
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, frames
    if clip == "Andar":
        # Dos pasos, cada uno la distancia entre tobillos al apoyar el talón.
        bpy.context.scene.frame_set(0)
        return 2.0 * abs(rig.pose.bones["foot_l"].matrix.translation.y - rig.pose.bones["foot_r"].matrix.translation.y)
    return float(np.median(steps)) * frames if steps and clip != "Esperar" else 0.0


def save_textures(body: bpy.types.Object) -> dict[str, str]:
    """Copia reducida de cada textura; devuelve la de cada material."""
    result = {}
    for material in body.data.materials:
        image = next(n.image for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
        name = f"T_{material.name}"
        target = OUT / f"{name}.png"
        if not target.exists():
            copy = image.copy()
            side = min(1024 if not material.name.startswith("Pelo") else 512, max(copy.size))
            fit = side / max(copy.size)
            copy.scale(max(4, round(copy.size[0] * fit)), max(4, round(copy.size[1] * fit)))
            copy.filepath_raw, copy.file_format = str(target), "PNG"
            copy.save()
        result[material.name] = name
    return result


def export(name: str) -> dict:
    scene.reset()
    rig, body = create(name)
    bpy.context.scene.render.fps = gait.FPS
    ground = {side: points * TO_CM for side, points in soles(body).items()}
    bpy.context.scene.unit_settings.scale_length = 1.0 / TO_CM
    for item in (rig, body):
        item.data.transform(Matrix.Scale(TO_CM, 4))
    strides = {}
    for clip in CLIPS:
        strides[clip] = animate(rig, clip, ground, TO_CM) / TO_CM
        bpy.ops.object.select_all(action="DESELECT")
        rig.select_set(True)
        body.select_set(clip == CLIPS[0])
        bpy.ops.export_scene.fbx(filepath=str(OUT / f"{'SKM' if clip == CLIPS[0] else 'A'}_{name}{'' if clip == CLIPS[0] else '_' + clip}.fbx"), use_selection=True, object_types={"MESH", "ARMATURE"}, use_mesh_modifiers=False,
                                 mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0, primary_bone_axis="Y", secondary_bone_axis="X")
    return {"triangles": sum(len(p.vertices) - 2 for p in body.data.polygons), "height": max(v.co.z for v in body.data.vertices) / TO_CM, "textures": save_textures(body), "stride": strides, "seconds": gait.SECONDS}


def review(name: str, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    scene.reset()
    scene.studio()
    scene.setup_render(32, (420, 720))
    rig, body = create(name)
    ground = soles(body)
    for clip, moments in (("Esperar", (0.0,)), ("Andar", (0.0, 0.25, 0.5)), ("Correr", (0.1, 0.6))):
        stride = animate(rig, clip, ground)
        print("PASO", name, clip, round(stride / gait.SECONDS[clip], 2), "m/s")
        for moment in moments:
            bpy.context.scene.frame_set(round(moment * bpy.context.scene.frame_end))
            eye = (2.6, -3.4, 1.4) if clip == "Esperar" else (4.2, -0.8, 1.1)
            scene.shoot(folder / f"{name}_{clip}{int(moment * 100)}.png", eye, (0, 0, 0.92), 62)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--review", type=Path)
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--only", nargs="*", default=list(PEOPLE))
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if options.review:
        for name in options.only:
            review(name, options.review)
    if options.export:
        OUT.mkdir(parents=True, exist_ok=True)
        known = json.loads((OUT / "gente.json").read_text(encoding="utf-8")) if (OUT / "gente.json").exists() else {}
        made = {name: export(name) for name in options.only}
        (OUT / "gente.json").write_text(json.dumps({k: v for k, v in (known | made).items() if k in PEOPLE}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
