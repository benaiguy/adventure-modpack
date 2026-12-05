import sys, subprocess, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chip import Song, arp, bassline, SR

def write(song_arr, name, outdir):
    raw = (np.clip(song_arr, -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2',
                    '-i', '-', '-c:a', 'libvorbis', '-q:a', '2', f'{outdir}/{name}.ogg'],
                   input=raw, check=True)

# ---------------------------------------------------------------- raid countdown
def raid_countdown():
    s = Song(96, 24)
    ch = ['D:m', 'D:m', 'Eb', 'D:m', 'Bb', 'Bb', 'A', 'A']
    pulse8 = [(i * 0.5, 0.5, 0) for i in range(8)]
    for blk in range(3):
        bassline(ch, blk * 8, s, 0.42, pulse8, gate=0.6)
        for b in range(8):
            bar = blk * 8 + b
            s.drums('K..k............' if blk == 0 else 'K..k....h...h.hh', bar)
            if blk == 2 and b >= 6: s.drums('K..k..s...s.ssSS', bar)
            if b % 2 == 0:   # distant warning ping, echoing
                s.line('D6.1', bar, 0.10, duty=0.125, echo=(0.75, 0.45, 0.6), pan=-0.4)
        if blk >= 1:
            arp(ch, blk * 8, s, 0.07, unit=0.25, octave=4, pattern=(0, 2, 1, 3, 2, 1), duty=0.125, pan=-0.3, gate=0.7)
    s.line('D5.6 E5.1 F5.1 E5.4 A4.4 G5.6 F5.1 Eb5.1 D5.8 '
           'F5.4 D5.2 Bb4.2 C5.4 D5.4 E5.4 C#5.4 A4.4 r.4', 16, 0.20, duty=0.25, vib=0.25,
           echo=(0.75, 0.3, 0.5))
    return s

# ---------------------------------------------------------------- raid combat
def raid_combat():
    s = Song(150, 32)
    A  = ['A:m', 'F', 'G', 'E:m', 'A:m', 'F', 'G', 'E']
    A2 = ['A:m', 'F', 'G', 'E:m', 'A:m', 'F', 'G', 'A:m']
    B  = ['D:m', 'A:m', 'D:m', 'E', 'F', 'G', 'A:m', 'E']
    plan = [A, A2, B, A2]
    oct8 = [(i * 0.5, 0.5, 0 if i % 2 == 0 else 12) for i in range(8)]
    mel_a = ('A4.3 C5.1 E5.2 A5.2 G5.2 F5.1 E5.1 F5.4 D5.3 E5.1 G5.2 B5.2 A5.1 G5.1 E5.2 B4.4 '
             'A4.3 C5.1 E5.2 A5.2 C6.3 B5.1 A5.2 F5.2 ')
    end1 = 'G5.2 B5.2 D6.2 B5.2 G#5.4 E5.2 B4.2'
    end2 = 'G5.1 A5.1 B5.2 D6.2 C6.1 B5.1 A5.6 r.2'
    mel_b = ('F5.4 A5.2 D6.2 C6.4 B5.2 A5.2 D5.2 F5.2 A5.3 G5.1 G#5.6 B5.2 '
             'A5.3 C6.1 A5.2 F5.2 G5.3 B5.1 D6.2 G6.2 E6.4 D6.2 C6.2 B5.4 G#5.2 E5.2')
    for i, ch in enumerate(plan):
        bar0 = i * 8
        bassline(ch, bar0, s, 0.40, oct8, gate=0.75)
        arp(ch, bar0, s, 0.06, unit=0.25, octave=4, pattern=(0, 1, 2, 3), duty=0.125, pan=-0.35, gate=0.6)
        for b in range(8):
            fill = b == 7
            s.drums('K.h.s.hkK.hKs.h.' if not fill else 'K.h.s.hkK.s.sSSS', bar0 + b)
    s.line(mel_a + end1, 0, 0.21, vib=0.2, pan=0.1)
    s.line(mel_a + end2, 8, 0.21, vib=0.2, pan=0.1)
    s.line(mel_a + end2, 8, 0.08, vib=0.2, duty=0.5, transpose=-12, pan=-0.2)   # octave double
    s.line(mel_b, 16, 0.21, vib=0.2, pan=0.1)
    s.line(mel_b, 16, 0.09, duty=0.125, transpose=-5, pan=-0.3, gate=0.8)       # fourths below
    s.line(mel_a + end2, 24, 0.21, vib=0.2, pan=0.1)
    return s

