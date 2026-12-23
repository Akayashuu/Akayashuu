import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

DATA = Path(__file__).resolve().parent.parent / "data"
GLYPHS = [bytes.fromhex(line) for line in (DATA / "font.txt").read_text().split()]
DOT = b"\x08"
SPACE = bytes(3)
LUMINANCE = np.array([0.3, 0.59, 0.11])
OUTLINE = [(dx, dy) for dx in range(-1, 3) for dy in range(-1, 3)]


def load(name):
    return tomllib.loads((DATA / name).read_text())


SPRITES = {name: [frame.splitlines() for frame in frames] for name, frames in load("sprites.toml").items()}


def columns_of(character):
    if character == " ":
        return SPACE
    if character == "·":
        return DOT
    columns = GLYPHS[ord(character) - ord(" ")]
    return columns if character.isdigit() else columns.strip(b"\0")


def text_width(value, scale=1, gap=None):
    gap = scale if gap is None else gap
    return sum(len(columns_of(character)) * scale + gap for character in value) - gap


def drained(pixels, pallor):
    grey = np.clip(pixels @ LUMINANCE * 0.85 + 38, 0, 255)[..., None]
    return (pixels + (grey - pixels) * pallor).astype(np.uint8)


def portrait(name, pallor):
    picture = np.asarray(Image.open(DATA / name).convert("RGBA"))
    return drained(picture[..., :3], pallor), picture[..., 3] > 0


def rgb(colour):
    return tuple(bytes.fromhex(colour[1:]))


class Canvas:
    def __init__(self, pixels):
        self.pixels = pixels
        self.height, self.width = pixels.shape[:2]

    @classmethod
    def filled(cls, width, height, colour):
        return cls(np.full((height, width, 3), rgb(colour), np.uint8))

    def rect(self, x, y, width, height, colour):
        self.pixels[max(0, y) : max(0, y + height), max(0, x) : max(0, x + width)] = rgb(colour)

    def frame(self, x, y, width, height, colour):
        self.rect(x + 1, y, width - 2, 1, colour)
        self.rect(x + 1, y + height - 1, width - 2, 1, colour)
        self.rect(x, y + 1, 1, height - 2, colour)
        self.rect(x + width - 1, y + 1, 1, height - 2, colour)

    def text(self, x, y, value, colour, scale=1, align="left", gap=None, room=None):
        width = text_width(value, scale, gap)
        if width > (room or self.width):
            raise ValueError(f'"{value}" is {width} pixels wide, there is room for {room or self.width}')
        x -= {"left": 0, "right": width, "centre": width // 2}[align]
        for character in value:
            for column in columns_of(character):
                for row in range(8):
                    if column >> row & 1:
                        self.rect(x, y + row * scale, scale, scale, colour)
                x += scale
            x += scale if gap is None else gap

    def outlined(self, x, y, value, colour, shade, scale):
        for dx, dy in OUTLINE:
            self.text(x + dx, y + dy, value, shade, scale)
        self.text(x, y, value, colour, scale)

    def sprite(self, x, y, rows, palette):
        for down, row in enumerate(rows):
            for right, key in enumerate(row):
                if key in palette:
                    self.rect(x + right, y + down, 1, 1, palette[key])

    def paste(self, x, y, pixels, visible):
        height, width = visible.shape
        self.pixels[y : y + height, x : x + width][visible] = pixels[visible]

    def image(self, scale):
        return Image.fromarray(self.pixels).resize((self.width * scale, self.height * scale), Image.Resampling.NEAREST)
