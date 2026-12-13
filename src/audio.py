import array, io, math, random, wave

DEFAULT_DRONES = ((73.42, False, 0.07), (110.0, True, 0.10), (146.83, True, 0.13))
DEFAULT_SCALE = (293.66, 349.23, 392.00, 440.00, 523.25, 587.33, 698.46)

def _triangle(phase):
    return 4.0 * abs(((phase / (2.0 * math.pi)) % 1.0) - 0.5) - 1.0

def _sawtooth(phase):
    return 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0

def synthesize_ambient_wav(duration_sec=28.8, sample_rate=22050, drones=DEFAULT_DRONES, lowpass_hz=520.0, scale=DEFAULT_SCALE, seed=142857, step_sec=1.8, pluck_chance=0.72, echo_delay=0.5, echo_gain=0.35, drum_interval=4):
    total_samples = int(duration_sec * sample_rate)
    buf = [0.0] * total_samples
    for freq, is_tri, lfo_hz in drones:
        lfo_rate, w = 2.0 * math.pi * max(1, round(lfo_hz * duration_sec)) / duration_sec, 2.0 * math.pi * freq
        for i in range(total_samples):
            t = i / sample_rate
            buf[i] += (_triangle(w * t) if is_tri else _sawtooth(w * t)) * (0.045 + 0.022 * math.sin(lfo_rate * t))
    dt = 1.0 / sample_rate
    alpha, prev = dt / ((1.0 / (2.0 * math.pi * lowpass_hz)) + dt), 0.0
    for i in range(total_samples):
        prev += alpha * (buf[i] - prev); buf[i] = prev
    rng, num_steps, delay_samples = random.Random(seed), int(duration_sec / step_sec), int(echo_delay * sample_rate)
    for step in range(num_steps):
        start_idx = int(step * step_sec * sample_rate)
        if rng.random() < pluck_chance:
            w = 2.0 * math.pi * rng.choice(scale) * (0.5 if rng.random() < 0.2 else 1.0)
            for j in range(int(2.2 * sample_rate)):
                t = j / sample_rate
                val = _triangle(w * t) * ((t / 0.02) if t < 0.02 else math.exp(-(t - 0.02) * 2.4)) * 0.11
                idx = (start_idx + j) % total_samples
                buf[idx] += val; buf[(idx + delay_samples) % total_samples] += val * echo_gain
        if step % drum_interval == 0:
            phase = 0.0
            for j in range(int(0.5 * sample_rate)):
                t = j / sample_rate
                phase += 2.0 * math.pi * (40.0 + 50.0 * math.exp(-t * 9.0)) / sample_rate
                buf[(start_idx + j) % total_samples] += math.sin(phase) * math.exp(-t * 7.5) * 0.20
    pcm = array.array("h", [int(max(-0.95, min(0.95, s)) * 32767) for s in buf])
    out = io.BytesIO()
    with wave.open(out, "wb") as wf: wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate); wf.writeframes(pcm.tobytes())
    return out.getvalue()

class MusicPlayer:
    def __init__(self, volume_pct=60, sample_rate=22050, duration_sec=28.8, buffer_size=1024, volume_divisor=125.0):
        self.muted, self.volume_pct, self.sample_rate, self.duration_sec, self.buffer_size, self.volume_divisor = False, volume_pct, sample_rate, duration_sec, buffer_size, volume_divisor
        self._sound, self._started, self._available = None, False, False

    def start(self):
        if self._started: return
        self._started = True
        try:
            import pygame
            if not pygame.mixer.get_init(): pygame.mixer.init(frequency=self.sample_rate, size=-16, channels=1, buffer=self.buffer_size)
            self._sound = pygame.mixer.Sound(file=io.BytesIO(synthesize_ambient_wav(duration_sec=self.duration_sec, sample_rate=self.sample_rate)))
            self._available = True; self._apply_volume(); self._sound.play(loops=-1)
        except Exception:
            self._available = False

    def _apply_volume(self):
        if self._sound is not None: self._sound.set_volume(0.0 if self.muted else max(0.0, min(1.0, self.volume_pct / self.volume_divisor)))

    def set_volume(self, volume_pct):
        self.volume_pct = max(0, min(100, int(volume_pct))); self._apply_volume()

    def toggle_mute(self):
        if not self._started: self.start()
        self.muted = not self.muted; self._apply_volume(); return self.muted

    def stop(self):
        if self._sound is not None:
            try: self._sound.stop()
            except Exception: pass