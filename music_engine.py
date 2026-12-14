#!/usr/bin/python3
# coding=utf-8
"""
music_engine.py (v11) — Calm Traditional Acoustic & Dark-Orchestral Synth Engine
- Warm low-pass-filtered acoustic synthesis (zero harsh square/sawtooth chiptune buzz)
- 8 calm traditional regional themes (soft default volume 0.28)
- Clean rhythmic wild-encounter music + Dark Souls III "Vordt of the Boreal Valley"-inspired
  Boss Anthem (Phase 1 ominous march + Phase 2 frantic brass & choir escalation!)
- Background-threaded synthesis (zero frame drops when changing biomes!)
- Drop-in custom audio support: drop any .ogg / .wav / .mp3 in art/music/<track>.mp3
"""
import array, math, os, sys, threading, pygame
IS_WEB = (sys.platform == 'emscripten')

SAMPLE_RATE = 22050

def midi_hz(n):
    return 440.0 * (2.0 ** ((n - 69) / 12.0))

def _soft_flute(phase, vib=0.0):
    p = phase + vib
    return 0.78 * math.sin(p * math.tau) + 0.16 * math.sin(p * 2.0 * math.tau) + 0.06 * math.sin(p * 3.0 * math.tau)

def _plucked_string(phase, t):
    return (0.70 * math.sin(phase * math.tau)
            + 0.22 * math.exp(-5.5 * t) * math.sin(phase * 2.0 * math.tau)
            + 0.08 * math.exp(-9.0 * t) * math.sin(phase * 3.0 * math.tau))

def _warm_brass(phase, t):
    sw = min(1.0, t * 4.5) * (0.85 + 0.15 * math.sin(t * math.pi))
    return (0.55 * math.sin(phase * math.tau) + 0.28 * math.sin(phase * 2.0 * math.tau)
            + 0.14 * math.sin(phase * 3.0 * math.tau) + 0.06 * math.sin(phase * 4.0 * math.tau)) * sw

def _choir_pad(phase, t):
    p = phase + 0.004 * math.sin(t * 14.0)
    return (0.52 * math.sin(p * math.tau) + 0.28 * math.sin(p * 2.0 * math.tau)
            + 0.15 * math.sin(p * 3.0 * math.tau) + 0.05 * math.sin(p * 5.0 * math.tau)) * (0.45 + 0.55 * math.sin(min(1.0, t) * math.pi))

def _synth_ambient(bpm, melody, drones, voice="pluck", vol=0.44, cutoff=0.19, echo_ms=390, clap=False, didge=False):
    step_s = int(SAMPLE_RATE * (60.0 / (bpm * 2.0)))
    total_s = step_s * len(melody)
    raw = [0.0] * total_s
    d_ph = [0.0] * len(drones)
    d_fr = [midi_hz(n) / SAMPLE_RATE for n in drones]
    twopi_sr = math.tau / SAMPLE_RATE

    for i in range(total_s):
        br = 0.72 + 0.28 * math.sin(math.tau * i / total_s)
        ds = 0.0
        for k, df in enumerate(d_fr):
            d_ph[k] += df
            if didge and k == 0:
                ds += (0.62 * math.sin(d_ph[k] * math.tau) + 0.24 * math.sin(d_ph[k] * 2.0 * math.tau) + 0.12 * math.sin(d_ph[k] * 3.0 * math.tau)) * (0.8 + 0.2 * math.sin(i * 4.2 * twopi_sr))
            else:
                ds += math.sin(d_ph[k] * math.tau) + 0.15 * math.sin(d_ph[k] * 2.0 * math.tau)
        raw[i] = (ds / max(1, len(d_fr))) * 0.23 * br

    for s_idx, note in enumerate(melody):
        base = s_idx * step_s
        if clap and (s_idx % 8 in (0, 3, 6)):
            clen = min(step_s, int(SAMPLE_RATE * 0.045))
            for i in range(clen):
                raw[(base + i) % total_s] += math.sin(i * (1180.0 / SAMPLE_RATE) * math.tau) * math.exp(-11.0 * i / clen) * 0.13
        if note is None:
            continue
        mf = midi_hz(note) / SAMPLE_RATE
        nlen = int(step_s * (2.6 if voice == "pluck" else 2.1))
        ph = 0.0
        for i in range(nlen):
            t = i / nlen
            ph += mf
            if voice == "pluck":
                sig = _plucked_string(ph, t) * min(1.0, t * 28.0) * math.exp(-3.4 * t) * 0.55
            elif voice == "flute":
                sig = _soft_flute(ph, 0.003 * math.sin(i * 5.2 * twopi_sr) * min(1.0, t * 3.0)) * min(1.0, t * 5.5) * math.exp(-1.9 * t) * (1.0 - t) * 0.52
            elif voice == "organ":
                sig = _choir_pad(ph, t) * min(1.0, t * 6.0) * (1.0 - 0.55 * t) * 0.40
            else:
                sig = (0.75 * math.sin(ph * math.tau) + 0.25 * math.sin(ph * 2.0 * math.tau)) * math.sin(t * math.pi) * 0.38
            raw[(base + i) % total_s] += sig

    ds = int(SAMPLE_RATE * (echo_ms / 1000.0))
    if 0 < ds < total_s:
        for i in range(total_s):
            raw[i] += raw[(i - ds) % total_s] * 0.28

    buf = array.array("h", [0] * total_s)
    lp, a = 0.0, max(0.06, min(0.45, cutoff))
    for i in range(total_s):
        lp += a * (raw[i] - lp)
        buf[i] = int(max(-0.92, min(0.92, lp * vol)) * 32767)
    return buf.tobytes()

