"""Sonidos propios del juego, calculados desde cero: ni grabaciones ni bibliotecas externas.

Cada bucle se construye periódico (armónicos enteros y ruido filtrado en frecuencia), así que empalma sin chasquido.

python Tools/audio/synth.py  ->  Art/audio/*.wav
"""

import sys
import wave
from pathlib import Path

import numpy as np

RATE = 44100
OUT = Path(__file__).resolve().parents[2] / "Art" / "audio"
ENGINE_RPM = (900, 2000, 3500, 5000, 6500)
# Dos vueltas de cigüeñal por ciclo y ocho cilindros.
CYLINDERS = 8


def band_noise(length: int, low: float, high: float, seed: int, soft: float = 0.25) -> np.ndarray:
    """Ruido periódico entre dos frecuencias, con los bordes suaves."""
    frequencies = np.fft.rfftfreq(length, 1.0 / RATE)
    spectrum = np.fft.rfft(np.random.default_rng(seed).standard_normal(length))
    gain = 0.25 * (1 + np.tanh((frequencies - low) / (low * soft + 1))) * (1 - np.tanh((frequencies - high) / (high * soft + 1)))
    result = np.fft.irfft(spectrum * gain, length)
    return result / np.abs(result).max()


def peak(signal: np.ndarray, level: float) -> np.ndarray:
    signal = signal - signal.mean(axis=0)
    return signal * level / np.abs(signal).max()


def engine(rpm: int, cylinders: int = CYLINDERS, seed: int = 1) -> np.ndarray:
    """Motor a un régimen fijo. El bucle dura un número entero de ciclos, cerca de dos segundos."""
    cycle = 120.0 / rpm
    cycles = max(round(2.0 / cycle), 1)
    length = round(cycles * cycle * RATE)
    # Fase del ciclo del motor, de 0 a `cycles`.
    phase = np.arange(length) * cycles / length
    random = np.random.default_rng(seed + cylinders)
    result = np.zeros(length)
    # Cada armónico del ciclo; pesan los del encendido y sus mitades, que dan el gorgoteo.
    for order in range(1, 13 * cylinders):
        firing = 1.0 if order % cylinders == 0 else 0.55 if order % (cylinders // 2) == 0 else 0.16
        frequency = order / cycle
        # El escape resuena en torno a los 180 y 600 Hz y apaga los agudos.
        colour = 1.0 / (1 + ((frequency - 180) / 220) ** 2) + 0.5 / (1 + ((frequency - 600) / 320) ** 2) + 0.08
        roll = 1.0 / (1 + (frequency / (700 + rpm * 0.45)) ** 2)
        result += firing * colour * roll * random.uniform(0.6, 1.0) * np.sin(2 * np.pi * order * phase + random.uniform(0, 2 * np.pi))
    pulses = (0.5 + 0.5 * np.cos(2 * np.pi * cylinders * phase)) ** 3
    result = peak(result, 1.0) + band_noise(length, 250, 900 + rpm * 0.6, seed) * pulses * (0.25 + rpm / 20000)
    return peak(result, 0.75)


def tyre_roll() -> np.ndarray:
    length = 3 * RATE
    return peak(band_noise(length, 70, 700, 11) + 0.35 * band_noise(length, 900, 2600, 12), 0.6)


def skid() -> np.ndarray:
    """Chirrido: dos tonos que tiemblan sobre ruido estrecho."""
    length = 2 * RATE
    time = np.arange(length) / RATE
    wobble = 7.0 * np.sin(2 * np.pi * 3.0 * time) + 3.0 * np.sin(2 * np.pi * 11.0 * time)
    tones = np.sin(2 * np.pi * 930 * time + wobble) + 0.6 * np.sin(2 * np.pi * 1410 * time + 1.5 * wobble)
    return peak(0.5 * tones + band_noise(length, 750, 1600, 13), 0.6)


def wind() -> np.ndarray:
    length = 4 * RATE
    gust = 1.0 + 0.25 * np.sin(2 * np.pi * np.arange(length) / length * 3)
    return peak(band_noise(length, 40, 450, 21) * gust, 0.6)


def traffic() -> np.ndarray:
    """Un coche cualquiera oído desde fuera: cuatro cilindros tapados y rodadura."""
    motor = engine(1800, cylinders=4, seed=31)
    return peak(0.7 * motor + 0.6 * band_noise(len(motor), 90, 900, 32), 0.6)


def horn() -> np.ndarray:
    length = round(0.75 * RATE)
    time = np.arange(length) / RATE
    tone = sum(np.sin(2 * np.pi * f * n * time) / n for f in (420.0, 505.0) for n in range(1, 8))
    envelope = np.clip(np.minimum(time / 0.02, (time[-1] - time) / 0.08), 0.0, 1.0)
    return peak(tone * envelope, 0.8)


def chirp(length: int, start: float, seconds: float, low: float, high: float) -> np.ndarray:
    """Un grito corto de pájaro colocado en `start`."""
    result = np.zeros(length)
    first, count = round(start * RATE), round(seconds * RATE)
    time = np.arange(count) / RATE
    frequency = np.linspace(high, low, count) + 250 * np.sin(2 * np.pi * 38 * time)
    result[first : first + count] = np.sin(2 * np.pi * np.cumsum(frequency) / RATE) * np.sin(np.pi * time / seconds) ** 2
    return result


def city() -> np.ndarray:
    """Fondo en estéreo: rumor lejano y vencejos al atardecer."""
    seconds = 24
    length = seconds * RATE
    random = np.random.default_rng(41)
    channels = []
    for side in (0, 1):
        swell = 1.0 + 0.2 * np.sin(2 * np.pi * (np.arange(length) / length * 2 + side * 0.25))
        channels.append((band_noise(length, 50, 320, 42 + side) + 0.12 * band_noise(length, 500, 1800, 44 + side)) * swell)
    result = np.stack(channels, axis=1)
    for _ in range(14):
        start, pan = random.uniform(0.0, seconds - 1.5), random.uniform(0.15, 0.85)
        for call in range(random.integers(2, 6)):
            voice = chirp(length, start + call * random.uniform(0.12, 0.22), random.uniform(0.06, 0.12), random.uniform(3800, 4600), random.uniform(5200, 6400))
            result += np.outer(voice * random.uniform(0.05, 0.16), (1 - pan, pan))
    return peak(result, 0.5)


def sounds() -> dict[str, np.ndarray]:
    return {**{f"Motor{rpm}": engine(rpm) for rpm in ENGINE_RPM}, "Rodadura": tyre_roll(), "Derrape": skid(), "Viento": wind(), "Trafico": traffic(), "Claxon": horn(), "Ciudad": city()}


def write(path: Path, signal: np.ndarray) -> None:
    samples = np.round(np.clip(signal, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1 if samples.ndim == 1 else samples.shape[1])
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    out.mkdir(parents=True, exist_ok=True)
    for name, signal in sounds().items():
        write(out / f"{name}.wav", signal)
        print(name, f"{len(signal) / RATE:.2f} s")


if __name__ == "__main__":
    main()
