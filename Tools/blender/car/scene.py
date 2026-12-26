"""Utilidades de Blender: objetos, materiales, luces e imágenes."""

from collections.abc import Iterable, Sequence
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SHARP_ANGLE = 0.7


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


def material(name: str, color: Sequence[float], roughness: float, metallic: float = 0.0, coat: float = 0.0, glow: float = 0.0) -> bpy.types.Material:
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.03
    if glow:
        shader.inputs["Emission Color"].default_value = (*color, 1.0)
        shader.inputs["Emission Strength"].default_value = glow
    return result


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
    """Suelo gris y paneles de luz para que se lean los reflejos."""
    world = bpy.data.worlds.new("Estudio")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.23, 0.28, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.30
    floor = add_mesh("Suelo", [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [(0, 1, 2, 3)], material("Suelo", (0.16, 0.16, 0.17), 0.55))
    floor["estudio"] = True
    for place, size, power in (((0, 0, 5.0), (6.5, 1.3), 520), ((1, 6, 2.6), (7, 1.2), 260), ((-1, -6, 2.6), (7, 1.2), 260),
                               ((7, 1.5, 2.4), (3.5, 1.2), 200), ((-7, -1.5, 2.4), (3.5, 1.2), 200)):
        light = bpy.data.lights.new("Panel", "AREA")
        light.shape, light.size, light.size_y, light.energy = "RECTANGLE", size[0], size[1], power
        panel = bpy.data.objects.new("Panel", light)
        panel.location = place
        panel.rotation_euler = (Vector((0, 0, 0.6)) - Vector(place)).to_track_quat("-Z", "X" if abs(place[0]) > 3 else "Y").to_euler()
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