def _synth_orchestral(bpm, brass, choir, strings, vol=0.48, intense=False):
    step_s = int(SAMPLE_RATE * (60.0 / (bpm * 2.0)))
    total_s = step_s * len(strings)
    raw = [0.0] * total_s

    for s_idx, sn in enumerate(strings):
        base = s_idx * step_s
        if sn is not None:
            sf, slen, ph = midi_hz(sn) / SAMPLE_RATE, int(step_s * 1.15), 0.0
            for i in range(slen):
                t = i / slen; ph += sf
                raw[(base + i) % total_s] += (0.60 * math.sin(ph * math.tau) + 0.28 * math.sin(ph * 2.0 * math.tau) + 0.12 * math.sin(ph * 3.0 * math.tau)) * min(1.0, t * 22.0) * math.exp(-3.8 * t) * (0.34 if intense else 0.25)
        if (s_idx % 4 == 0) or (intense and s_idx % 4 == 2):
            dlen = int(SAMPLE_RATE * (0.26 if s_idx % 8 == 0 else 0.18))
            dph, acc = 0.0, 0.50 if s_idx % 8 == 0 else 0.30
            for i in range(dlen):
                t = i / dlen; dph += (86.0 * (1.0 - 0.48 * t) + 38.0) / SAMPLE_RATE
                raw[(base + i) % total_s] += math.sin(dph * math.tau) * min(1.0, t * 35.0) * math.exp(-5.2 * t) * acc

    if brass:
        bs = total_s // len(brass)
        for b_idx, bn in enumerate(brass):
            if bn is None: continue
            bf, blen, base, ph = midi_hz(bn) / SAMPLE_RATE, int(bs * 1.12), b_idx * bs, 0.0
            for i in range(blen):
                t = i / blen; ph += bf
                raw[(base + i) % total_s] += _warm_brass(ph, t) * min(1.0, t * 8.0) * (1.0 - 0.30 * t) * (0.48 if intense else 0.38)

    if choir:
        cs = total_s // len(choir)
        for c_idx, chord in enumerate(choir):
            if not chord: continue
            base, clen = c_idx * cs, int(cs * 1.08)
            phs, cfs = [0.0] * len(chord), [midi_hz(n) / SAMPLE_RATE for n in chord]
            for i in range(clen):
                t = i / clen; csum = 0.0
                for k, cf in enumerate(cfs):
                    phs[k] += cf; csum += _choir_pad(phs[k], t)
                raw[(base + i) % total_s] += (csum / len(chord)) * (0.42 if intense else 0.30)

    ds = int(SAMPLE_RATE * 0.24)
    if 0 < ds < total_s:
        for i in range(total_s): raw[i] += raw[(i - ds) % total_s] * 0.25

    buf = array.array("h", [0] * total_s)
    lp, a = 0.0, 0.34 if intense else 0.26
    for i in range(total_s):
        lp += a * (raw[i] - lp)
        buf[i] = int(max(-0.92, min(0.92, lp * vol)) * 32767)
    return buf.tobytes()

