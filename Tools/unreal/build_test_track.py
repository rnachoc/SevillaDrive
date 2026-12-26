"""Crea los assets del coche y la pista de pruebas de la fase 1.

Uso: UnrealEditor-Cmd SevillaDrive.uproject -run=pythonscript -script=<este fichero>

Se puede repetir: reutiliza los assets que ya existen y reescribe su contenido.
Los valores de DA_SportsCar no se tocan, para no perder los ajustes hechos a mano.
"""

import math

import unreal

CARS = "/Game/Cars"
INPUT = "/Game/Input"
MATERIALS = "/Game/Materials"
MAP_PATH = "/Game/Maps/TestTrack"
TEMPLATE_INPUT = "/Game/VehicleTemplate/Input"
CAR_MESHES = "/Game/Cars/Meshes"

M = 100.0  # centímetros por metro
FLOOR_LENGTH_M = 8000.0
FLOOR_WIDTH_M = 1600.0
FLOOR_CENTER_X_M = 2500.0
LANE_LENGTH_M = 5200.0
LANE_HALF_WIDTH_M = 6.0
SLALOM_START_M = (200.0, 60.0)
SLALOM_CONES = 10
SLALOM_SPACING_M = 24.0
SKIDPAD_CENTER_M = (650.0, 60.0)
SKIDPAD_RADIUS_M = 30.0
BRAKE_LINE_M = 1000.0
CONE_SCALE = 0.7
CONE_MASS_KG = 3.0

assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
material_lib = unreal.MaterialEditingLibrary


def load(path: str) -> unreal.Object:
    asset = unreal.load_asset(path)
    if asset is None:
        raise RuntimeError(f"No se encuentra el asset {path}")
    return asset


def load_or_create(folder: str, name: str, asset_class: type, factory: unreal.Factory) -> unreal.Object:
    path = f"{folder}/{name}"
    if assets.does_asset_exist(path):
        return load(path)
    asset = tools.create_asset(name, folder, asset_class, factory)
    if asset is None:
        raise RuntimeError(f"No se pudo crear {path}")
    return asset


def save(asset: unreal.Object) -> None:
    if not assets.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"No se pudo guardar {asset.get_path_name()}")


def key(name: str) -> unreal.Key:
    result = unreal.Key()
    result.import_text(name)
    return result


# --- Controles ---------------------------------------------------------------

