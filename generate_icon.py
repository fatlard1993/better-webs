#!/usr/bin/env python3
"""Generate Better Webs' mod menu icon: the inside corner of a dark mineshaft,
an oak plank beam overhead, the stone of the tunnel wall on one side and an oak
fence post on the other, and one of the mod's orb webs strung across the gap
between them, a spider sat in the middle of it with its red eyes on you.

The web is the mod's own: the 3x3 orb its Strands pieces draw across an open
space, put back together from its tiles in assets/<id>/textures/block/strand.
The spider is vanilla's model and skin, the body the game draws: every cube of
SpiderModel at rest, legs and all, rendered orthographically from a little
above its front, box UV cut from the entity texture, its eyes from the glow
layer. Beam, wall, post and floor are vanilla textures, the post the slice of
oak planks a fence uses. Everything is two pixels to a texel or model unit.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow,
the same script generated art approach as the rest of the suite. Deterministic:
re-running produces identical bytes. Source pixels are read straight out of the
vanilla Minecraft jar (and the mod's own textures) and scaled nearest
neighbour, never smoothed.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""

import glob
import math
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "src/main/resources/assets/better-webs-justfatlard")
OUT = os.path.join(ASSETS, "icon.png")
STRAND = os.path.join(ASSETS, "textures/block/strand")

CLEAR = (0, 0, 0, 0)
_JAR = None


def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                row.append((out[i], out[i + 1], out[i + 2], 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                row.append((out[i], out[i], out[i], 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def scale(pixels, n):
    """Nearest neighbour only: these are pixel textures, never smooth them."""
    return [[px for px in row for _ in range(n)] for row in pixels for _ in range(n)]


def mod_texture(name):
    """One of the mod's strand textures."""
    with open(os.path.join(STRAND, name), "rb") as f:
        return decode_png(f.read())


def paste(canvas, sprite, left, top):
    """Lay a sprite on the canvas, its transparent pixels left out."""
    for y, row in enumerate(sprite):
        for x, px in enumerate(row):
            if px[3] > 0 and 0 <= top + y < len(canvas) and 0 <= left + x < len(canvas[0]):
                canvas[top + y][left + x] = px


def crop(pixels, left, top, width, height):
    return [row[left:left + width] for row in pixels[top:top + height]]


def solid(width, height, colour):
    return [[colour] * width for _ in range(height)]


def darken(pixels, f):
    return [[(int(c[0] * f), int(c[1] * f), int(c[2] * f), c[3]) for c in row] for row in pixels]


