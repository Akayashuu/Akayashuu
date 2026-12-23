# How this profile is built

Every image of the profile README is drawn by the scripts in this folder, in two skins taken from
[ii-themes](https://github.com/Akayashuu/ii-themes): `grok` and `singularity`.

| To change | Edit |
|---|---|
| the texts, projects and links | [data/profile.toml](../data/profile.toml) |
| the colours, or add a skin | [data/skins.toml](../data/skins.toml) |
| the characters | [data/sprites.toml](../data/sprites.toml) |
| the portrait of Ganyu | [data/ganyu.png](../data/ganyu.png), 40 by 45 pixels |
| the planets | [bodies.py](bodies.py) |

Then redraw the images, with ii-themes cloned next to this repository:

```sh
pip install -r tools/requirements.txt
python tools/build.py art ../ii-themes/docs/gallery
```

Every three hours the [Refresh](../.github/workflows/refresh.yml) workflow runs
`python tools/build.py refresh`: it fetches the counters and draws one of the skins at random.
`readme.md` is generated, so edit the data and not the file.
