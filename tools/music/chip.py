"""Tiny chiptune synth: pulse, triangle and noise channels -> stereo float buffer."""
import numpy as np
SR = 44100
NOTE = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}

def midi(n):
    name = n[0]; i = 1; acc = 0
    while i < len(n) and n[i] in '#b':
        acc += 1 if n[i] == '#' else -1; i += 1
    return 12 * (int(n[i:]) + 1) + NOTE[name] + acc

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def parse(seq, unit):
    """'A4.3 C5.1 r.2' -> list of (start_beats, dur_beats, midi|None); unit = beats per count."""
    out, t = [], 0.0
    for tok in seq.split():
        n, d = tok.rsplit('.', 1)
        d = float(d) * unit
        out.append((t, d, None if n == 'r' else midi(n)))
        t += d
    return out, t

def polyblep(t, dt):
    y = np.zeros_like(t)
    m = t < dt; x = t[m] / dt[m]; y[m] = x + x - x * x - 1
    m = t > 1 - dt; x = (t[m] - 1) / dt[m]; y[m] = x * x + x + x + 1
    return y

def pulse(freqs, duty):
    ph = np.cumsum(freqs / SR) % 1.0
    dt = freqs / SR
    sq = np.where(ph < duty, 1.0, -1.0)
    sq += polyblep(ph, dt) - polyblep((ph - duty) % 1.0, dt)
    return sq

def triangle(freqs):
    ph = np.cumsum(freqs / SR) % 1.0
    tri = 1 - 4 * np.abs(ph - 0.5)          # -1..1
    return np.round(tri * 7.5) / 7.5        # 4-bit stepped, NES flavour

def env(n, sr_a, sr_r, sustain=0.75, decay=0.08):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(sr_a, 1e-4))
    e *= sustain + (1 - sustain) * np.exp(-t / decay)
    r = int(sr_r * SR)
    if r and n > r: e[-r:] *= np.linspace(1, 0, r)
    return e

