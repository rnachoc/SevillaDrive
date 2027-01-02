"""Importa los sonidos que calcula Tools/audio/synth.py y entrega los de la ciudad al tráfico."""

import os

import unreal

from build_test_track import save, tools

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "audio"))
AUDIO = "/Game/Audio"
ONE_SHOT = {"Claxon"}


def import_sound(name: str) -> unreal.SoundWave:
    task = unreal.AssetImportTask()
    for prop, value in {"filename": os.path.join(SOURCE, f"{name}.wav"), "destination_path": AUDIO, "destination_name": name, "automated": True, "replace_existing": True, "save": False}.items():
        task.set_editor_property(prop, value)
    tools.import_asset_tasks([task])
    sound = unreal.load_asset(f"{AUDIO}/{name}")
    if not isinstance(sound, unreal.SoundWave):
        raise RuntimeError(f"No se pudo importar el sonido {name}")
    sound.set_editor_property("looping", name not in ONE_SHOT)
    # Un bucle a volumen cero tiene que seguir andando para poder volver a subirlo.
    sound.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
    save(sound)
    return sound


def place_sounds(traffic: unreal.Actor) -> None:
    files = [name[:-4] for name in sorted(os.listdir(SOURCE)) if name.endswith(".wav")] if os.path.isdir(SOURCE) else []
    if not files:
        unreal.log_warning("Sin sonidos: falta Art/audio (python Tools/audio/synth.py).")
        return
    sounds = {name: import_sound(name) for name in files}
    unreal.SevillaTrafficBuilder.set_city_sounds(traffic, sounds["Ciudad"], sounds["Trafico"], sounds["Claxon"])