# ---------------------------------------------------------------- dungeon exploration
def dungeon():
    s = Song(84, 24)
    A = ['E:m', 'D', 'C:maj7', 'B', 'E:m', 'D', 'C:maj7', 'B']
    B = ['A:m', 'E:m', 'A:m', 'B', 'C', 'D', 'B', 'B:7']
    plan = [A, A, B]
    half = [(0, 2, 0), (2, 1.5, 0), (3.5, 0.5, 7)]
    for i, ch in enumerate(plan):
        bassline(ch, i * 8, s, 0.40, half, gate=0.95, sustain=0.6, decay=0.4)
        arp(ch, i * 8, s, 0.075, unit=0.5, octave=4, pattern=(0, 1, 2, 3, 2, 1), duty=0.5, pan=-0.3,
            gate=0.85, sustain=0.3, decay=0.15, echo=(0.75, 0.35, 0.5))
        for b in range(8):
            s.drums('K.......o.......' if b % 2 == 0 else '........o.....h.', i * 8 + b, gain=0.8)
    mel_a = ('B4.3 E5.1 G5.4 F#5.3 E5.1 D5.4 E5.2 G5.2 B5.3 A5.1 F#5.8 '
             'B4.3 E5.1 G5.2 B5.2 A5.3 G5.1 F#5.2 D5.2 G5.3 E5.1 C6.4 B5.4 D#5.4')
    mel_b = ('A5.4 C6.2 B5.2 G5.4 E5.4 C5.2 E5.2 A5.3 G5.1 F#5.6 D#5.2 '
             'E5.3 F#5.1 G5.4 A5.3 B5.1 C6.2 D6.2 B5.8 D#5.2 F#5.2 A5.2 B5.2')
    s.line(mel_a, 8, 0.19, duty=0.25, vib=0.3, echo=(0.75, 0.35, 0.6), sustain=0.6, decay=0.3)
    s.line(mel_b, 16, 0.19, duty=0.25, vib=0.3, echo=(0.75, 0.35, 0.6), sustain=0.6, decay=0.3)
    # quiet high counter-line in the intro so it's not empty
    s.line('B5.8 A5.8 G5.8 F#5.8 B5.8 A5.8 G5.8 D#6.8', 0, 0.07, duty=0.125, pan=0.4,
           sustain=0.4, decay=0.5, echo=(1.5, 0.4, -0.4))
    return s

