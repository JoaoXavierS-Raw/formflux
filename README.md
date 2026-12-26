# FORM//FLUX

Python code that types itself into animated 3D sculptures (1080x1920, 30 FPS, 15 or 20 s).
Every character you see is a real character of the code that draws it.

![The four sculptures: rose, butterfly, watch, cherry tree](preview.jpg)

## Requirements

A Mac (made and tested on Apple Silicon) and [uv](https://docs.astral.sh/uv/), which installs
Python 3.12 for you. ffmpeg comes with the dependencies.

Not tested on Windows or Linux. The font is macOS's Menlo, so there you would at least have to
change `FONT` in `engine/glyphs.py` to a monospaced font you have. A GPU with OpenGL 4.1 is needed.

## Install

    git clone https://github.com/Sxnjiq/formflux.git
    cd formflux
    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt

## Render

    .venv/bin/python render.py rose            # out/formflux_rose.mp4
    .venv/bin/python render.py butterfly
    .venv/bin/python render.py watch
    .venv/bin/python render.py cherry          # OBJECT_001, 20 s
    .venv/bin/python render.py rose --still 9.5 12    # PNG frames for a quick look

The videos have no sound.

## Engine (never changes between episodes)

| File | Role |
|---|---|
| `engine/geometry.py` | Curved sheets, tubes, ellipsoids, normals, curvature |
| `engine/sampling.py` | Lays rows of text over the surfaces |
| `engine/glyphs.py` | Font atlas, GPU instancing, per-character shading |
| `engine/particles.py` | Flight of the characters, detachment |
| `engine/camera.py`, `engine/lighting.py` | Camera, key/rim light, shadows, occlusion |
| `engine/quotes.py` | The lines of code the characters come from |
| `engine/pixels.py` | Optional pixel-art layers behind the sculpture: palettes, dithering |
| `engine/timeline.py` | Which function is quoted, and when |
| `engine/renderer.py`, `engine/export.py` | Frame pipeline, bloom, H.264 |

## New episode

Copy `episodes/butterfly.py`, then register the class in `EPISODES` in `render.py`.
An episode defines: `parts`, `palette`, `cues()`, `pose(t)`, `births()`, `tones()`, `camera(t)`.

Options for an object that is complete from the first frame (see `episodes/cherry.py`):
`formed = True`, `Part(single=True)` for one character per petal or star, `finish()` for live
brightness. The tree's shape is the `seed` of
`generate_cherry_tree()`; the number of falling petals is `self.grip` in `plant()`.

Other options: `tint()` changes each character's colour live, and `settle` delays the moment a new
surface starts hiding what is behind it. For a pixel-art background, `backdrop()` returns a list of
`(image, x, y)` layers, drawn back to front as squares of `cell` pixels. In `chars`, `█` gives a
solid square instead of a character.

## License

MIT, see [LICENSE](LICENSE): use it, change it, share it, and keep the copyright notice.