def outline(canvas, colour):
    """A one pixel rim round everything opaque, so a shape holds its edge when
    the mod menu draws the icon at 32px."""
    h, w = len(canvas), len(canvas[0])
    out = [row[:] for row in canvas]
    for y in range(h):
        for x in range(w):
            if canvas[y][x][3]:
                continue
            if any(0 <= y + dy < h and 0 <= x + dx < w and canvas[y + dy][x + dx][3]
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                out[y][x] = colour
    return out


def orb(width, height):
    """The mod's orb web for a width x height opening, its tiles laid back together."""
    canvas = solid(16 * width, 16 * height, CLEAR)
    for cx in range(width):
        for cy in range(height):
            paste(canvas, mod_texture("orb_%dx%d_%d_%d.png" % (width, height, cx, cy)), cx * 16, cy * 16)
    return canvas


# ---- the spider -------------------------------------------------------------------------------

# Vanilla's SpiderModel at rest: (pivot, box origin, box size, uv, (xRot, yRot, zRot)), model
# units, y running down and the spider facing -z.
QUARTER = math.pi / 4
EIGHTH = math.pi / 8
MIDDLE_ROLL = 0.58119464
SPIDER = [
    ((0, 15, -3), (-4, -4, -8), (8, 8, 8), (32, 4), (0, 0, 0)),     # head
    ((0, 15, 0), (-3, -3, -3), (6, 6, 6), (0, 0), (0, 0, 0)),       # neck
    ((0, 15, 9), (-5, -4, -6), (10, 8, 12), (0, 12), (0, 0, 0)),    # abdomen
]
for _z, _yaw, _roll in ((2, QUARTER, QUARTER), (1, EIGHTH, MIDDLE_ROLL),
                        (0, -EIGHTH, MIDDLE_ROLL), (-1, -QUARTER, QUARTER)):
    SPIDER.append(((-4, 15, _z), (-15, -1, -1), (16, 2, 2), (18, 0), (0, _yaw, -_roll)))
    SPIDER.append(((4, 15, _z), (-1, -1, -1), (16, 2, 2), (18, 0), (0, -_yaw, _roll)))


def rotate(p, rot):
    """ModelPart's rotationZYX: about x first, then y, then z."""
    x, y, z = p
    rx, ry, rz = rot
    c, s = math.cos(rx), math.sin(rx)
    y, z = y * c - z * s, y * s + z * c
    c, s = math.cos(ry), math.sin(ry)
    x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(rz), math.sin(rz)
    x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def box_faces(origin, size, uv):
    """Each face of a box-UV cube: its corners in the order its texture's
    top-left, top-right, bottom-right, bottom-left lie, the texture rectangle,
    and its outward normal."""
    x0, y0, z0 = origin
    w, h, d = size
    x1, y1, z1 = x0 + w, y0 + h, z0 + d
    u, v = uv
    return [
        ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (u + d, v + d, w, h), (0, 0, -1)),
        ([(x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)], (u + 2 * d + w, v + d, w, h), (0, 0, 1)),
        ([(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)], (u, v + d, d, h), (-1, 0, 0)),
        ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (u + d + w, v + d, d, h), (1, 0, 0)),
        ([(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)], (u + d, v, w, d), (0, -1, 0)),
        ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (u + d + w, v, w, d), (0, 1, 0)),
    ]


def light(normal):
    """Brightest from above, then from the front, as an inventory render is lit."""
    _, y, z = normal
    return (0.62 + 0.38 * max(0, -y) + 0.18 * max(0, -z)) * 1.25


def look(p, pitch):
    """Into the camera's frame: it looks at the spider's front from a little above."""
    x, y, z = p
    c, s = math.cos(pitch), math.sin(pitch)
    return (x, y * c - z * s, y * s + z * c)


def render_spider(n, pitch):
    """The spider at rest, n pixels to a model unit, cropped to itself."""
    skin = vanilla("entity/spider/spider.png")
    glow = vanilla("entity/spider/spider_eyes.png")
    quads = []
    for pivot, origin, size, uv, rot in SPIDER:
        for corners, rect, normal in box_faces(origin, size, uv):
            facing = rotate(normal, rot)
            if look(facing, pitch)[2] >= -1e-6:
                continue  # turned away from the camera
            points = []
            for corner in corners:
                p = rotate(corner, rot)
                points.append(look((p[0] + pivot[0], p[1] + pivot[1], p[2] + pivot[2]), pitch))
            quads.append((points, rect, light(facing)))
    xs = [p[0] for q in quads for p in q[0]]
    ys = [p[1] for q in quads for p in q[0]]
    left, top = math.floor(min(xs) * n), math.floor(min(ys) * n)
    width = math.ceil(max(xs) * n) - left
    height = math.ceil(max(ys) * n) - top
    image = solid(width, height, CLEAR)
    depth = [[1e9] * width for _ in range(height)]
    for points, rect, shade in quads:
        fu, fv, fw, fh = rect
        corners = [(x * n - left, y * n - top, z) for x, y, z in points]
        texels = [(fu, fv), (fu + fw, fv), (fu + fw, fv + fh), (fu, fv + fh)]
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            triangle(image, depth, (corners[a], corners[b], corners[c]),
                     (texels[a], texels[b], texels[c]), rect, skin, glow, shade)
    return image