# ---------------------------------------------------------------- boss
def boss():
    s = Song(168, 32)
    R  = ['C:m', 'Ab', 'Bb', 'G']
    A  = R * 2
    B  = ['C:m', 'Db', 'C:m', 'G', 'Ab', 'F:m', 'G', 'G']
    plan = [(0, R), (4, A), (12, A), (20, B), (28, R)]
    riff = [(0, .5, 0), (.5, .5, 12), (1, .5, 0), (1.5, .5, 10), (2, .5, 0), (2.5, .5, 12), (3, .5, 7), (3.5, .5, 6)]
    for bar0, ch in plan:
        bassline(ch, bar0, s, 0.42, riff, gate=0.7)
        if bar0 != 12:
            arp(ch, bar0, s, 0.065, unit=0.25, octave=4, pattern=(0, 2, 3, 1, 2, 0, 3, 2), duty=0.125,
                pan=-0.35, gate=0.55)
    for b in range(32):
        p = 'K.hsK.hsKKhsK.hs'
        if b % 4 == 3: p = 'K.hsK.hsK.ssSSSS'
        s.drums(p, b)
    mel_a = ('C5.2 Eb5.2 G5.2 C6.2 Bb5.3 Ab5.1 G5.2 Eb5.2 F5.3 G5.1 Ab5.2 Bb5.2 B5.4 G5.2 D5.2 '
             'C6.2 G5.2 Eb6.2 D6.2 C6.3 Bb5.1 Ab5.2 C6.2 D6.2 Bb5.2 F6.2 D6.2 B5.2 D6.2 G6.4')
    mel_b = ('G5.4 Ab5.2 G5.2 F5.4 Ab5.2 Db6.2 C6.4 Eb6.2 C6.2 B5.6 G5.2 '
             'Ab5.2 C6.2 Eb6.2 Ab6.2 G6.2 F6.2 Eb6.2 C6.2 D6.4 B5.4 G5.2 F5.1 Eb5.1 D5.2 B4.2')
    s.line(mel_a, 4, 0.20, duty=0.25, vib=0.25, pan=0.1)
    s.line(mel_a, 12, 0.20, duty=0.25, vib=0.25, pan=0.1)
    s.line(mel_a, 12, 0.10, duty=0.5, transpose=-12, pan=-0.3, gate=0.8)
    s.line(mel_b, 20, 0.21, duty=0.25, vib=0.3, pan=0.1)
    s.line(mel_b, 20, 0.08, duty=0.125, transpose=-3, pan=-0.3, gate=0.8)
    # outro stabs over the riff
    s.line('C6.1 r.3 C6.1 r.1 Eb6.1 r.1 Ab5.1 r.3 Ab5.1 r.1 C6.1 r.1 '
           'Bb5.1 r.3 Bb5.1 r.1 D6.1 r.1 B5.1 r.1 D6.1 r.1 F6.1 r.1 G6.1 r.1', 28, 0.16, duty=0.25)
    return s

# ---------------------------------------------------------------- victory sting
def victory():
    s = Song(132, 4)
    s.line('G4.1 C5.1 E5.1 G5.1 C6.4 A5.2 B5.2 C6.2 D6.2 E6.6 D6.1 C6.1 C6.8', 0, 0.24, vib=0.3, gate=0.95)
    s.line('E4.1 G4.1 C5.1 E5.1 G5.4 F5.2 G5.2 A5.2 B5.2 G5.6 F5.1 E5.1 E5.8', 0, 0.10, duty=0.125, pan=-0.3, gate=0.95)
    s.line('C3.4 G2.2 C3.2 F2.4 G2.4 C3.4 G2.4 C3.8', 0, 0.42, kind='tri', gate=0.9)
    s.drums('K...s...K.K.s...', 0); s.drums('K...s...K...sSSS', 1); s.drums('K...s...K.K.s.ss', 2); s.drums('K...............', 3)
    return s

# ---------------------------------------------------------------- defeat sting
def defeat():
    s = Song(76, 3)
    # falling line over a sinking bass; ends on a hollow open fifth
    s.line('G5.2 F5.2 Eb5.2 D5.2 Eb5.3 C5.1 B4.4 C5.8', 0, 0.22, vib=0.35, gate=0.95, sustain=0.7, decay=0.4,
           echo=(0.75, 0.3, 0.5))
    s.line('Eb5.2 D5.2 C5.2 B4.2 C5.3 Ab4.1 G4.4 G4.8', 0, 0.09, duty=0.125, pan=-0.3, gate=0.95)
    s.line('C3.4 Ab2.4 F2.4 G2.4 C2.8', 0, 0.44, kind='tri', gate=0.97, sustain=0.8, decay=0.6)
    s.drums('K.......t...t...', 0); s.drums('K.......t.t.t...', 1); s.drums('K...............', 2)
    return s

if __name__ == '__main__':
    out = sys.argv[1]
    which = sys.argv[2:] or ['raid_countdown', 'raid_combat', 'dungeon', 'boss', 'victory', 'defeat']
    for name in which:
        song = globals()[name]()
        write(song.render(loop=(name not in ('victory', 'defeat'))), name, out)
        print(name, 'done')