def build_input() -> tuple[dict[str, unreal.InputAction], list[unreal.InputMappingContext]]:
    actions = {}
    for name in ("IA_ShiftUp", "IA_ShiftDown", "IA_ToggleGearbox", "IA_ToggleTraction"):
        actions[name] = load_or_create(INPUT, name, unreal.InputAction, unreal.InputAction_Factory())
        save(actions[name])
    for name in ("IA_Steering", "IA_Throttle", "IA_Brake", "IA_Handbrake", "IA_LookAround", "IA_ToggleCamera", "IA_Reset"):
        actions[name] = load(f"{TEMPLATE_INPUT}/Actions/{name}")

    context = load_or_create(INPUT, "IMC_SportsCar", unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    context.unmap_all()
    bindings = {
        "IA_ShiftUp": ("E", "Gamepad_RightShoulder"),
        "IA_ShiftDown": ("Q", "Gamepad_LeftShoulder"),
        "IA_ToggleGearbox": ("G", "Gamepad_DPad_Up"),
        "IA_ToggleTraction": ("T", "Gamepad_DPad_Down"),
        "IA_Handbrake": ("Gamepad_FaceButton_Right",),
        "IA_ToggleCamera": ("C",),
        "IA_Reset": ("R",),
    }
    for action, keys in bindings.items():
        for key_name in keys:
            context.map_key(actions[action], key(key_name))
    save(context)
    return actions, [load(f"{TEMPLATE_INPUT}/IMC_Vehicle_Default"), context]


# --- Coche -------------------------------------------------------------------

def build_car(actions: dict[str, unreal.InputAction], contexts: list[unreal.InputMappingContext]) -> None:
    config_factory = unreal.DataAssetFactory()
    config_factory.set_editor_property("data_asset_class", unreal.SportsCarConfig)
    config = load_or_create(CARS, "DA_SportsCar", unreal.SportsCarConfig, config_factory)
    save(config)

    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.SportsCarPawn)
    blueprint = load_or_create(CARS, "BP_SportsCar", unreal.Blueprint, factory)
    defaults = unreal.get_default_object(blueprint.generated_class())

    mesh = defaults.get_editor_property("mesh")
    mesh.set_editor_property("skeletal_mesh_asset", load(f"{CAR_MESHES}/SKM_Car"))
    mesh.set_editor_property("anim_class", None)
    defaults.get_editor_property("vehicle_movement_component").set_editor_property("config", config)
    defaults.get_editor_property("body_mesh").set_editor_property("static_mesh", load(f"{CAR_MESHES}/SM_Car_Body"))
    for component in defaults.get_editor_property("panel_meshes"):
        component.set_editor_property("static_mesh", load(f"{CAR_MESHES}/SM_Car_{component.get_name().split('_')[-1]}"))
    for prop, name in (("wheel_meshes", "SM_Car_Wheel"), ("caliper_meshes", "SM_Car_Caliper")):
        for component in defaults.get_editor_property(prop):
            component.set_editor_property("static_mesh", load(f"{CAR_MESHES}/{name}"))

    defaults.set_editor_property("input_contexts", contexts)
    for prop, action in {
        "steering_action": "IA_Steering",
        "throttle_action": "IA_Throttle",
        "brake_action": "IA_Brake",
        "handbrake_action": "IA_Handbrake",
        "look_around_action": "IA_LookAround",
        "toggle_camera_action": "IA_ToggleCamera",
        "reset_action": "IA_Reset",
        "shift_up_action": "IA_ShiftUp",
        "shift_down_action": "IA_ShiftDown",
        "toggle_gearbox_action": "IA_ToggleGearbox",
        "toggle_traction_action": "IA_ToggleTraction",
    }.items():
        defaults.set_editor_property(prop, actions[action])

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    save(blueprint)


# --- Materiales --------------------------------------------------------------

def constant_material(name: str, color: tuple[float, float, float], roughness: float) -> unreal.Material:
    material = load_or_create(MATERIALS, name, unreal.Material, unreal.MaterialFactoryNew())
    material_lib.delete_all_material_expressions(material)
    base = material_lib.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
    material_lib.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = material_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property("r", roughness)
    material_lib.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    material_lib.recompile_material(material)
    save(material)
    return material


def asphalt_material(physical_material: unreal.PhysicalMaterial) -> unreal.Material:
    """Asfalto con losas de 10 m para notar la velocidad."""
    material = load_or_create(MATERIALS, "M_TestAsphalt", unreal.Material, unreal.MaterialFactoryNew())
    material_lib.delete_all_material_expressions(material)
    position = material_lib.create_material_expression(material, unreal.MaterialExpressionWorldPosition, -700, 0)
    pattern = material_lib.create_material_expression(material, unreal.MaterialExpressionCustom, -400, 0)
    pattern.set_editor_property("code", (
        "float2 m = P.xy / 100.0;\n"
        "float2 tile = frac(m / 10.0);\n"
        "float2 width = max(fwidth(m) / 10.0, 0.004);\n"
        "float2 edge = smoothstep(width * 2.0, width, min(tile, 1.0 - tile));\n"
        "float fade = saturate(1.0 - length(fwidth(m)) * 0.25);\n"
        "float check = frac((floor(m.x / 10.0) + floor(m.y / 10.0)) * 0.5) * 2.0;\n"
        "float shade = 0.055 + (check - 0.5) * 0.012 * fade;\n"
        "return lerp(shade, 0.13, max(edge.x, edge.y) * 0.6 * fade).xxx;"
    ))
    pattern.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom_input = unreal.CustomInput()
    custom_input.set_editor_property("input_name", "P")
    pattern.set_editor_property("inputs", [custom_input])
    if not material_lib.connect_material_expressions(position, "", pattern, "P"):
        raise RuntimeError("No se pudo conectar la posición al material del asfalto")
    material_lib.connect_material_property(pattern, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = material_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 300)
    rough.set_editor_property("r", 0.85)
    material_lib.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    material.set_editor_property("phys_material", physical_material)
    material_lib.recompile_material(material)
    save(material)
    return material