def build_track_pcm(name):
    if name == "title":
        return _synth_ambient(62, [62, None, 69, None, 74, None, 72, 69, None, None, 67, None, 65, None, 67, None, 69, None, None, 72, 74, None, 76, None, 74, None, 72, 69, None, None, 62, None], [50, 57], "pluck", 0.44, 0.21, 420)
    if name == "canaan":
        return _synth_ambient(64, [62, None, 63, 66, None, 67, None, 66, 63, None, 62, None, None, None, 57, None, 62, None, 66, None, 69, None, 70, 69, 67, None, 66, 63, None, 62, None, None], [50, 57], "pluck", 0.44, 0.20, 380)
    if name == "india":
        return _synth_ambient(60, [64, None, 66, None, 67, None, None, 71, None, 69, 67, None, 66, None, 64, None, 60, None, None, 64, 67, None, 72, None, 71, None, 67, 66, 64, None, None, None], [48, 55, 60], "flute", 0.44, 0.18, 440)
    if name == "china":
        return _synth_ambient(58, [69, None, None, 72, 74, None, 76, None, None, 74, 72, None, 69, None, None, None, 67, None, 69, None, 72, None, 74, None, 72, None, 69, 67, None, 64, None, None], [45, 52], "pluck", 0.44, 0.19, 460)
    if name == "canada":
        return _synth_ambient(56, [64, None, None, 71, None, 69, 67, None, None, 64, None, 62, 64, None, None, None, 67, None, 71, None, 74, None, 71, None, 69, None, 67, None, 64, None, None, None], [52, 59], "flute", 0.44, 0.17, 450)
    if name == "australia":
        return _synth_ambient(66, [62, None, None, 65, None, 67, None, None, 69, None, 67, 65, None, 62, None, None, None, 65, None, 69, None, 72, None, 69, 67, None, 65, None, 62, None, None, None], [38, 50], "pluck", 0.44, 0.19, 360, clap=True, didge=True)
    if name == "arabia":
        return _synth_ambient(65, [64, None, 65, 68, None, 69, None, 68, 65, None, 64, None, None, 68, 71, None, 72, None, 71, 68, None, 65, 64, None, 68, None, 65, None, 64, None, None, None], [52, 59], "pluck", 0.44, 0.20, 400)
    if name == "christianity":
        return _synth_ambient(56, [62, None, 65, None, 69, None, 67, None, 65, None, 64, None, 62, None, None, None, 65, None, 69, None, 72, None, 71, None, 69, None, 67, 65, 64, None, 62, None], [50, 57], "organ", 0.43, 0.18, 480)
    if name == "spire":
        return _synth_ambient(60, [69, None, None, 76, None, None, 72, None, 71, None, None, 69, None, None, 64, None, 65, None, None, 72, None, None, 76, None, 74, None, None, 71, None, None, 69, None], [45, 52, 57], "crystal", 0.43, 0.16, 500)
    if name == "battle":
        return _synth_orchestral(100, [57, None, 60, 59, 57, None, 55, None, 53, None, 57, 55, 59, None, 55, None], [(57, 60, 64), (53, 57, 60), (55, 59, 62), (57, 60, 64)], [45, 52, 48, 52, 45, 52, 50, 48, 41, 48, 45, 48, 43, 50, 47, 50] * 2, vol=0.45, intense=False)
    if name == "boss":
        # Dark Souls III "Vordt of the Boreal Valley"-inspired Phase 1 Boss March
        return _synth_orchestral(112, [50, None, 53, 52, 50, None, 49, None, 46, None, 50, 48, 45, None, 49, None], [(50, 53, 57), (50, 55, 58), (46, 50, 53), (45, 49, 52)], [38, 45, 41, 45, 38, 45, 43, 41, 34, 41, 38, 41, 36, 43, 40, 43] * 2, vol=0.52, intense=False)
    # boss_p2: Vordt Phase 2 Escalation!
    return _synth_orchestral(134, [50, 53, 57, 58, 57, 53, 52, 50, 46, 50, 53, 55, 57, 55, 52, 49], [(62, 65, 69), (62, 67, 70), (58, 62, 65), (57, 61, 64)], [38, 50, 41, 50, 43, 50, 41, 45, 34, 46, 38, 46, 40, 49, 45, 52] * 2, vol=0.56, intense=True)

