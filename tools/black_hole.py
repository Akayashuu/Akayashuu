import numpy as np

INNER, OUTER, CREST = 2.7, 9.6, 7.0


def smooth(low, high, value):
    part = np.clip((value - low) / (high - low), 0, 1)
    return part * part * (3 - 2 * part)


def mix(start, end, part):
    return start + (end - start) * part


def scatter(x, y):
    q = [np.modf(np.abs(v) * 0.1031)[0] for v in (x, y, x)]
    push = q[0] * (q[1] + 33.33) + q[1] * (q[2] + 33.33) + q[2] * (q[0] + 33.33)
    q = [v + push for v in q]
    return np.modf((q[0] + q[1]) * q[2])[0]


def bayer(width, height):
    order = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    return (np.tile(order, (height // 4 + 1, width // 4 + 1))[:height, :width] + 0.5) / 16


FIRE = np.array([[0.16, 0.02, 0.01], [0.72, 0.17, 0.05], [1.0, 0.56, 0.22], [1.0, 0.86, 0.62], [1.0, 0.98, 0.94]])
FIRE_STEPS = ((0.0, 0.35), (0.3, 0.62), (0.58, 0.85), (0.82, 1.1))


def blaze(warmth):
    tone = np.broadcast_to(FIRE[0], warmth.shape + (3,))
    for (low, high), end in zip(FIRE_STEPS, FIRE[1:]):
        tone = mix(tone, end, smooth(low, high, warmth)[..., None])
    return tone


class BlackHole:
    def __init__(self, width, height, centre, girth, lean=0.2, pallor=1.0):
        self.shape = (height, width)
        self.girth, self.pallor = girth, pallor
        self.dither = bayer(width, height)
        ys, xs = np.mgrid[0:height, 0:width].astype(float)
        self.cells = xs, ys
        raw_x, raw_y = (xs + 0.5 - centre[0]) / girth, -(ys + 0.5 - centre[1]) / girth
        self.px = raw_x * np.cos(lean) + raw_y * np.sin(lean)
        self.py = raw_y * np.cos(lean) - raw_x * np.sin(lean)
        self.reach = np.hypot(self.px, self.py)
        self.trace()

    def trace(self):
        rise = 0.17
        forward = np.array([0, -np.sin(rise), np.cos(rise)])
        upward = np.array([0, np.cos(rise), np.sin(rise)])
        place = np.stack([self.px * 2.6, np.zeros_like(self.px), np.zeros_like(self.px)], -1)
        place = place + upward * (self.py * 2.6)[..., None] - forward * 15.0
        heading = np.broadcast_to(forward, place.shape).copy()
        momentum = (np.cross(place, heading) ** 2).sum(-1)
        alive = self.reach < 5.2
        self.fallen = np.zeros(self.shape, bool)
        self.hits = []
        for _ in range(110):
            radius = np.linalg.norm(place, axis=-1)
            self.fallen |= alive & (radius < 1.02)
            alive &= ~(radius < 1.02)
            alive &= ~((radius > 15.5) & ((place * heading).sum(-1) > 0))
            stride = np.clip(radius * 0.1, 0.07, 1.1)[..., None]
            heading += np.where(alive[..., None], -1.5 * momentum[..., None] * place / radius[..., None] ** 5 * stride, 0)
            ahead = place + heading * stride
            crossed = alive & (place[..., 1] * ahead[..., 1] < 0)
            if crossed.any():
                a, b = place[crossed], ahead[crossed]
                hit = a + (b - a) * (a[:, 1] / (a[:, 1] - b[:, 1]))[:, None]
                span = np.hypot(hit[:, 0], hit[:, 2])
                self.hits.append((crossed, hit, span, np.arctan2(hit[:, 2], hit[:, 0])))
            place = np.where(alive[..., None], ahead, place)

    @staticmethod
    def lane(ring, angle, phase):
        radius = np.maximum(INNER, ring / 5)
        turns = (angle / (2 * np.pi) + phase * 0.55 / radius**1.5 + scatter(ring, 3.0 + 0 * ring)) % 1
        start = np.floor(turns * 14)
        return mix(scatter(ring, start), scatter(ring, (start + 1) % 14), smooth(0, 1, turns * 14 - start))

    def weave(self, radius, angle, phase):
        ring = np.floor(radius * 5)
        return mix(self.lane(ring, angle, phase), self.lane(ring + 1, angle, phase), radius * 5 - ring)

    def frame(self, turn, journey=7.0):
        colour, veil = np.zeros(self.shape + (3,)), np.ones(self.shape)
        for mask, hit, radius, angle in self.hits:
            weave = mix(self.weave(radius, angle, (turn + 1) * journey), self.weave(radius, angle, turn * journey), turn)
            body = smooth(INNER, INNER + 0.7, radius) * (1 - smooth(CREST, OUTER, radius))
            near = 1 - smooth(-2.5, 0.5, hit[:, 2])
            crest = np.exp(-(((radius - CREST) * mix(2.6, 1.5, near)) ** 2)) * mix(1, 0.16, near)
            core = np.exp(-(((radius - INNER - 0.9) * 0.75) ** 2))
            warmth = (0.4 + weave * 0.36 + core * mix(0.3, 0.42, near) + near * 0.16 + crest * 0.62) * (1 - 0.12 * hit[:, 0] / OUTER) * 0.96
            cover = np.clip(body * (0.55 + weave * 0.5) * mix(1, 1 - smooth(5.5, 9, radius) * 0.7, near) + crest * 0.8, 0, 1)
            cover = cover * (radius > INNER) * (radius < OUTER)
            glow = blaze(warmth * mix(0.45, 1, smooth(0, 0.5, body + crest)))
            colour[mask] += glow * (cover * veil[mask])[:, None]
            veil[mask] *= 1 - cover
        colour += self.sky(turn) * (veil * ~self.fallen * mix(0.3, 1, smooth(1, 1.75, self.reach)))[..., None]
        ring = np.exp(-(((self.reach - 1) * self.girth * 0.75) ** 2))
        colour += np.array([1, 0.82, 0.62]) * (ring * 0.75)[..., None]
        flare = np.exp(-((self.py * 3.4) ** 2)) * np.exp(-(((np.abs(self.px) - 1.08) * 2.6) ** 2))
        colour += np.array([1, 0.62, 0.42]) * (flare * 0.5 * smooth(0.93, 1.03, self.reach))[..., None]
        grey = colour @ np.array([0.42, 0.42, 0.16])
        colour = mix(colour, (grey * 1.12)[..., None], self.pallor)
        colour /= np.maximum(1, mix(1, colour.max(-1), 0.6))[..., None]
        colour = np.floor(np.clip(colour, 0, 1) * 11 + self.dither[..., None]) / 11
        return (np.clip(colour, 0, 1) * 255).astype(np.uint8)

    def sky(self, turn):
        xs, ys = self.cells
        seed = scatter(xs, ys)
        twinkle = 0.6 + 0.4 * np.sin(2 * np.pi * (turn * np.floor(1 + seed * 7919 % 3) + seed * 977))
        shine = (seed > 0.9955) * twinkle * (0.35 + scatter(xs + 5, ys + 5) * 0.8)
        haze = np.exp(-np.maximum(0, self.reach * 0.8 - 1.2) * 1.25) * 0.16
        return shine[..., None] * np.array([0.8, 0.86, 0.9]) + haze[..., None] * np.array([1.0, 0.3, 0.1])
