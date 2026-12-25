import math

import numpy as np
from PIL import Image, ImageSequence

import bodies
from black_hole import BlackHole, bayer, scatter
from pixels import SPRITES, Canvas, portrait, rgb, text_width

WIDTH = 320
HALF = WIDTH // 2
SCALE = 4
FRAMES = 48
PORTRAIT_HEIGHT = 44
PETALS = [(4, 0.0), (32, 0.35), (34, 0.75)]
COUNTERS = [("commits", "Commits"), ("prs", "PRs"), ("issues", "Issues"), ("contributed", "Repos a year")]
SCREEN = (164, 6, 144, 81)
SCREEN_FRAMES = 9


def turns(count=FRAMES):
    return [index / count for index in range(count)]


def sway(turn):
    return math.sin(turn * math.tau)


class Panels:
    def __init__(self, skin):
        self.skin = skin
        self.ramp = np.array([rgb(colour) for colour in skin["ramp"]], np.uint8)

    def canvas(self, width, height):
        return Canvas.filled(width, height, self.skin["card"])

    def card(self, width, height, left=4, right=4):
        canvas = self.canvas(width, height)
        canvas.frame(left, 2, width - left - right, height - 4, self.skin["edge"])
        return canvas

    def tile(self, side, height):
        return self.card(HALF, height, *((4, 2) if side == 0 else (2, 4))), (4, 2)[side]

    def hero(self, profile):
        hole = BlackHole(WIDTH, 164, (226, 62), 25, pallor=self.skin["pallor"])
        return [self.hero_frame(profile, hole.frame(turn), turn).image(SCALE) for turn in turns()]

    def hero_frame(self, profile, sky, turn):
        canvas, skin = Canvas(sky), self.skin
        self.comet(canvas, turn)
        bodies.paint(canvas, 14, 14, bodies.moon(turn), self.ramp)
        canvas.sprite(92, 46 + round(3 * sway(turn)), SPRITES["astronaut"][int(turn * 8) % 2], skin["crew"])
        canvas.outlined(12, 104, profile["name"].upper(), skin["ink"], skin["card"], 3)
        canvas.text(12, 131, profile["motto"], skin["text"])
        if turn * 4 % 1 < 0.6:
            canvas.rect(15 + text_width(profile["motto"]), 131, 4, 7, skin["ink"])
        canvas.text(12, 149, profile["stack"], skin["dim"])
        canvas.text(WIDTH - 12, 149, profile["place"], skin["dim"], align="right")
        return canvas

    def comet(self, canvas, turn):
        flight = (turn - 0.55) / 0.3
        if not 0 <= flight <= 1:
            return
        x, y = 112 + flight * 70, flight * 54
        for step in range(16):
            tone = self.ramp[max(1, len(self.ramp) - 1 - step // 3)]
            canvas.pixels[max(0, int(y - step * 0.75)), int(x - step)] = tone

    def telemetry(self, stats):
        canvas, skin = self.card(WIDTH, 40), self.skin
        for index, (key, label) in enumerate(COUNTERS):
            left = 4 + index * 78
            if index:
                canvas.rect(left, 8, 1, 24, skin["edge"])
            canvas.text(left + 39, 9, f"{stats[key]:,}".replace(",", " "), skin["ink"], 2, "centre", room=74)
            canvas.text(left + 39, 26, label, skin["dim"], align="centre", room=74)
        return [canvas.image(SCALE)]

    def heading(self, title, note):
        canvas, skin = self.canvas(WIDTH, 24), self.skin
        canvas.text(8, 11, title, skin["ink"])
        canvas.text(WIDTH - 8, 11, note, skin["dim"], align="right")
        for x in range(14 + text_width(title), WIDTH - 14 - text_width(note), 4):
            canvas.rect(x, 14, 1, 1, skin["edge"])
        return [canvas.image(SCALE)]

    def project(self, project, side):
        draw = self.sitter(project["portrait"]) if "portrait" in project else self.planet(project["body"])
        return [self.project_frame(project, side, turn, draw).image(SCALE) for turn in turns()]

    def project_frame(self, project, side, turn, draw):
        canvas, left = self.tile(side, 50)
        draw(canvas, left, turn)
        canvas.text(left + 45, 7, project["name"], self.skin["ink"], 2, gap=1, room=107)
        for row, line in enumerate(project["lines"]):
            canvas.text(left + 45, 26 + row * 10, line, self.skin["text"], room=107)
        return canvas

    def planet(self, body):
        def draw(canvas, left, turn):
            bodies.paint(canvas, left + 4, 6, bodies.CELESTIAL[body](turn), self.ramp)

        return draw

    def sitter(self, name):
        pixels, visible = portrait(name, self.skin["pallor"])

        def draw(canvas, left, turn):
            breath = int(sway(turn) > 0)
            window = slice(breath, breath + PORTRAIT_HEIGHT)
            canvas.paste(left + 1, 3, pixels[window], visible[window])
            canvas.rect(left + 41, 3, 1, PORTRAIT_HEIGHT, self.skin["edge"])
            self.petals(canvas, left, turn)

        return draw

    def petals(self, canvas, left, turn):
        for x, delay in PETALS:
            fall = (turn + delay) % 1
            drift = round(3 * sway(fall))
            canvas.rect(left + x + drift, 3 + int(fall * (PORTRAIT_HEIGHT - 1)), 2, 2, self.skin["petal"])

    def showcase(self, showcase, gallery):
        frames = []
        for path in gallery:
            with Image.open(path) as movie:
                shots = [shot.convert("RGB") for shot in ImageSequence.Iterator(movie)]
            backdrop = self.showcase_card(showcase, len(gallery), path.stem).image(SCALE)
            frames += [self.on_screen(backdrop, shots[index * 2 % len(shots)]) for index in range(SCREEN_FRAMES)]
        return frames

    def showcase_card(self, showcase, count, theme):
        canvas, skin = self.card(WIDTH, 94), self.skin
        canvas.text(14, 12, showcase["name"], skin["ink"], 2)
        for row, line in enumerate(showcase["lines"]):
            canvas.text(14, 34 + row * 10, line.format(count=count), skin["text"], room=144)
        canvas.rect(14, 78, 5, 5, skin["ink"])
        canvas.text(24, 77, theme, skin["dim"], room=134)
        return canvas

    @staticmethod
    def on_screen(backdrop, shot):
        x, y, width, height = (side * SCALE for side in SCREEN)
        frame = backdrop.copy()
        frame.paste(shot.resize((width, height), Image.Resampling.LANCZOS), (x, y))
        return frame

    def tool(self, tool, side, alone=False):
        canvas, left = (self.card(WIDTH, 30), 4) if alone else self.tile(side, 30)
        canvas.text(left + 8, 7, tool["name"], self.skin["ink"], room=138)
        canvas.text(left + 8, 17, tool["line"], self.skin["dim"], room=138)
        return [canvas.image(SCALE)]

    def landing(self, farewell):
        ground = self.lunar_ground(72)
        return [self.landing_frame(farewell, ground, turn).image(SCALE) for turn in turns()]

    def lunar_ground(self, height):
        canvas = self.canvas(WIDTH, height)
        ys, xs = np.mgrid[0:height, 0:WIDTH].astype(float)
        canvas.pixels[scatter(xs + 400, ys + 90) > 0.996] = rgb(self.skin["dim"])
        horizon = 54 + 3 * np.sin(xs / 31) + 1.5 * np.sin(xs / 9)
        rocks = scatter(np.floor(xs / 5), np.floor(ys / 2)) > 0.8
        soil = ys > horizon
        tones = 0.75 - (ys - horizon) / 26 - 0.35 * rocks
        canvas.pixels[soil] = bodies.shaded(tones, bayer(WIDTH, height), self.ramp)[soil]
        return canvas.pixels

    def landing_frame(self, farewell, ground, turn):
        canvas = Canvas(ground.copy())
        height = round(26 + 6 * math.cos(turn * math.tau))
        canvas.sprite(248, height, SPRITES["lander"][0], self.skin["crew"])
        canvas.text(12, 18, farewell, self.skin["ink"])
        return canvas

    def contact(self, contact, count):
        width = WIDTH // count
        canvas = self.card(width, 26, 2, 2)
        canvas.text(width // 2, 9, contact["name"], self.skin["ink"], align="centre", room=width - 8)
        return [canvas.image(SCALE)]
