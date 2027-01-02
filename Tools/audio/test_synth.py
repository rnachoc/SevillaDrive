import numpy as np
import pytest

import synth


@pytest.fixture(scope="module")
def sounds() -> dict[str, np.ndarray]:
    return synth.sounds()


def test_nothing_clips(sounds: dict[str, np.ndarray]) -> None:
    for name, signal in sounds.items():
        assert 0.3 < np.abs(signal).max() <= 0.81, name


def test_loops_join_without_a_click(sounds: dict[str, np.ndarray]) -> None:
    for name, signal in sounds.items():
        if name == "Claxon":
            continue
        steps = np.abs(np.diff(signal, axis=0))
        assert np.abs(signal[0] - signal[-1]).max() <= np.quantile(steps, 0.999) * 1.2, name


@pytest.mark.parametrize("rpm", synth.ENGINE_RPM)
def test_engine_loudest_tone_follows_the_revs(sounds: dict[str, np.ndarray], rpm: int) -> None:
    signal = sounds[f"Motor{rpm}"]
    spectrum = np.abs(np.fft.rfft(signal))
    loudest = np.fft.rfftfreq(len(signal), 1.0 / synth.RATE)[spectrum.argmax()]
    half_firing = rpm / 120.0 * synth.CYLINDERS / 2
    assert loudest / half_firing == pytest.approx(round(loudest / half_firing), abs=0.03)


def test_same_sound_every_time() -> None:
    np.testing.assert_array_equal(synth.engine(2000), synth.engine(2000))
