"""Pure-Python procedural medieval ambient music synthesizer for Pygame."""

from __future__ import annotations

import array
import io
import math
import random
import wave
from typing import Optional


def _triangle(phase: float) -> float:
    """Triangle wave in [-1, 1] for phase in radians."""
    p = (phase / (2.0 * math.pi)) % 1.0
    return 4.0 * abs(p - 0.5) - 1.0


def _sawtooth(phase: float) -> float:
    """Soft sawtooth wave in [-1, 1] for phase in radians."""
    p = (phase / (2.0 * math.pi)) % 1.0
    return 2.0 * p - 1.0


def synthesize_ambient_wav(duration_sec: float = 28.8, sample_rate: int = 22050) -> bytes:
    """Synthesize a seamless looping medieval drone + plucked harp + war drum WAV."""
    total_samples = int(duration_sec * sample_rate)
    buf = [0.0] * total_samples

    # 1. Warm D2 / A2 / D3 drone with gentle LFO breathing
    drones = [(73.42, False, 0.07), (110.0, True, 0.10), (146.83, True, 0.13)]
    for freq, is_tri, lfo_hz in drones:
        # Snap LFO to integer cycles over duration for seamless loop
        lfo_cycles = max(1, round(lfo_hz * duration_sec))
        lfo_rate = 2.0 * math.pi * lfo_cycles / duration_sec
        w = 2.0 * math.pi * freq
        for i in range(total_samples):
            t = i / sample_rate
            amp = 0.045 + 0.022 * math.sin(lfo_rate * t)
            sig = _triangle(w * t) if is_tri else _sawtooth(w * t)
            buf[i] += sig * amp

    # Simple 1-pole lowpass filter on drone (~520 Hz)
    rc = 1.0 / (2.0 * math.pi * 520.0)
    dt = 1.0 / sample_rate
    alpha = dt / (rc + dt)
    prev = 0.0
    for i in range(total_samples):
        prev += alpha * (buf[i] - prev)
        buf[i] = prev

    # 2. Periodic D-minor scale triangle plucks + subtle delay echo + 4-beat low drum
    scale = [293.66, 349.23, 392.00, 440.00, 523.25, 587.33, 698.46]
    rng = random.Random(142857)
    step_sec = 1.8
    num_steps = int(duration_sec / step_sec)
    delay_samples = int(0.5 * sample_rate)

    for step in range(num_steps):
        start_idx = int(step * step_sec * sample_rate)

        # Harp pluck (~72% chance)
        if rng.random() < 0.72:
            freq = rng.choice(scale) * (0.5 if rng.random() < 0.2 else 1.0)
            pluck_len = int(2.2 * sample_rate)
            w = 2.0 * math.pi * freq
            for j in range(pluck_len):
                t = j / sample_rate
                env = (t / 0.02) if t < 0.02 else math.exp(-(t - 0.02) * 2.4)
                val = _triangle(w * t) * env * 0.11
                idx = (start_idx + j) % total_samples
                buf[idx] += val
                # Soft echo tap
                echo_idx = (idx + delay_samples) % total_samples
                buf[echo_idx] += val * 0.35

        # Deep war drum every 4th step
        if step % 4 == 0:
            drum_len = int(0.5 * sample_rate)
            phase = 0.0
            for j in range(drum_len):
                t = j / sample_rate
                f_inst = 40.0 + 50.0 * math.exp(-t * 9.0)
                phase += 2.0 * math.pi * f_inst / sample_rate
                env = math.exp(-t * 7.5)
                idx = (start_idx + j) % total_samples
                buf[idx] += math.sin(phase) * env * 0.20

    # Normalize softly and pack as 16-bit signed PCM mono WAV
    pcm = array.array("h", [0] * total_samples)
    for i, sample in enumerate(buf):
        clamped = max(-0.95, min(0.95, sample))
        pcm[i] = int(clamped * 32767)

    out = io.BytesIO()
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    return out.getvalue()


class AmbientMusicPlayer:
    """Manages procedural looping background music via pygame.mixer."""

    def __init__(self, volume_pct: int = 60) -> None:
        self.muted = False
        self.volume_pct = volume_pct
        self._sound = None
        self._started = False
        self._available = False

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        try:
            import pygame

            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=1024)
            wav_bytes = synthesize_ambient_wav()
            self._sound = pygame.mixer.Sound(file=io.BytesIO(wav_bytes))
            self._available = True
            self._apply_volume()
            self._sound.play(loops=-1)
        except Exception:
            self._available = False

    def _apply_volume(self) -> None:
        if self._sound is not None:
            vol = 0.0 if self.muted else max(0.0, min(1.0, self.volume_pct / 125.0))
            self._sound.set_volume(vol)

    def set_volume(self, volume_pct: int) -> None:
        self.volume_pct = max(0, min(100, int(volume_pct)))
        self._apply_volume()

    def toggle_mute(self) -> bool:
        if not self._started:
            self.start()
        self.muted = not self.muted
        self._apply_volume()
        return self.muted

    def stop(self) -> None:
        if self._sound is not None:
            try:
                self._sound.stop()
            except Exception:
                pass