class MusicManager:
    def __init__(self, base_dir, volume=0.28):
        self._lock = threading.Lock()
        self.base_dir = base_dir
        self.music_dir = os.path.join(base_dir, "art", "music")
        self.volume = float(volume)
        self.muted = False
        self.current_track = None
        self.cache = {}
        self.pending = set()
        self.channel = None
        try:
            if not pygame.mixer.get_init():
                if IS_WEB:
                    pygame.mixer.init()
                else:
                    pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=1024)
            pygame.mixer.set_num_channels(14)
            self.channel = pygame.mixer.Channel(7)
        except Exception:
            self.channel = None
        if self.channel is not None and not IS_WEB:
            threading.Thread(target=self._prewarm, daemon=True).start()

    def _prewarm(self):
        for name in ("title", "canaan", "battle", "boss", "boss_p2"):
            self._load_or_build(name)

    def _find_custom(self, name):
        if not os.path.isdir(self.music_dir):
            return None
        for ext in (".ogg", ".wav", ".mp3"):
            p = os.path.join(self.music_dir, name + ext)
            if os.path.exists(p): return p
        return None

    def _load_or_build(self, name):
        with self._lock:
            if name in self.cache: return self.cache[name]
            if name in self.pending: return None
            self.pending.add(name)
        snd = None
        custom = self._find_custom(name)
        if custom:
            try: snd = pygame.mixer.Sound(custom)
            except Exception: snd = None
        if snd is None and not IS_WEB:
            try: snd = pygame.mixer.Sound(buffer=build_track_pcm(name))
            except Exception: snd = None
        with self._lock:
            self.pending.discard(name)
            if snd is not None: self.cache[name] = snd
        return snd

    def _async_start(self, track_name):
        snd = self._load_or_build(track_name)
        if snd and self.channel and self.current_track == track_name and not self.muted and self.volume > 0.01:
            try:
                self.channel.set_volume(self.volume)
                self.channel.play(snd, loops=-1, fade_ms=600)
            except Exception: pass

    def play(self, track_name, force=False):
        if self.channel is None: return
        if not force and track_name == self.current_track: return
        self.current_track = track_name
        if self.muted or self.volume <= 0.01:
            self.channel.fadeout(180); return
        with self._lock:
            snd = self.cache.get(track_name)
        if snd is not None:
            try:
                self.channel.set_volume(self.volume)
                self.channel.play(snd, loops=-1, fade_ms=550)
            except Exception: pass
        elif IS_WEB:
            snd = self._load_or_build(track_name)
            if snd:
                try:
                    self.channel.set_volume(self.volume)
                    self.channel.play(snd, loops=-1, fade_ms=450)
                except Exception: pass
        else:
            try: self.channel.fadeout(350)
            except Exception: pass
            threading.Thread(target=self._async_start, args=(track_name,), daemon=True).start()

    def set_volume(self, vol):
        self.volume = max(0.0, min(1.0, float(vol)))
        if self.channel:
            if self.muted or self.volume <= 0.01:
                self.channel.set_volume(0.0)
            else:
                self.channel.set_volume(self.volume)
                if not self.channel.get_busy() and self.current_track:
                    self.play(self.current_track, force=True)

    def toggle_mute(self):
        self.muted = not self.muted
        if self.channel:
            if self.muted:
                self.channel.fadeout(200)
            else:
                self.set_volume(self.volume)
                if self.current_track:
                    self.play(self.current_track, force=True)
        return self.muted
