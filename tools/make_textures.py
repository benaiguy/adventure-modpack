import zlib, struct, random, sys, os
out = sys.argv[1]
def png(path, w, h, px):
    raw = b''.join(b'\x00' + bytes(sum((list(px[y*w+x]) for x in range(w)), [])) for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t+d) & 0xffffffff)
    data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data)
def clamp(v): return max(0, min(255, int(v)))
def noise_tex(seed, base, var, alpha=255, frames=1, fn=None):
    r = random.Random(seed); px = []
    for f in range(frames):
        for y in range(16):
            for x in range(16):
                c = fn(x, y, f, r) if fn else tuple(clamp(b + r.uniform(-var, var)) for b in base)
                px.append((*c[:3], c[3] if len(c) > 3 else alpha))
    return px
B = out + '/assets/incursions/textures/'
# rift stone: dark purple-grey stone with veins
def stone(x, y, f, r):
    v = r.uniform(-12, 12)
    vein = (x + y * 2) % 11 == 0 or (x * 3 - y) % 13 == 0
    if vein: return (clamp(120 + v), clamp(50 + v), clamp(160 + v))
    return (clamp(48 + v), clamp(40 + v), clamp(58 + v))
png(B + 'block/rift_stone.png', 16, 16, noise_tex(1, None, 0, fn=stone))
# frame: obsidian-like with purple edge
def frame(x, y, f, r):
    v = r.uniform(-8, 8)
    if x in (0, 15) or y in (0, 15): return (clamp(90 + v), clamp(30 + v), clamp(120 + v))
    return (clamp(22 + v), clamp(14 + v), clamp(34 + v))
png(B + 'block/rift_frame.png', 16, 16, noise_tex(2, None, 0, fn=frame))
# anchor: bright crystal core in frame
def anchor(x, y, f, r):
    v = r.uniform(-10, 10)
    d = abs(x - 7.5) + abs(y - 7.5)
    if d < 5: return (clamp(230 + v), clamp(120 + v), clamp(255 + v))
    if d < 7: return (clamp(150 + v), clamp(60 + v), clamp(200 + v))
    return frame(x, y, f, r)
png(B + 'block/rift_anchor.png', 16, 16, noise_tex(3, None, 0, fn=anchor))
# heart: glowing magenta core
def heart(x, y, f, r):
    v = r.uniform(-15, 15)
    d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
    if d < 3: return (255, clamp(220 + v), 255)
    if d < 6: return (clamp(240 + v), clamp(80 + v), clamp(220 + v))
    return (clamp(70 + v), clamp(20 + v), clamp(90 + v))
png(B + 'block/rift_heart.png', 16, 16, noise_tex(4, None, 0, fn=heart))
# portal: translucent swirling, 8 animation frames stacked vertically
import math
def portal(x, y, f, r):
    a = math.sin((x * 0.7 + y * 0.4 + f * 0.8)) * 0.5 + math.cos((y * 0.6 - x * 0.3 - f * 0.6)) * 0.5
    v = r.uniform(-10, 10)
    return (clamp(120 + 60 * a + v), clamp(30 + 20 * a + v), clamp(190 + 50 * a + v), 190)
png(B + 'block/rift_portal.png', 16, 16 * 8, noise_tex(5, None, 0, frames=8, fn=portal))
# shard item: diamond-ish purple shard on transparent
def shard(x, y, f, r):
    d = abs(x - 7.5) * 1.6 + abs(y - 7.5)
    if d > 7.5: return (0, 0, 0, 0)
    v = r.uniform(-15, 15)
    if d > 6: return (clamp(60 + v), clamp(20 + v), clamp(90 + v), 255)
    hi = 40 if x < 8 and y < 8 else 0
    return (clamp(180 + hi + v), clamp(70 + hi + v), clamp(230 + v), 255)
png(B + 'item/rift_shard.png', 16, 16, noise_tex(6, None, 0, fn=shard))
# rift lock: riveted brass plate with a dark keyhole and a purple rift glow in it
def lock(x, y, f, r):
    v = r.uniform(-10, 10)
    if x in (0, 15) or y in (0, 15): return (clamp(120 + v), clamp(80 + v), clamp(30 + v))
    if (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)): return (clamp(250 + v), clamp(220 + v), clamp(140 + v))
    keyhole = (abs(x - 7.5) < 1.6 and 4 <= y <= 7) or (abs(x - 7.5) < 0.9 and 7 <= y <= 11)
    if keyhole: return (clamp(150 + v), clamp(60 + v), clamp(210 + v)) if y in (6, 9) else (clamp(30 + v), clamp(10 + v), clamp(45 + v))
    ring = 3.5 < ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5 < 5
    if ring: return (clamp(170 + v), clamp(120 + v), clamp(50 + v))
    return (clamp(205 + v), clamp(155 + v), clamp(65 + v))
png(B + 'block/rift_lock.png', 16, 16, noise_tex(7, None, 0, fn=lock))
# rift key: brass key with a purple gem bow, on transparent
def key(x, y, f, r):
    v = r.uniform(-8, 8)
    gem = ((x - 4.5) ** 2 + (y - 4.5) ** 2) ** 0.5
    if gem < 1.6: return (clamp(220 + v), clamp(120 + v), clamp(255 + v), 255)
    if gem < 3.6: return (clamp(215 + v), clamp(165 + v), clamp(60 + v), 255)
    on_shaft = abs((x - y)) <= 1 and 5 <= x <= 13
    tooth = (x, y) in ((11, 13), (12, 13), (13, 11), (13, 12), (9, 11), (10, 11))
    if on_shaft or tooth:
        return (clamp(185 + v + (25 if x > y else 0)), clamp(135 + v), clamp(45 + v), 255)
    return (0, 0, 0, 0)
png(B + 'item/rift_key.png', 16, 16, noise_tex(8, None, 0, fn=key))
