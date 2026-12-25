import argparse
import random
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import stats
from panels import Panels
from pixels import load
from readme import alone, compose, slug

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "readme.md"
FRAME_MILLISECONDS = 80
LOSSLESS = {"lossless": True, "quality": 60, "method": 4}
PHOTOGRAPHIC = {"quality": 82, "method": 4}


def save(skin, name, frames, encoding=LOSSLESS):
    path = ASSETS / skin / f"{name}.webp"
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=FRAME_MILLISECONDS, loop=0, **encoding)


def render_art(skin, panels, profile, gallery):
    save(skin, "hero", panels.hero(profile))
    save(skin, "heading-projects", panels.heading("Projects", f"{len(profile['projects'])} in orbit"))
    save(skin, "heading-open-source", panels.heading("Open source", "take them"))
    save(skin, "landing", panels.landing(profile["farewell"]))
    for index, project in enumerate(profile["projects"]):
        save(skin, f"project-{slug(project['name'])}", panels.project(project, index % 2))
    for index, tool in enumerate(profile["tools"]):
        save(skin, f"tool-{slug(tool['name'])}", panels.tool(tool, index % 2, alone(profile["tools"], index)))
    for contact in profile["contacts"]:
        save(skin, f"contact-{slug(contact['name'])}", panels.contact(contact, len(profile["contacts"])))
    own_first = sorted(gallery, key=lambda path: (path.stem != skin, path.stem))
    save(skin, "showcase", panels.showcase(profile["showcase"], own_first), PHOTOGRAPHIC)


def render(skin, palette, profile, counters, gallery):
    panels = Panels(palette)
    save(skin, "telemetry", panels.telemetry(counters))
    if gallery:
        render_art(skin, panels, profile, gallery)


def arguments():
    parser = argparse.ArgumentParser(description="Builds the images and the README of the profile.")
    commands = parser.add_subparsers(dest="command", required=True)
    art = commands.add_parser("art", help="redraw every image")
    art.add_argument("gallery", type=Path, help="the docs/gallery folder of ii-themes")
    commands.add_parser("refresh", help="fetch the counters and draw a skin at random")
    return parser.parse_args()


def main():
    chosen = arguments()
    profile, skins = load("profile.toml"), load("skins.toml")
    counters = stats.refreshed() if chosen.command == "refresh" else stats.cached()
    gallery = []
    if chosen.command == "art":
        gallery = list(chosen.gallery.glob("*.webp"))
        if not gallery:
            raise SystemExit(f"no theme in {chosen.gallery}")
        shutil.rmtree(ASSETS, ignore_errors=True)
    with ProcessPoolExecutor(len(skins)) as pool:
        for job in [pool.submit(render, name, palette, profile, counters, gallery) for name, palette in skins.items()]:
            job.result()
    README.write_text(compose(random.choice(list(skins)), profile, counters))


if __name__ == "__main__":
    main()
