import os
import random
import tempfile
import threading
import wave

import numpy as np

from config import SAMPLE_RATE

try:
    import winsound
except ImportError:
    winsound = None


def make_wav_bytes(samples):
    samples = np.clip(samples, -1.0, 1.0)
    samples = (samples * 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
        temp_name = temp_file.name

    with wave.open(temp_name, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(samples.tobytes())

    with open(temp_name, "rb") as audio_file:
        wav_bytes = audio_file.read()

    try:
        os.remove(temp_name)
    except OSError:
        pass

    return wav_bytes


def sound_ghost_wail(duration=2.4):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    freq = 190 + 170 * np.sin(np.pi * t / duration)
    vibrato = 1 + 0.08 * np.sin(2 * np.pi * 7 * t)
    phase = np.cumsum(2 * np.pi * freq * vibrato / SAMPLE_RATE)
    signal = np.sin(phase) * 0.45
    signal += np.sin(phase * 0.5) * 0.25
    signal += np.random.randn(len(t)) * 0.05
    env = np.sin(np.pi * t / duration)
    return make_wav_bytes((signal * env).astype(np.float32))


def sound_creaking_door(duration=2.3):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    freq = 55 + 28 * np.sin(2 * np.pi * 0.8 * t) + 12 * np.sin(2 * np.pi * 3.0 * t)
    phase = np.cumsum(2 * np.pi * freq / SAMPLE_RATE)
    base = np.sin(phase) * 0.55
    noise = np.random.randn(len(t)) * 0.35
    rough = np.convolve(noise, np.ones(9) / 9, mode="same")
    scrape = np.sign(np.sin(phase * 1.8)) * 0.18
    env = np.sin(np.pi * t / duration)
    return make_wav_bytes(((base + rough + scrape) * env).astype(np.float32))


def sound_jump_scare(duration=1.0):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    drop = 1200 * np.exp(-5 * t) + 70
    phase = np.cumsum(2 * np.pi * drop / SAMPLE_RATE)
    hit = np.sin(phase) * np.exp(-3.4 * t)
    noise = np.random.randn(len(t)) * np.exp(-7 * t)
    rumble = np.sin(2 * np.pi * 42 * t) * np.exp(-1.7 * t)
    return make_wav_bytes((0.55 * hit + 0.35 * noise + 0.45 * rumble).astype(np.float32))


def sound_whisper(duration=2.0):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    noise = np.random.randn(len(t))
    smoothed = np.convolve(noise, np.ones(5) / 5, mode="same")
    hiss = noise - smoothed
    mouth = 0.5 + 0.5 * np.sin(2 * np.pi * 5 * t)
    rumble = np.sin(2 * np.pi * 38 * t) * 0.2
    env = np.sin(np.pi * t / duration)
    return make_wav_bytes(((hiss * mouth * 0.22) + rumble).astype(np.float32) * env)


def sound_heartbeat(beats=4):
    beat_length = 0.58
    t = np.linspace(0, beat_length, int(SAMPLE_RATE * beat_length), endpoint=False)
    one = np.exp(-90 * (t - 0.07) ** 2) * np.sin(2 * np.pi * 54 * t)
    one += 0.75 * np.exp(-130 * (t - 0.23) ** 2) * np.sin(2 * np.pi * 48 * t)
    silence = np.zeros(int(SAMPLE_RATE * 0.16))
    full = np.concatenate([np.concatenate([one, silence]) for _ in range(beats)])
    return make_wav_bytes((full * 0.95).astype(np.float32))


def sound_ambient_drone(duration=4.0):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    freq = 42 + 8 * np.sin(2 * np.pi * 0.18 * t)
    phase = np.cumsum(2 * np.pi * freq / SAMPLE_RATE)
    signal = np.sin(phase) * 0.35
    signal += np.sin(phase * 2.03 + 1.2) * 0.18
    signal += np.random.randn(len(t)) * 0.045
    env = np.sin(np.pi * t / duration)
    return make_wav_bytes((signal * env).astype(np.float32))


def sound_key_pickup(duration=0.55):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    signal = np.sin(2 * np.pi * 850 * t) * np.exp(-5 * t)
    signal += np.sin(2 * np.pi * 1260 * t) * 0.45 * np.exp(-6 * t)
    return make_wav_bytes(signal.astype(np.float32))


def sound_victory(duration=2.0):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    signal = np.zeros(len(t))
    notes = [261, 329, 392, 523]
    note_len = duration / len(notes)
    for index, note in enumerate(notes):
        start = int(index * note_len * SAMPLE_RATE)
        end = min(int((index + 1) * note_len * SAMPLE_RATE), len(t))
        seg_t = t[start:end] - t[start]
        signal[start:end] += np.sin(2 * np.pi * note * seg_t) * np.exp(-3 * seg_t)
        signal[start:end] += 0.28 * np.sin(2 * np.pi * note * 2 * seg_t) * np.exp(-4 * seg_t)
    return make_wav_bytes((signal * 0.55).astype(np.float32))


def sound_light_crackle(duration=0.35):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    noise = np.random.randn(len(t))
    buzz = np.sin(2 * np.pi * 70 * t) * 0.25
    sparks = (np.random.random(len(t)) > 0.985).astype(float) * np.random.uniform(-1, 1, len(t))
    env = np.exp(-4 * t)
    return make_wav_bytes(((noise * 0.16 + buzz + sparks * 0.5) * env).astype(np.float32))


class SoundEngine:
    def __init__(self):
        self.enabled = True
        self.cache = {}

    def warm_up(self):
        for name, generator in [
            ("ambient", sound_ambient_drone),
            ("creak", sound_creaking_door),
            ("ghost", sound_ghost_wail),
            ("heart", sound_heartbeat),
            ("jump", sound_jump_scare),
            ("key", sound_key_pickup),
            ("crackle", sound_light_crackle),
            ("victory", sound_victory),
            ("whisper", sound_whisper),
        ]:
            self.get(name, generator)

    def get(self, name, generator):
        if name not in self.cache:
            self.cache[name] = generator()
        return self.cache[name]

    def play(self, name, generator):
        if not self.enabled or winsound is None:
            return

        wav_bytes = self.get(name, generator)

        def run_sound():
            try:
                winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)
            except RuntimeError:
                pass

        threading.Thread(target=run_sound, daemon=True).start()

    def ambient(self):
        self.play("ambient", sound_ambient_drone)

    def creak(self):
        self.play("creak", sound_creaking_door)

    def ghost(self):
        self.play("ghost", sound_ghost_wail)

    def heart(self):
        self.play("heart", sound_heartbeat)

    def jump(self):
        self.play("jump", sound_jump_scare)

    def key(self):
        self.play("key", sound_key_pickup)

    def crackle(self):
        self.play("crackle", sound_light_crackle)

    def victory(self):
        self.play("victory", sound_victory)

    def whisper(self):
        self.play("whisper", sound_whisper)
