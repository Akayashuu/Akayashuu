import numpy as np

from black_hole import bayer

TAU = 2 * np.pi
SIZE = 38
DITHER = bayer(SIZE, SIZE)
YS, XS = np.mgrid[0:SIZE, 0:SIZE] + 0.5


def blank():
    return np.full((SIZE, SIZE), -1.0)


def globe(tones, centre, radius, surface, light=(-0.55, -0.5, 0.67)):
    x, y = (XS - centre[0]) / radius, (YS - centre[1]) / radius
    inside = x * x + y * y < 1
    z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    shade = np.clip(x * light[0] + y * light[1] + z * light[2], 0, 1)
    albedo = surface(np.arctan2(x, z), y, x)
    tones[inside] = (0.08 + 0.92 * shade * albedo)[inside]


def craters(turn):
    pits = [(0.3, -0.3, 0.3), (2.2, 0.25, 0.36), (4.0, -0.45, 0.24), (5.2, 0.4, 0.28), (1.2, 0.6, 0.2), (3.2, -0.05, 0.18)]

    def surface(lon, lat, _):
        albedo = np.full(lon.shape, 0.95)
        for at, height, size in pits:
            away = np.hypot((lon + turn * TAU - at + np.pi) % TAU - np.pi, (lat - height) * 1.3)
            albedo[away < size] = 0.45
            albedo[(away >= size) & (away < size + 0.09)] = 1.15
        return albedo

    return surface


def moon(turn):
    tones = blank()
    globe(tones, (19, 19), 13, craters(turn))
    return tones


def ringed(turn):
    tones = blank()
    globe(tones, (19, 19), 10, lambda lon, lat, _: 0.7 + 0.3 * np.sign(np.sin(lat * 11 + np.sin(lon + turn * TAU) * 0.7)))
    x, y = XS - 19, YS - 19
    along, across = x * 0.95 - y * 0.31, x * 0.31 + y * 0.95
    span = np.hypot(along, across * 3.6)
    ring = (span > 13.5) & (span < 18.5) & ~((span > 15.6) & (span < 16.4))
    front = ring & ((across > 0) | (np.hypot(x, y) > 10))
    tones[front] = (0.62 + 0.3 * np.cos(np.arctan2(across * 3.6, along) - turn * TAU))[front]
    return tones


def pulse(turn):
    tones = blank()
    heights = np.array([3, 6, 4, 9, 7, 12, 8, 14, 11, 17, 13, 20])
    for index, height in enumerate(heights):
        lift = height + 2.5 * np.sin(turn * TAU + index * 0.9)
        column = (XS > 2 + index * 3) & (XS < 4 + index * 3)
        tones[column & (YS > 32 - lift) & (YS < 33)] = 0.45 + 0.05 * index
    tones[(YS > 34) & (YS < 35) & (XS > 2) & (XS < 37)] = 0.4
    return tones


def seam(turn):
    tones = blank()
    globe(tones, (9, 27), 8, craters(turn))
    globe(tones, (29, 10), 7, lambda lon, lat, _: np.where(np.sin(lon * 3 + turn * TAU) > 0, 1.0, 0.55))
    for part in (np.arange(4) + turn * 4 % 1) / 4:
        x, y = int(14.5 + 9 * part), int(21.5 - 7 * part)
        tones[y : y + 2, x : x + 2] = 0.95
    return tones


def eye(turn):
    tones = blank()
    look = 0.45 * np.sin(turn * TAU)
    slit = 0.05 if abs(turn - 0.5) < 0.03 else 0.62

    def surface(lon, lat, x):
        iris = np.hypot(x - look, lat)
        albedo = np.where(iris < 0.62, 0.55, 1.0)
        albedo = np.where((iris >= 0.56) & (iris < 0.68), 0.15, albedo)
        return np.where(((x - look) / 0.17) ** 2 + (lat / slit) ** 2 < 1, 0.0, albedo)

    globe(tones, (19, 19), 14, surface, (-0.3, -0.4, 0.87))
    return tones


def convoy(turn):
    tones = blank()
    globe(tones, (19, 19), 8, craters(turn))
    for index in range(3):
        angle = turn * TAU + index * TAU / 3
        x, y = 19 + 16 * np.cos(angle), 19 + 6 * np.sin(angle) + 5 * np.cos(angle)
        if np.sin(angle) < 0 and np.hypot(x - 19, y - 19) < 8:
            continue
        tones[int(y) - 1 : int(y) + 2, int(x) - 1 : int(x) + 2] = 1.0
    return tones


def block(turn):
    tones = blank()
    spin = turn * TAU / 4 + 1.0
    corners = [(np.cos(spin + k * TAU / 4), np.sin(spin + k * TAU / 4)) for k in range(4)]
    points = [(19 + 13 * x, 12 + 5 * z, z) for x, z in corners]

    def fill(shape, tone):
        inside = np.ones(XS.shape, bool)
        for (ax, ay), (bx, by) in zip(shape, shape[1:] + shape[:1]):
            inside &= (bx - ax) * (YS - ay) - (by - ay) * (XS - ax) >= 0
        tones[inside] = tone

    for start, end in zip(points, points[1:] + points[:1]):
        if start[0] > end[0]:
            light = 0.25 + 0.5 * (19 + 13 - (start[0] + end[0]) / 2) / 26
            fill([end[:2], start[:2], (start[0], start[1] + 16), (end[0], end[1] + 16)], light)
    fill([p[:2] for p in points], 1.0)
    tones[(tones >= 0) & (tones < 0.9)] *= 0.8
    return tones


def capsule(turn):
    tones = blank()
    tilt = 0.35 * np.sin(turn * TAU)

    def surface(lon, lat, x):
        y = lat * np.cos(tilt) + x * np.sin(tilt)
        side = x * np.cos(tilt) - lat * np.sin(tilt)
        button = np.hypot(side, y)
        albedo = np.where(y < 0, 0.5, 1.0)
        albedo = np.where(np.abs(y) < 0.1, 0.0, albedo)
        return np.where(button < 0.16, 1.2, np.where(button < 0.28, 0.0, albedo))

    globe(tones, (19 + 2 * np.sin(turn * TAU), 19), 13, surface, (-0.35, -0.45, 0.82))
    return tones


def shaded(tones, dither, ramp):
    return ramp[np.floor(np.clip(tones, 0, 0.999) * (len(ramp) - 1) + dither).astype(int)]


def paint(canvas, x, y, tones, ramp):
    seen = tones >= 0
    canvas.pixels[y : y + SIZE, x : x + SIZE][seen] = shaded(tones, DITHER, ramp)[seen]


CELESTIAL = {body.__name__: body for body in (ringed, pulse, seam, eye, convoy, block, capsule)}
