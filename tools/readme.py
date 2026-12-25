import re
from html import escape


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def alone(tiles, index):
    return index % 2 == 0 and index == len(tiles) - 1


def image(skin, name, width, alt, url=None):
    tag = f'<img src="assets/{skin}/{name}.webp" width="{width}%" align="top" alt="{escape(alt)}" />'
    return f'<a href="{escape(url)}">{tag}</a>' if url else tag


def compose(skin, profile, stats):
    showcase, contacts = profile["showcase"], profile["contacts"]
    counters = f"{stats['commits']:,} commits, {stats['prs']:,} pull requests, {stats['issues']:,} issues, {stats['contributed']} repositories contributed to in a year"
    images = [
        image(skin, "hero", 100, f"{profile['name']}. {profile['motto']}. {profile['stack']}. {profile['place']}."),
        image(skin, "telemetry", 100, counters),
        image(skin, "heading-projects", 100, "Projects"),
        *(image(skin, f"project-{slug(p['name'])}", 50, f"{p['name']}: {' '.join(p['lines'])}", p["url"]) for p in profile["projects"]),
        image(skin, "heading-open-source", 100, "Open source"),
        image(skin, "showcase", 100, f"{showcase['name']}: animated themes for the ii shell on Hyprland", showcase["url"]),
        *(image(skin, f"tool-{slug(t['name'])}", 100 if alone(profile["tools"], index) else 50, f"{t['name']}: {t['line']}", t["url"]) for index, t in enumerate(profile["tools"])),
        image(skin, "landing", 100, profile["farewell"]),
        *(image(skin, f"contact-{slug(c['name'])}", 100 // len(contacts), c["name"], c["url"]) for c in contacts),
    ]
    return f'<div align="center">\n\n{"".join(images)}\n\n</div>\n'