def build_materials() -> dict[str, unreal.Material]:
    physical = load_or_create(MATERIALS, "PM_Asphalt", unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
    physical.set_editor_property("friction", 1.0)
    physical.set_editor_property("restitution", 0.0)
    save(physical)
    return {
        "asphalt": asphalt_material(physical),
        "white": constant_material("M_PaintWhite", (0.8, 0.8, 0.8), 0.6),
        "yellow": constant_material("M_PaintYellow", (0.85, 0.55, 0.05), 0.6),
        "red": constant_material("M_PaintRed", (0.7, 0.05, 0.03), 0.6),
    }


# --- Pista -------------------------------------------------------------------

class Track:
    def __init__(self, materials: dict[str, unreal.Material]) -> None:
        self.materials = materials
        self.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.cube = load("/Engine/BasicShapes/Cube")
        self.plane = load("/Engine/BasicShapes/Plane")
        self.cone = load("/Game/VehicleTemplate/Meshes/SM_Cone")

    def clear(self) -> None:
        for actor in self.actors.get_all_level_actors():
            self.actors.destroy_actor(actor)

    def spawn(self, actor_class: type, x: float = 0.0, y: float = 0.0, z: float = 0.0,
              yaw: float = 0.0, pitch: float = 0.0, label: str = "") -> unreal.Actor:
        actor = self.actors.spawn_actor_from_class(
            actor_class, unreal.Vector(x * M, y * M, z * M), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        if actor is None:
            raise RuntimeError(f"No se pudo crear {actor_class}")
        if label:
            actor.set_actor_label(label)
        return actor

    def paint(self, x: float, y: float, length: float, width: float, color: str = "white", yaw: float = 0.0) -> None:
        actor = self.spawn(unreal.StaticMeshActor, x, y, 0.01, yaw, label="Marca")
        actor.set_actor_scale3d(unreal.Vector(length, width, 1.0))
        component = actor.static_mesh_component
        component.set_static_mesh(self.plane)
        component.set_material(0, self.materials[color])
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_editor_property("cast_shadow", False)

    def text(self, x: float, y: float, value: str, size_m: float = 3.0) -> None:
        # Tumbado en el suelo y legible para quien conduce hacia +X.
        actor = self.spawn(unreal.TextRenderActor, x, y, 0.03, label=f"Texto {value}")
        actor.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=90.0, yaw=180.0), False)
        component = actor.text_render
        component.set_text(value)
        component.set_world_size(size_m * M)
        component.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
        component.set_text_render_color(unreal.Color(r=230, g=230, b=230, a=255))

    def add_cone(self, x: float, y: float) -> None:
        actor = self.spawn(unreal.StaticMeshActor, x, y, 0.02, label="Cono")
        actor.set_actor_scale3d(unreal.Vector(CONE_SCALE, CONE_SCALE, CONE_SCALE))
        component = actor.static_mesh_component
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.set_static_mesh(self.cone)
        component.set_collision_profile_name("PhysicsActor")
        component.set_simulate_physics(True)
        component.set_mass_override_in_kg("None", CONE_MASS_KG, True)

    def floor(self) -> None:
        actor = self.spawn(unreal.StaticMeshActor, FLOOR_CENTER_X_M, 0.0, -0.5, label="Suelo")
        actor.set_actor_scale3d(unreal.Vector(FLOOR_LENGTH_M, FLOOR_WIDTH_M, 1.0))
        actor.static_mesh_component.set_static_mesh(self.cube)
        actor.static_mesh_component.set_material(0, self.materials["asphalt"])
        actor.static_mesh_component.set_editor_property("cast_shadow", False)

    def acceleration_lane(self) -> None:
        for side in (-LANE_HALF_WIDTH_M, LANE_HALF_WIDTH_M):
            self.paint(LANE_LENGTH_M / 2.0, side, LANE_LENGTH_M, 0.2)
        self.paint(3.0, 0.0, 0.5, 2.0 * LANE_HALF_WIDTH_M)
        self.text(-6.0, -9.5, "SALIDA")
        for distance in range(100, int(LANE_LENGTH_M), 100):
            self.paint(distance, -LANE_HALF_WIDTH_M - 1.5, 0.4, 2.0)
            self.paint(distance, LANE_HALF_WIDTH_M + 1.5, 0.4, 2.0)
            if distance % 500 == 0 or distance <= 400:
                self.text(distance, -LANE_HALF_WIDTH_M - 6.0, f"{distance} m")

    def braking_zone(self) -> None:
        self.paint(BRAKE_LINE_M, 0.0, 0.8, 2.0 * LANE_HALF_WIDTH_M, "red")
        self.text(BRAKE_LINE_M - 12.0, 12.0, "FRENADA")
        for distance in range(10, 101, 10):
            self.paint(BRAKE_LINE_M + distance, 0.0, 0.25, 2.0 * LANE_HALF_WIDTH_M, "yellow" if distance % 50 else "red")
            if distance % 20 == 0:
                self.text(BRAKE_LINE_M + distance, LANE_HALF_WIDTH_M + 5.0, f"{distance} m", 1.8)

    def slalom(self) -> None:
        x, y = SLALOM_START_M
        self.text(x - 25.0, y - 8.0, "ESLALON")
        for index in range(SLALOM_CONES):
            self.add_cone(x + index * SLALOM_SPACING_M, y)

    def skidpad(self) -> None:
        x, y = SKIDPAD_CENTER_M
        self.text(x, y, "CIRCULO")
        segments = 72
        for radius, color in ((SKIDPAD_RADIUS_M, "white"), (SKIDPAD_RADIUS_M + 8.0, "yellow")):
            length = 2.0 * math.pi * radius / segments
            for index in range(segments):
                angle = 2.0 * math.pi * index / segments
                self.paint(x + radius * math.cos(angle), y + radius * math.sin(angle), length, 0.2, color, math.degrees(angle) + 90.0)
        for index in range(12):
            angle = 2.0 * math.pi * index / 12
            self.add_cone(x + (SKIDPAD_RADIUS_M - 1.5) * math.cos(angle), y + (SKIDPAD_RADIUS_M - 1.5) * math.sin(angle))

    def lighting(self) -> None:
        sun = self.spawn(unreal.DirectionalLight, z=50.0, yaw=-125.0, pitch=-42.0, label="Sol")
        sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        sun.light_component.set_editor_property("intensity", 8.0)
        sun.light_component.set_editor_property("atmosphere_sun_light", True)
        self.spawn(unreal.SkyAtmosphere, label="Atmosfera")
        sky = self.spawn(unreal.SkyLight, z=10.0, label="Cielo")
        sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        sky.light_component.set_editor_property("real_time_capture", True)
        fog = self.spawn(unreal.ExponentialHeightFog, label="Bruma")
        fog.component.set_editor_property("fog_density", 0.004)


def build_map(materials: dict[str, unreal.Material]) -> None:
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    exists = assets.does_asset_exist(MAP_PATH)
    if not (levels.load_level(MAP_PATH) if exists else levels.new_level(MAP_PATH)):
        raise RuntimeError(f"No se pudo abrir {MAP_PATH}")
    track = Track(materials)
    track.clear()
    track.floor()
    track.acceleration_lane()
    track.braking_zone()
    track.slalom()
    track.skidpad()
    track.lighting()
    track.spawn(unreal.PlayerStart, 0.0, 0.0, 1.0, label="Salida")
    if not levels.save_current_level():
        raise RuntimeError("No se pudo guardar el mapa")


def main() -> None:
    actions, contexts = build_input()
    build_car(actions, contexts)
    build_map(build_materials())
    unreal.log("Pista y coche generados")


if __name__ == "__main__":
    main()
