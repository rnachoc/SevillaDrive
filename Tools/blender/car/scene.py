"""Utilidades de Blender: objetos, materiales, luces e imágenes."""

from collections.abc import Iterable, Sequence
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

SHARP_ANGLE = 0.7
# Escama de la pintura en metros y mechas de carbono por metro.
FLAKE = 0.0004
TOWS = 250.0


def reset() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_mesh(name: str, vertices: Iterable, faces: Iterable, material: bpy.types.Material | None = None, normals: Sequence | None = None) -> bpy.types.Object:
    """Crea un objeto; sin `normals`, orienta las caras hacia fuera y marca las aristas vivas."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, v)) for v in vertices], [], [tuple(map(int, f)) for f in faces])
    if material:
        mesh.materials.append(material)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if normals is not None:
        mesh.normals_split_custom_set_from_vertices([tuple(n) for n in normals])
    else:
        edit = bmesh.new()
        edit.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(edit, faces=edit.faces[:])
        edit.to_mesh(mesh)
        edit.free()
        mesh.set_sharp_from_angle(angle=SHARP_ANGLE)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def material(name: str, color: Sequence[float], roughness: float, metallic: float = 0.0, coat: float = 0.0, glow: float = 0.0, finish: str = "", two_sided: bool = True) -> bpy.types.Material:
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    result.use_backface_culling = not two_sided
    shader = result.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.03
    if glow:
        shader.inputs["Emission Color"].default_value = (*color, 1.0)
        shader.inputs["Emission Strength"].default_value = glow
    if finish:
        _finish(result.node_tree, shader, finish, color, roughness)
    return result


def _finish(tree: bpy.types.NodeTree, shader: bpy.types.Node, finish: str, color: Sequence[float], roughness: float) -> None:
    """Escamas metálicas, trenzado de carbono o grano, a partir de la posición en el objeto."""
    def math(operation: str, *values: object) -> bpy.types.NodeSocket:
        node = tree.nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, values):
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, socket)
            else:
                socket.default_value = value
        return node.outputs[0]

    place = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(place, split.inputs[0])
    x, y, z = split.outputs
    if finish == "trenzado":
        turn = math("FLOORED_MODULO", math("ADD", math("FLOOR", math("MULTIPLY", y, TOWS)), math("FLOOR", math("MULTIPLY", math("ADD", x, z), TOWS))), 4.0)
        amount = math("ADD", 0.45, math("MULTIPLY", math("LESS_THAN", turn, 2.0), 1.3))
    else:
        cells = tree.nodes.new("ShaderNodeVectorMath")
        cells.operation = "SNAP"
        tree.links.new(place, cells.inputs[0])
        cells.inputs[1].default_value = (FLAKE,) * 3
        noise = tree.nodes.new("ShaderNodeTexWhiteNoise")
        tree.links.new(cells.outputs[0], noise.inputs["Vector"])
        amount = math("ADD", 0.5, math("MULTIPLY", math("POWER", noise.outputs["Value"], 4.0), 2.5)) if finish == "metalizado" else math("ADD", 0.9, math("MULTIPLY", noise.outputs["Value"], 0.2))
    if finish == "grano":
        tree.links.new(math("MULTIPLY", amount, roughness), shader.inputs["Roughness"])
        return
    tint = tree.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    tint.inputs[0].default_value = color
    tree.links.new(amount, tint.inputs["Scale"])
    tree.links.new(tint.outputs[0], shader.inputs["Base Color"])


def glass(name: str, tint: Sequence[float], gloss: float = 0.0) -> bpy.types.Material:
    """Vidrio fino: deja pasar la luz teñida y refleja más de canto."""
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    nodes, links = result.node_tree.nodes, result.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    clear, shine, mix, edge = (nodes.new(kind) for kind in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeMixShader", "ShaderNodeFresnel"))
    clear.inputs["Color"].default_value = (*tint, 1.0)
    shine.inputs["Roughness"].default_value = gloss
    edge.inputs["IOR"].default_value = 1.5
    links.new(edge.outputs[0], mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(shine.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return result


def studio() -> None:
    """Plató sin esquinas y paneles de luz grandes, para que se lean los reflejos."""
    world = bpy.data.worlds.new("Estudio")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.22, 0.26, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    profile = [(0.02, 0.0), (5.0, 0.0), (10.0, 0.0), *((13.0 + 5.0 * np.sin(a), 5.0 - 5.0 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 16)), (18.0, 9.0)]
    turns = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    points = [(r * np.cos(a), r * np.sin(a), z) for r, z in profile for a in turns]
    faces = [(k * 96 + i, k * 96 + (i + 1) % 96, (k + 1) * 96 + (i + 1) % 96, (k + 1) * 96 + i) for k in range(len(profile) - 1) for i in range(96)]
    add_mesh("Suelo", points, faces, material("Suelo", (0.17, 0.17, 0.18), 0.45))
    for place, size, power in (((0, 0, 5.2), (7.0, 1.6), 620), ((0.5, 6.5, 2.6), (8, 1.3), 330), ((-0.5, -6.5, 2.6), (8, 1.3), 330),
                               ((8, 2.5, 2.6), (4.5, 1.4), 260), ((-8, -2.5, 2.6), (4.5, 1.4), 260), ((6, -6, 3.0), (2.0, 2.0), 120), ((-6, 6, 3.0), (2.0, 2.0), 120)):
        light = bpy.data.lights.new("Panel", "AREA")
        light.shape, light.size, light.size_y, light.energy = "RECTANGLE", size[0], size[1], power
        panel = bpy.data.objects.new("Panel", light)
        panel.location = place
        panel.rotation_euler = (Vector((0, 0, 0.6)) - Vector(place)).to_track_quat("-Z", "X" if abs(place[0]) > 3 else "Y").to_euler()
        panel.visible_camera = False
        bpy.context.collection.objects.link(panel)


def setup_render(samples: int, size: tuple[int, int]) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "OPTIX"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = "AgX"


def shoot(path: Path, eye: Sequence[float], target: Sequence[float], lens: float = 60.0) -> None:
    camera_data = bpy.data.cameras.new("Camara")
    camera_data.lens = lens
    camera = bpy.data.objects.new("Camara", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = eye
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)