class Song:
    def __init__(self, bpm, bars, beats_per_bar=4):
        self.bpm, self.bars, self.bpb = bpm, bars, beats_per_bar
        self.spb = 60.0 / bpm
        self.length = int(round(bars * beats_per_bar * self.spb * SR))
        self.buf = np.zeros((self.length + SR * 3, 2))

    def s(self, beats): return int(round(beats * self.spb * SR))

    def add(self, sig, start, gain, pan=0.0):
        i = self.s(start)
        l = np.sqrt(0.5 * (1 - pan)); r = np.sqrt(0.5 * (1 + pan))
        self.buf[i:i + len(sig), 0] += sig * gain * l * 1.414
        self.buf[i:i + len(sig), 1] += sig * gain * r * 1.414

    def tone(self, notes, offset, gain, kind='pulse', duty=0.25, pan=0.0, gate=0.9,
             vib=0.0, sustain=0.75, decay=0.08, slide=None, transpose=0, echo=None):
        for st, d, m in notes:
            if m is None: continue
            m += transpose
            dur = d * self.spb * gate
            n = int(dur * SR) + int(0.03 * SR)
            t = np.arange(n) / SR
            f = np.full(n, hz(m))
            if vib and dur > 0.25:
                depth = np.clip((t - 0.18) / 0.15, 0, 1) * vib
                f *= 2 ** (depth * np.sin(2 * np.pi * 5.5 * t) / 12)
            sig = pulse(f, duty) if kind == 'pulse' else triangle(f)
            sig *= env(n, 0.004, 0.03, sustain, decay)
            self.add(sig, offset + st, gain, pan)
            if echo:
                delay, eg, epan = echo
                self.add(sig, offset + st + delay, gain * eg, epan)

    def line(self, seq, bar, gain, unit=0.5, **kw):
        notes, _ = parse(seq, unit)
        self.tone(notes, bar * self.bpb, gain, **kw)

    def drums(self, pattern, bar, gain=1.0, steps=16):
        step = self.bpb / steps
        for i, c in enumerate(pattern.replace(' ', '')):
            if c == '.': continue
            st = bar * self.bpb + i * step
            if c in 'kK':
                n = int(0.12 * SR); t = np.arange(n) / SR
                f = 50 + 110 * np.exp(-t / 0.025)
                sig = triangle(f) * np.exp(-t / 0.05)
                self.add(sig, st, gain * (0.55 if c == 'k' else 0.7))
            elif c in 'sS':
                n = int(0.16 * SR); t = np.arange(n) / SR
                nz = noise(n, 9000) * np.exp(-t / 0.045)
                body = triangle(np.full(n, 190.0)) * np.exp(-t / 0.03)
                self.add(nz * 0.8 + body * 0.5, st, gain * (0.28 if c == 's' else 0.38))
            elif c == 'h':
                n = int(0.04 * SR); t = np.arange(n) / SR
                self.add(noise(n, 22050, short=True) * np.exp(-t / 0.012), st, gain * 0.10, 0.2)
            elif c == 'o':
                n = int(0.18 * SR); t = np.arange(n) / SR
                self.add(noise(n, 22050, short=True) * np.exp(-t / 0.06), st, gain * 0.09, 0.2)
            elif c == 't':
                n = int(0.16 * SR); t = np.arange(n) / SR
                f = 90 + 90 * np.exp(-t / 0.04)
                self.add(triangle(f) * np.exp(-t / 0.08), st, gain * 0.45)

    def render(self, loop=True):
        out = self.buf.copy()
        if loop:   # wrap release tails back onto the start for a seamless loop
            tail = out[self.length:]
            out = out[:self.length]
            out[:len(tail)] += tail
        else:
            nz = np.nonzero(np.abs(out).max(axis=1) > 1e-4)[0]
            out = out[:nz[-1] + 1]
        # gentle one-pole lowpass to take the fizz off
        a = np.exp(-2 * np.pi * 11000 / SR)
        y = np.empty_like(out); prev = out[-1] if loop else np.zeros(2)
        # vectorised enough via scipy-free loop over blocks
        from numpy.lib.stride_tricks import sliding_window_view  # noqa
        for i in range(len(out)):
            prev = (1 - a) * out[i] + a * prev; y[i] = prev
        y -= y.mean(axis=0)
        return y / np.abs(y).max() * 0.89

_rng = np.random.default_rng(7)
def noise(n, rate, short=False):
    hold = max(1, int(SR / rate))
    vals = _rng.choice([-1.0, 1.0], size=n // hold + 2)
    if short:  # metallic "short mode" LFSR flavour: repeat a 93-step pattern
        vals = np.tile(vals[:93], len(vals) // 93 + 1)[:len(vals)]
    return np.repeat(vals, hold)[:n]

def arp(chords, bar0, song, gain, unit=0.25, octave=4, pattern=(0, 1, 2, 1), **kw):
    """chords: list of chord strings like 'A:m' per bar; fills each bar with an arpeggio."""
    for b, ch in enumerate(chords):
        tones = chord_tones(ch, octave)
        n = int(song.bpb / unit)
        notes = [(i * unit, unit, tones[pattern[i % len(pattern)] % len(tones)]) for i in range(n)]
        song.tone(notes, (bar0 + b) * song.bpb, gain, **kw)

QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), 'dim': (0, 3, 6), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11),
        'm7': (0, 3, 7, 10), 'sus4': (0, 5, 7)}
def chord_tones(ch, octave):
    root, q = ch.split(':') if ':' in ch else (ch, '')
    r = midi(root + str(octave))
    return [r + i for i in QUAL[q]] + [r + 12]

def bassline(chords, bar0, song, gain, pattern, octave=2, **kw):
    """pattern: list of (beat, dur, interval) relative to chord root."""
    for b, ch in enumerate(chords):
        root = ch.split(':')[0]
        r = midi(root + str(octave))
        notes = [(st, d, r + iv) for st, d, iv in pattern]
        song.tone(notes, (bar0 + b) * song.bpb, gain, kind='tri', **kw)
