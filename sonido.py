import io
import math
import os
import random
import struct
import tempfile
import wave
import pygame

try:
    import numpy as np
except Exception:
    np = None


class ProceduralAudio:
    def __init__(self, sample_rate=22050):
        self.sample_rate = sample_rate
        self.muted = False
        self.sounds = {}
        self.music_tracks = {}
        self.music_channel = None
        self.music_mode = None  # None | "search" | "practice" | "boss_p1" | "boss_p2"
        self.music_volume = 0.50
        self.music_paused_by_user = False
        self.ready = False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(
                    frequency=sample_rate, size=-16, channels=2, buffer=512
                )
                pygame.mixer.init(
                    frequency=sample_rate, size=-16, channels=2, buffer=512
                )
            init_info = pygame.mixer.get_init()
            if init_info:
                self.sample_rate = init_info[0]
            pygame.mixer.set_num_channels(32)
            pygame.mixer.set_reserved(1)
            self.music_channel = pygame.mixer.Channel(0)
            self.ready = True
        except Exception as exc:
            print(f"[AUDIO] No se pudo inicializar pygame.mixer: {exc}")
            self.ready = False
            return

        self._build_sounds()
        self._build_music_tracks()

    def _build_sounds(self):
        self.sounds["throw"] = self._make_sound(
            self._gen_sweep(340, 140, 0.11, "triangle", volume=0.35)
        )
        self.sounds["crate_hit"] = self._make_sound(
            self._gen_noise_burst(0.08, 900, volume=0.32)
        )
        self.sounds["crate_break"] = self._make_sound(
            self._gen_combo(
                [
                    self._gen_noise_burst(0.22, 650, volume=0.5),
                    self._gen_sweep(180, 55, 0.24, "square", volume=0.25),
                ]
            )
        )
        self.sounds["enemy_hit"] = self._make_sound(
            self._gen_sweep(520, 260, 0.08, "square", volume=0.25)
        )
        self.sounds["enemy_shot"] = self._make_sound(
            self._gen_sweep(640, 240, 0.09, "sawtooth", volume=0.22)
        )
        self.sounds["guard_defeat"] = self._make_sound(
            self._gen_sweep(300, 75, 0.25, "sawtooth", volume=0.35)
        )
        self.sounds["miner_defeat"] = self._make_sound(
            self._gen_sweep(420, 110, 0.22, "triangle", volume=0.35)
        )
        self.sounds["player_hurt"] = self._make_sound(
            self._gen_combo(
                [
                    self._gen_sweep(210, 70, 0.22, "sawtooth", volume=0.42),
                    self._gen_noise_burst(0.14, 500, volume=0.25),
                ]
            )
        )
        self.sounds["lava"] = self._make_sound(
            self._gen_combo(
                [
                    self._gen_noise_burst(0.26, 420, volume=0.45),
                    self._gen_sweep(150, 48, 0.26, "sawtooth", volume=0.32),
                ]
            )
        )
        self.sounds["phone_pickup"] = self._make_sound(
            self._gen_arpeggio([523.25, 659.25, 783.99, 1046.5], 0.07, volume=0.32)
        )
        self.sounds["boss_appear"] = self._make_sound(
            self._gen_combo(
                [
                    self._gen_sweep(75, 290, 0.45, "sawtooth", volume=0.42),
                    self._gen_sweep(180, 52, 0.65, "triangle", volume=0.50),
                    self._gen_noise_burst(0.35, 480, volume=0.28),
                ]
            )
        )
        self.sounds["boss_star"] = self._make_sound(
            self._gen_combo(
                [
                    self._gen_sweep(260, 980, 0.38, "sawtooth", volume=0.35),
                    self._gen_noise_burst(0.45, 1400, volume=0.28),
                ]
            )
        )
        self.sounds["boss_jump"] = self._make_sound(
            self._gen_sweep(130, 420, 0.28, "triangle", volume=0.42)
        )
        self.sounds["boss_slam"] = self._make_sound(
            self._gen_combo(
                [
                    self._gen_sweep(140, 36, 0.42, "sawtooth", volume=0.55),
                    self._gen_noise_burst(0.35, 320, volume=0.5),
                ]
            )
        )
        self.sounds["boss_defeat"] = self._make_sound(
            self._gen_arpeggio([392.0, 349.23, 311.13, 261.63, 196.0], 0.12, volume=0.38)
        )
        self.sounds["wave_spawn"] = self._make_sound(
            self._gen_arpeggio([261.63, 329.63, 392.0], 0.08, volume=0.28)
        )
        self.sounds["victory"] = self._make_sound(
            self._gen_arpeggio(
                [523.25, 659.25, 783.99, 1046.5, 1318.5], 0.11, volume=0.36
            )
        )
        self.sounds["defeat"] = self._make_sound(
            self._gen_arpeggio([329.63, 293.66, 246.94, 196.0], 0.14, volume=0.35)
        )
        self.sounds["ui_click"] = self._make_sound(
            self._gen_sweep(760, 980, 0.045, "sine", volume=0.22)
        )
        self.sounds["pause_toggle"] = self._make_sound(
            self._gen_arpeggio([440.0, 587.33], 0.05, volume=0.22)
        )

    def _build_music_tracks(self):
        if not self.ready:
            return
        self.music_tracks["search"] = self._make_sound(self._gen_search_loop())
        self.music_tracks["practice"] = self._make_sound(self._gen_practice_loop())
        self.music_tracks["boss_p1"] = self._make_sound(
            self._gen_boss_loop(phase_two=False)
        )
        self.music_tracks["boss_p2"] = self._make_sound(
            self._gen_boss_loop(phase_two=True)
        )
        missing = [k for k, v in self.music_tracks.items() if v is None]
        if missing:
            print(f"[AUDIO] Pistas de música no cargadas: {', '.join(missing)}")

    def _normalize_loop(self, samples, target_peak=0.72):
        if np is None:
            peak = max((abs(float(x)) for x in samples), default=0.0)
            if peak <= 1e-6:
                return samples
            scale = target_peak / peak
            return [max(-0.85, min(0.85, float(x) * scale)) for x in samples]

        arr = np.asarray(samples, dtype=np.float64)
        peak = float(np.max(np.abs(arr))) if arr.size else 0.0
        if peak > 1e-6:
            arr = arr * (target_peak / peak)
        return np.clip(arr, -0.85, 0.85).tolist()

    def _gen_practice_loop(self):
        sr = self.sample_rate
        bpm = 138.0
        beat_dur = 60.0 / bpm
        steps_per_beat = 4
        step_dur = beat_dur / steps_per_beat
        total_steps = 32
        n_samples = int(sr * step_dur * total_steps)

        if np is not None:
            out = np.zeros(n_samples, dtype=np.float64)
            step_len = int(sr * step_dur)
            bass_seq = [65.41, 65.41, 77.78, 73.42, 61.74, 61.74, 82.41, 73.42]
            arp_seq = [261.63, 311.13, 369.99, 311.13, 392.0, 369.99, 311.13, 246.94]

            for s in range(total_steps):
                i0 = s * step_len
                i1 = min(n_samples, (s + 1) * step_len)
                if i1 <= i0:
                    continue
                seg_t = np.arange(i1 - i0, dtype=np.float64) / sr

                b_freq = bass_seq[(s // 4) % len(bass_seq)]
                b_env = np.exp(-seg_t * 14.0)
                b_phase = (b_freq * seg_t) % 1.0
                bass = np.where(b_phase < 0.45, 1.0, -1.0) * b_env * 0.16

                a_freq = arp_seq[s % len(arp_seq)]
                a_env = np.exp(-seg_t * 18.0)
                arp = np.sin(2.0 * np.pi * a_freq * seg_t) * a_env * 0.10

                kick = 0.0
                if s % 4 == 0:
                    k_freq = 120.0 * np.exp(-seg_t * 26.0) + 45.0
                    kick = (
                        np.sin(2.0 * np.pi * np.cumsum(k_freq) / sr)
                        * np.exp(-seg_t * 20.0)
                        * 0.25
                    )

                rng = np.random.default_rng(s + 5000)
                hat_env = np.exp(-seg_t * (42.0 if s % 2 == 0 else 28.0))
                hat = (
                    rng.uniform(-1.0, 1.0, size=i1 - i0)
                    * hat_env
                    * (0.045 if s % 2 == 0 else 0.09)
                )
                out[i0:i1] += bass + arp + kick + hat

            return self._normalize_loop(out, target_peak=0.68)

        samples = []
        step_len = max(1, int(sr * step_dur))
        for s in range(total_steps):
            freq = 65.41 if (s // 4) % 2 == 0 else 73.42
            for k in range(step_len):
                env = 1.0 - (k / max(1, step_len))
                samples.append(math.sin(math.tau * freq * (k / sr)) * env * 0.16)
        return self._normalize_loop(samples, target_peak=0.68)

    def _gen_search_loop(self):
        sr = self.sample_rate
        bpm = 92.0
        beat_dur = 60.0 / bpm
        steps_per_beat = 2
        step_dur = beat_dur / steps_per_beat
        total_steps = 32
        n_samples = int(sr * step_dur * total_steps)

        if np is not None:
            t = np.arange(n_samples, dtype=np.float64) / sr
            out = np.zeros(n_samples, dtype=np.float64)

            drone = (
                0.13 * np.sin(2.0 * np.pi * 73.42 * t)
                + 0.06
                * np.sin(2.0 * np.pi * 103.83 * t + 0.4 * np.sin(2.0 * np.pi * 0.25 * t))
                + 0.04 * np.sin(2.0 * np.pi * 146.83 * t)
            )
            out += drone

            motif = [
                293.66, 0.0, 311.13, 0.0, 440.0, 0.0, 415.30, 0.0,
                293.66, 0.0, 349.23, 0.0, 415.30, 0.0, 329.63, 0.0,
                277.18, 0.0, 311.13, 0.0, 440.0, 0.0, 466.16, 0.0,
                349.23, 0.0, 329.63, 0.0, 293.66, 0.0, 220.0, 0.0,
            ]
            step_len = int(sr * step_dur)
            for s in range(total_steps):
                i0 = s * step_len
                i1 = min(n_samples, (s + 1) * step_len)
                if i1 <= i0:
                    continue
                seg_t = np.arange(i1 - i0, dtype=np.float64) / sr
                freq = motif[s % len(motif)]
                if freq > 0.0:
                    env = (1.0 - np.exp(-seg_t * 35.0)) * np.exp(-seg_t * 3.0)
                    tone = (
                        0.72 * np.sin(2.0 * np.pi * freq * seg_t)
                        + 0.28 * np.sin(2.0 * np.pi * (freq * 2.0) * seg_t)
                    )
                    out[i0:i1] += tone * env * 0.20

                if s % 8 == 0:
                    ping_env = np.exp(-seg_t * 9.0)
                    out[i0:i1] += np.sin(2.0 * np.pi * 880.0 * seg_t) * ping_env * 0.06

            rng = np.random.default_rng(404)
            noise = rng.uniform(-1.0, 1.0, size=n_samples)
            breath = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.18 * t)
            out += noise * breath * 0.015

            return self._normalize_loop(out, target_peak=0.62)

        samples = []
        step_len = max(1, int(sr * step_dur))
        freqs = [146.83, 220.0, 207.65, 164.81]
        for s in range(total_steps):
            freq = freqs[s % len(freqs)]
            for k in range(step_len):
                tt = (s * step_len + k) / sr
                env = (k / max(1, step_len)) * (1.0 - k / max(1, step_len))
                val = (
                    0.10 * math.sin(math.tau * 73.42 * tt)
                    + 0.09 * math.sin(math.tau * freq * tt) * env
                )
                samples.append(val)
        return self._normalize_loop(samples, target_peak=0.62)

    def _gen_boss_loop(self, phase_two=False):
        sr = self.sample_rate
        bpm = 168.0 if phase_two else 122.0
        beat_dur = 60.0 / bpm
        steps_per_beat = 4
        step_dur = beat_dur / steps_per_beat
        total_steps = 32
        n_samples = int(sr * step_dur * total_steps)

        if np is not None:
            out = np.zeros(n_samples, dtype=np.float64)

            if not phase_two:
                bass_notes = [73.42, 73.42, 87.31, 82.41, 69.30, 69.30, 92.50, 82.41]
                arp_notes = [293.66, 349.23, 440.0, 554.37, 587.33, 440.0, 349.23, 293.66]
            else:
                bass_notes = [73.42, 103.83, 73.42, 110.0, 69.30, 98.0, 77.78, 116.54]
                arp_notes = [587.33, 830.61, 622.25, 880.0, 554.37, 783.99, 659.25, 932.33]

            step_len = int(sr * step_dur)
            for s in range(total_steps):
                i0 = s * step_len
                i1 = min(n_samples, (s + 1) * step_len)
                if i1 <= i0:
                    continue
                seg_t = np.arange(i1 - i0, dtype=np.float64) / sr
                env = np.exp(-seg_t * (11.0 if phase_two else 7.5))

                b_freq = bass_notes[(s // 4) % len(bass_notes)]
                b_phase = (b_freq * seg_t) % 1.0
                bass = np.where(b_phase < 0.5, 1.0, -1.0) * env * (0.26 if phase_two else 0.20)

                a_freq = arp_notes[s % len(arp_notes)]
                if phase_two and s % 2 == 1:
                    a_freq *= 1.498
                a_phase = (a_freq * seg_t) % 1.0
                lead = (2.0 * a_phase - 1.0) * env * (0.15 if phase_two else 0.10)

                kick = 0.0
                if (s % 4 == 0) or (phase_two and s in (6, 14, 22, 30)):
                    k_freq = 135.0 * np.exp(-seg_t * 28.0) + 42.0
                    k_env = np.exp(-seg_t * 18.0)
                    kick = (
                        np.sin(2.0 * np.pi * np.cumsum(k_freq) / sr)
                        * k_env
                        * (0.40 if phase_two else 0.30)
                    )

                snare = 0.0
                if (s % 8 == 4) or (phase_two and s % 4 == 2):
                    rng = np.random.default_rng(s + (9000 if phase_two else 1000))
                    noise = rng.uniform(-1.0, 1.0, size=i1 - i0)
                    s_env = np.exp(-seg_t * (24.0 if phase_two else 18.0))
                    snare = noise * s_env * (0.20 if phase_two else 0.12)

                out[i0:i1] += bass + lead + kick + snare

            if phase_two:
                out = np.tanh(out * 1.35) * 0.65
                return self._normalize_loop(out, target_peak=0.78)
            return self._normalize_loop(out, target_peak=0.72)

        samples = []
        step_len = max(1, int(sr * step_dur))
        bass_notes = (
            [73.42, 87.31, 69.30, 82.41]
            if not phase_two
            else [73.42, 103.83, 69.30, 116.54]
        )
        for s in range(total_steps):
            freq = bass_notes[s % len(bass_notes)]
            for k in range(step_len):
                frac = k / step_len
                env = (1.0 - frac) ** 2.0
                val = (
                    math.sin(math.tau * freq * (k / sr))
                    * env
                    * (0.26 if phase_two else 0.16)
                )
                samples.append(val)
        return self._normalize_loop(samples, target_peak=0.75 if phase_two else 0.70)

    def _make_sound(self, samples):
        if not self.ready:
            return None
        buf = io.BytesIO()
        try:
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                if np is not None and isinstance(samples, list):
                    arr = np.clip(np.asarray(samples, dtype=np.float64), -1.0, 1.0)
                    pcm = (arr * 32767.0).astype(np.int16).tobytes()
                    wf.writeframes(pcm)
                else:
                    frames = bytearray()
                    for s in samples:
                        val = max(-1.0, min(1.0, float(s)))
                        frames.extend(struct.pack("<h", int(val * 32767)))
                    wf.writeframes(frames)
            wav_bytes = buf.getvalue()
            return pygame.mixer.Sound(file=io.BytesIO(wav_bytes))
        except Exception as exc:
            tmp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
                    tmp_path = tf.name
                with open(tmp_path, "wb") as f:
                    f.write(buf.getvalue())
                return pygame.mixer.Sound(tmp_path)
            except Exception as exc2:
                print(f"[AUDIO] Error creando Sound: {exc} / {exc2}")
                return None
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass

    def _gen_sweep(self, f0, f1, duration, wave_type="sine", volume=0.3):
        n = int(self.sample_rate * duration)
        out = []
        phase = 0.0
        for i in range(n):
            t = i / max(1, n - 1)
            freq = f0 + (f1 - f0) * t
            phase += freq / self.sample_rate
            p = phase % 1.0
            if wave_type == "square":
                val = 1.0 if p < 0.5 else -1.0
            elif wave_type == "sawtooth":
                val = 2.0 * p - 1.0
            elif wave_type == "triangle":
                val = 4.0 * abs(p - 0.5) - 1.0
            else:
                val = math.sin(math.tau * p)
            env = (1.0 - t) ** 1.4
            out.append(val * env * volume)
        return out

    def _gen_noise_burst(self, duration, cutoff_step=600, volume=0.3):
        n = int(self.sample_rate * duration)
        out = []
        hold = 0.0
        step = max(1, int(self.sample_rate / max(1, cutoff_step)))
        for i in range(n):
            if i % step == 0:
                hold = random.uniform(-1.0, 1.0)
            t = i / max(1, n - 1)
            env = (1.0 - t) ** 1.8
            out.append(hold * env * volume)
        return out

    def _gen_arpeggio(self, freqs, note_dur, volume=0.3):
        out = []
        for f in freqs:
            out.extend(self._gen_sweep(f, f * 1.01, note_dur, "triangle", volume))
        return out

    def _gen_combo(self, tracks):
        length = max((len(tr) for tr in tracks), default=0)
        out = [0.0] * length
        for tr in tracks:
            for i, v in enumerate(tr):
                out[i] += v
        return out

    def play(self, name):
        if not self.ready or self.muted:
            return None
        snd = self.sounds.get(name)
        if snd:
            try:
                return snd.play()
            except Exception:
                return None
        return None

    def play_boss_appear(self, fallback="boss_jump"):
        if not self.ready or self.muted:
            return None
        if self.sounds.get("boss_appear"):
            return self.play("boss_appear")
        return self.play(fallback)

    def _play_music_mode(self, mode, volume, fade_ms=180):
        if not self.ready or not self.music_channel:
            return
        track = self.music_tracks.get(mode)
        if not track:
            return
        self.music_volume = volume
        if (
            self.music_mode == mode
            and not self.music_paused_by_user
            and self.music_channel.get_busy()
        ):
            return
        self.music_mode = mode
        self.music_paused_by_user = False
        if self.muted:
            return
        try:
            self.music_channel.set_volume(volume)
            self.music_channel.play(track, loops=-1, fade_ms=fade_ms)
        except Exception:
            try:
                self.music_channel.stop()
                self.music_channel.set_volume(volume)
                self.music_channel.play(track, loops=-1)
            except Exception:
                pass

    def start_search_music(self):
        self._play_music_mode("search", volume=0.50)

    def start_practice_music(self):
        self._play_music_mode("practice", volume=0.55)

    def start_boss_music(self, phase_two=False):
        mode = "boss_p2" if phase_two else "boss_p1"
        self._play_music_mode(mode, volume=0.68 if phase_two else 0.62)

    def stop_music(self):
        self.music_mode = None
        self.music_paused_by_user = False
        if self.ready and self.music_channel:
            try:
                self.music_channel.stop()
            except Exception:
                pass

    def set_music_paused(self, paused):
        if not self.ready or not self.music_channel:
            return
        self.music_paused_by_user = bool(paused)
        try:
            if paused:
                self.music_channel.pause()
            elif not self.muted and self.music_mode:
                if self.music_channel.get_busy():
                    self.music_channel.unpause()
                else:
                    track = self.music_tracks.get(self.music_mode)
                    if track:
                        self.music_channel.set_volume(self.music_volume)
                        self.music_channel.play(track, loops=-1)
        except Exception:
            pass

    def toggle_mute(self):
        self.muted = not self.muted
        if not self.ready or not self.music_channel:
            return self.muted
        try:
            if self.muted:
                self.music_channel.pause()
            elif self.music_paused_by_user:
                return self.muted
            elif self.music_channel.get_busy():
                self.music_channel.set_volume(self.music_volume)
                self.music_channel.unpause()
            elif self.music_mode:
                track = self.music_tracks.get(self.music_mode)
                if track:
                    self.music_channel.set_volume(self.music_volume)
                    self.music_channel.play(track, loops=-1)
        except Exception:
            pass
        return self.muted