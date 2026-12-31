"""Render the web development scene at the shape of a phone.

python wallpaper.py neon                      # looping MP4, 1080x2400
python wallpaper.py neon --size 1320x2868 --still 9.4
"""
import argparse
import pathlib

import numpy as np
from PIL import Image

from engine import renderer
from engine.export import Mp4
from episodes.webdev import THEMES, WebDev


class PhoneStudio(renderer.Studio):
    """The same engine, in any size, with words chosen by the episode."""

    def __init__(self, episode, width, height):
        renderer.WIDTH, renderer.HEIGHT = width, height
        focal = 960 / np.tan(np.radians(26) / 2) * width / 1080
        episode.fov = np.degrees(2 * np.arctan(height / 2 / focal))
        episode.cell, episode.tall = width / 216, height
        super().__init__(episode)

    def typeset(self):
        super().typeset()
        self.episode.letters(self.chars)
        for i, part in enumerate(self.episode.parts):
            if part.name in self.episode.ghosts():
                self.vertex_birth[self.vertex_part == i] = 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("theme", choices=THEMES)
    ap.add_argument("--size", default="1080x2400")
    ap.add_argument("--still", type=float, nargs="+")
    ap.add_argument("--frames", help="only frames A:B, for parallel work")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--out", default="out")
    args = ap.parse_args()
    width, height = map(int, args.size.split("x"))
    studio = PhoneStudio(WebDev(args.theme), width, height)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.still:
        for t in args.still:
            image = Image.frombytes("RGB", (width, height),
                                    studio.render_frame(round(t * 30)))
            image.save(out / f"webdev_{args.theme}_{args.size}_{t:05.2f}.png")
        return
    a, b, tag = 0, studio.timeline.frames, ""
    if args.frames:
        a, b = map(int, args.frames.split(":"))
        tag = f"_{a:04d}"
    path = out / f"webdev_{args.theme}{tag}.mp4"
    video = Mp4(path, width, height, 30, args.crf)
    for frame in range(a, b):
        video.write(studio.render_frame(frame))
    video.close()
    print(path)


if __name__ == "__main__":
    main()