def triangle(image, depth, corners, texels, rect, skin, glow, shade):
    """Fill one triangle, sampling the skin at each pixel's centre, nearest texel."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-9:
        return
    height, width = len(image), len(image[0])
    fu, fv, fw, fh = rect
    for py in range(max(0, math.floor(min(ay, by, cy))), min(height, math.ceil(max(ay, by, cy)) + 1)):
        for px in range(max(0, math.floor(min(ax, bx, cx))), min(width, math.ceil(max(ax, bx, cx)) + 1)):
            sx, sy = px + 0.5, py + 0.5
            l1 = ((by - cy) * (sx - cx) + (cx - bx) * (sy - cy)) / den
            l2 = ((cy - ay) * (sx - cx) + (ax - cx) * (sy - cy)) / den
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) < -1e-6:
                continue
            z = l1 * az + l2 * bz + l3 * cz
            if z >= depth[py][px]:
                continue
            u = l1 * texels[0][0] + l2 * texels[1][0] + l3 * texels[2][0]
            v = l1 * texels[0][1] + l2 * texels[1][1] + l3 * texels[2][1]
            tu = min(max(math.floor(u), fu), fu + fw - 1)
            tv = min(max(math.floor(v), fv), fv + fh - 1)
            texel = skin[tv][tu]
            if texel[3] == 0:
                continue
            if glow[tv][tu][3]:
                colour = glow[tv][tu][:3]
            else:
                colour = tuple(min(255, int(ch * shade)) for ch in texel[:3])
            image[py][px] = colour + (255,)
            depth[py][px] = z


# ---- the scene --------------------------------------------------------------------------------

N = 2                       # pixels to a texel, and to a model unit
DARK = (20, 18, 24, 255)    # the tunnel beyond
RIM = (8, 6, 10, 255)
WALL_W = 24                 # how much of the tunnel wall shows, left
BEAM_H = 24                 # the plank beam overhead
FLOOR_H = 8
WEB = 3                     # the orb's opening, blocks a side


def build_icon():
    canvas = solid(128, 128, DARK)
    planks = darken(vanilla("block/oak_planks.png"), 0.8)
    stone = darken(vanilla("block/stone.png"), 0.75)
    floor = darken(vanilla("block/stone.png"), 0.6)
    block = 16 * N
    # The beam: the underside rows of a plank block, across the top.
    rows = BEAM_H // N
    beam = scale(crop(planks, 0, 16 - rows, 16, rows), N)
    for x in range(0, 128, block):
        paste(canvas, beam, x, 0)
    # The tunnel wall down the left, and the floor along the bottom.
    for y in range(BEAM_H, 128, block):
        paste(canvas, crop(scale(stone, N), block - WALL_W, 0, WALL_W, block), 0, y)
    for x in range(0, 128, block):
        paste(canvas, crop(scale(floor, N), 0, 0, block, FLOOR_H), x, 128 - FLOOR_H)
    # The fence post on the right: the four-texel slice of planks a fence is cut from.
    web_size = 16 * WEB * N
    post = scale(crop(planks, 6, 0, 4, 16), N)
    for y in range(BEAM_H, 128, block):
        paste(canvas, post, WALL_W + web_size, y)
    # The web strung across the gap, wall to post, beam to floor.
    paste(canvas, scale(orb(WEB, WEB), N), WALL_W, BEAM_H)
    # The spider in the middle of it, rimmed so it holds against the silk.
    spider = render_spider(N, 0.5)
    layer = solid(128, 128, CLEAR)
    paste(layer, spider, WALL_W + web_size // 2 - len(spider[0]) // 2,
          BEAM_H + web_size // 2 + 12 - len(spider) // 2)
    paste(canvas, outline(layer, RIM), 0, 0)
    return canvas


if __name__ == "__main__":
    icon = build_icon()
    assert len(icon) == 128 and len(icon[0]) == 128, "mod menu icons are 128x128"
    write_png(OUT, icon)
