"""FORM//FLUX for phones: a laptop writing a web page, under a big </>.

Everything repeats exactly every LOOP seconds, so the video can play
forever as a live wallpaper. Colours come from THEMES.
"""
import re

import numpy as np

from engine.episode import Episode
from engine.geometry import Part, lerp, rotate, smooth, tube, unit
from engine.glyphs import layer
from engine.lighting import Lights
from engine.pixels import dither, hexes
from engine.timeline import Cue

LOOP = 12.0
TAU = 2 * np.pi
CODE = '''<!DOCTYPE html>
<main class="app">
  <h1>Hello, world!</h1>
  <Button onClick={deploy}>
    Deploy
  </Button>
</main>

const deploy = async () => {
  await build("web");
  return "online";
};'''
TOKEN = re.compile(r'(?P<text>"[^"]*"|Hello, world!|Deploy)'
                   r'|(?P<word>\b(?:const|async|await|return|class|onClick)\b)'
                   r'|(?P<tag></?\w+|<!\w+ html>|/?>|=>)|(?P<rest>\S)')
INKS = ("text", "word", "tag", "rest")
KEYS = ("1234567890-=", "QWERTYUIOP[]", "ASDFGHJKL;'#", "<ZXCVBNM,./>")
BITS = "<>/{}();=01#[]&*+$"
HALF, DEEP, TALL = 1.13, 1.36, 1.36       # half width, depth, lid height
SPARKS = 90

THEMES = {
    "neon": dict(
        left=((0.00, 0.10, 0.22), (0.00, 0.62, 0.95), (0.55, 0.97, 1.00)),
        slash=((0.12, 0.10, 0.28), (0.66, 0.70, 0.95), (1.00, 1.00, 1.00)),
        right=((0.12, 0.02, 0.26), (0.55, 0.22, 1.00), (0.86, 0.62, 1.00)),
        text=(0.45, 1.00, 0.70), word=(0.80, 0.52, 1.00),
        tag=(0.35, 0.86, 1.00), rest=(0.88, 0.92, 1.00),
        steel=((0.08, 0.09, 0.20), (0.44, 0.50, 0.70), (0.88, 0.94, 1.00)),
        board=("#000004", "#04071a", "#081033", "#0f1c55", "#1c3486"),
        pulse=(0.35, 0.85, 1.00)),
    "terminal": dict(
        left=((0.00, 0.12, 0.05), (0.02, 0.72, 0.30), (0.60, 1.00, 0.68)),
        slash=((0.05, 0.14, 0.09), (0.60, 0.84, 0.68), (0.96, 1.00, 0.97)),
        right=((0.00, 0.12, 0.05), (0.02, 0.72, 0.30), (0.60, 1.00, 0.68)),
        text=(0.95, 0.95, 0.55), word=(0.25, 0.95, 0.75),
        tag=(0.30, 1.00, 0.42), rest=(0.78, 0.98, 0.84),
        steel=((0.04, 0.11, 0.08), (0.36, 0.52, 0.43), (0.84, 1.00, 0.90)),
        board=("#000200", "#020c06", "#04180c", "#082a16", "#104a28"),
        pulse=(0.40, 1.00, 0.55)),
    "sunset": dict(
        left=((0.26, 0.05, 0.02), (1.00, 0.38, 0.08), (1.00, 0.78, 0.45)),
        slash=((0.26, 0.10, 0.12), (0.92, 0.72, 0.68), (1.00, 0.98, 0.94)),
        right=((0.24, 0.00, 0.12), (1.00, 0.12, 0.45), (1.00, 0.60, 0.80)),
        text=(1.00, 0.82, 0.42), word=(1.00, 0.42, 0.66),
        tag=(1.00, 0.58, 0.28), rest=(1.00, 0.92, 0.88),
        steel=((0.15, 0.07, 0.12), (0.60, 0.44, 0.48), (1.00, 0.90, 0.86)),
        board=("#030002", "#12040e", "#22081a", "#3a0e2a", "#641c40"),
        pulse=(1.00, 0.60, 0.35)),
}


def wave(t, turns=1, phase=0.0):
    """A sine that always closes at the end of the loop."""
    return np.sin(TAU * turns * t / LOOP + phase)


# ---- shapes ----------------------------------------------------------------
def bar(points, radius, count=90):
    """A round stroke through a few corners, closed at both ends."""
    points = np.asarray(points, float)
    walk = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0),
                                             axis=1))]
    s = np.linspace(0, walk[-1], count)
    path = np.stack([np.interp(s, walk, points[:, i]) for i in range(3)], -1)
    for _ in range(6):                       # soften the corner
        path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    end = np.clip(np.minimum(s, walk[-1] - s) / radius, 0, 1)
    return tube(path, radius * np.sqrt(1 - (1 - end) ** 2) + 1e-3, 28)


def make_symbol():
    """The three strokes of </>, standing upright around the origin."""
    x, y, tip = 0.46, 0.52, 0.98
    left = bar([(-x, y, 0), (-tip, 0, 0), (-x, -y, 0)], 0.125)
    right = bar([(x, y, 0), (tip, 0, 0), (x, -y, 0)], 0.125)
    slash = bar([(-0.19, -0.66, 0), (0.19, 0.66, 0)], 0.115)
    return left, slash, right


def panel(height, nu=60, nv=40, corner=0.09):
    """A flat plate with round corners: x across, y from 0 up."""
    y = np.linspace(0, height, nv)
    near = np.clip(corner - np.minimum(y, height - y), 0, corner)
    half = HALF - corner + np.sqrt(np.maximum(corner ** 2 - near ** 2, 0))
    x = np.linspace(-1, 1, nu)[:, None] * half
    return np.stack([x, y + 0 * x, 0 * x], -1)


def outline(height, radius, corner=0.09, count=260):
    """The rounded metal edge that runs around a plate."""
    a = np.linspace(0, TAU, count)
    c, s = np.cos(a), np.sin(a)
    turn = np.stack([np.sign(c) * (HALF - corner), np.sign(s)
                     * (height / 2 - corner)], -1)
    ring = turn + corner * np.stack([c, s], -1)
    ring[[0, -1]] = HALF, 0                  # meet halfway up one side
    walk = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0),
                                             axis=1))]
    s = np.linspace(0, walk[-1], count)
    path = np.stack([np.interp(s, walk, ring[:, 0]),
                     np.interp(s, walk, ring[:, 1]) + height / 2, 0 * s], -1)
    return tube(path, radius, 10)


def squares(centre, across, along):
    """Tiny sheets that carry one character each."""
    row = np.stack([centre - across, centre + across], 1)[:, :, None]
    return row + np.stack([-along, along], 1)[:, None]


def flat_squares(x, y, size):
    centre = np.stack([x, y, 0 * x], -1)
    return squares(centre, np.array([[0.3, 0, 0]]) * size + 0 * centre,
                   np.array([[0, 0.5, 0]]) * size + 0 * centre)


def write_code():
    """Every character of CODE: ink, place on the screen, order."""
    size, pitch, lead = 0.088, 0.0605, 0.0985
    found = {ink: [] for ink in INKS}
    order = 0
    for row, line in enumerate(CODE.split("\n")):
        for token in TOKEN.finditer(line):
            for i, char in enumerate(token.group()):
                if char != " ":
                    column = token.start() + i
                    found[token.lastgroup].append(
                        (char, -0.97 + pitch * column,
                         TALL - 0.16 - lead * row, order + column))
        order += len(line) + 3
    out = {}
    for ink, rows in found.items():
        chars, x, y, when = zip(*rows)
        x, y = np.array(x), np.array(y)
        out[ink] = "".join(chars), flat_squares(x, y, size), \
            np.array(when, float) / order
    return out


def open_lid(p):
    """From the plane of the lid to its place on the hinge."""
    return rotate(p, "x", -0.24) + [0, 0.03, -DEEP / 2]


def lay_down(p):
    """From an upright plate to the deck of the laptop."""
    return rotate(p, "x", -np.pi / 2) + [0, 0, DEEP / 2]


def set_on_desk(p):
    return rotate(p, "y", 0.30) * 0.98 + [0.0, -1.60, 0.0]


# ---- circuit board ---------------------------------------------------------
class Board:
    """Pixel-art copper traces with pulses of light running along."""

    WIDE, HIGH = 216, 480

    def __init__(self, theme):
        rng = np.random.default_rng(11)
        self.pulse = np.array(theme["pulse"])
        used = np.zeros((self.HIGH, self.WIDE), bool)
        self.traces = []
        for start in rng.permutation(np.arange(4, self.WIDE - 4, 6)):
            x, y, path = int(start), 0, []
            y = int(rng.integers(0, 200))
            end = int(rng.integers(y + 120, self.HIGH + 100))
            while y < min(end, self.HIGH):
                run = int(rng.integers(24, 90))
                for _ in range(run):
                    path.append((y, x))
                    y += 1
                side = rng.choice([-1, 1])
                for _ in range(int(rng.integers(1, 4)) * 6):
                    path.append((y, x))
                    x, y = x + side, y + 1
            path = np.array([p for p in path if 0 <= p[0] < self.HIGH
                             and 0 <= p[1] < self.WIDE])
            clash = used[path[:, 0], path[:, 1]]
            if clash.any():
                path = path[:max(int(clash.argmax()) - 3, 0)]
            if len(path) < 40:
                continue
            for dx in (-2, -1, 0, 1, 2):
                used[path[:, 0], np.clip(path[:, 1] + dx, 0,
                                         self.WIDE - 1)] = True
            self.traces.append((path, rng.random(), rng.integers(1, 3),
                                rng.random() < 0.55))
        y, x = np.mgrid[:self.HIGH, :self.WIDE]
        haze = np.exp(-((x - 108) / 95) ** 2 - ((y - 235) / 120) ** 2)
        tone = 0.50 * haze
        for path, *_ in self.traces:
            tone[path[:, 0], path[:, 1]] += 0.20 + 0.14 * haze[
                path[:, 0], path[:, 1]]
            for end in (path[0], path[-1]):         # solder pads
                far = np.hypot(y - end[0], x - end[1])
                tone[(far > 1.2) & (far < 2.9)] += 0.30
        color = dither(np.clip(tone, 0, 1), hexes(*theme["board"]), 0.9)
        self.image = np.dstack([color, np.ones(tone.shape)])

    def at(self, t):
        image = self.image.copy()
        for path, phase, turns, lit in self.traces:
            if not lit:
                continue
            n = len(path)
            head = (phase + turns * t / LOOP) % 1 * (n + 40)
            behind = head - np.arange(n)
            glow = np.where((behind >= 0) & (behind < 26),
                            1 - behind / 26, 0) ** 2
            glow = np.ceil(glow * 5) / 5 * 0.60
            image[path[:, 0], path[:, 1], :3] += glow[:, None] * self.pulse
        return image


# ---- the episode -----------------------------------------------------------
class WebDev(Episode):
    title = "webdev"
    duration = LOOP
    formed = True
    rest_time = 0.0
    sparkle = 0.0                 # its rhythm would not close the loop
    drift_share = 0.0
    hollow = 0.6
    parts = [Part("left", "left", glyph=0.050, relief=0.30, gloss=0.3),
             Part("slash", "slash", glyph=0.048, relief=0.26, gloss=0.3),
             Part("right", "right", glyph=0.050, relief=0.30, gloss=0.3),
             Part("glass", "glass", glyph=0.12, relief=0.55, lift=0.0),
             Part("deck", "steel", glyph=0.036, relief=0.12, lift=0.32),
             Part("edges", "steel", glyph=0.026, relief=0.30, gloss=0.6),
             Part("keys", "steel", single=True, chars="K"),
             *[Part(ink, ink, single=True, chars="x") for ink in INKS],
             Part("cursor", "rest", single=True, chars="█"),
             Part("sparks", "tag", single=True, chars=BITS)]
    lights = Lights(key=(-0.45, 0.75, 0.95), key_gain=1.05, ambient=0.34,
                    rim=0.75, through=0.10, span=2.7)
    light_target = (0.0, -0.3, 0.0)
    fill, glow, halo = 0.12, 0.17, 0.94

    def __init__(self, theme="neon"):
        theme = THEMES[theme]
        self.palette = {k: theme[k] for k in
                        ("left", "slash", "right", "steel")}
        self.palette["glass"] = (tuple(hexes(theme["board"][1])[0]),
                                 tuple(hexes(theme["board"][2])[0]),
                                 tuple(hexes(theme["board"][3])[0]))
        for ink in INKS:
            c = np.array(theme[ink])
            self.palette[ink] = tuple(c * 0.4), tuple(c), tuple(c)
        self.board = Board(theme)
        self.symbol = make_symbol()
        self.code = write_code()
        self.build_laptop()
        rng = np.random.default_rng(4)
        self.spark = dict(
            x=rng.uniform(-1.0, 1.0, SPARKS), z=rng.uniform(-.5, .35, SPARKS),
            phase=rng.random(SPARKS), turns=rng.integers(1, 3, SPARKS),
            sway=rng.uniform(0, TAU, SPARKS),
            size=rng.uniform(0.045, 0.095, SPARKS))

    def cues(self):
        return [Cue(0.0, make_symbol, "symbol"),
                Cue(2.0, write_code, "code"),
                Cue(5.0, outline, "laptop"),
                Cue(8.0, WebDev.pose, "motion"),
                Cue(10.0, Board, "circuit")]

    def build_laptop(self):
        """The parts that never move."""
        still = {"glass": open_lid(panel(TALL))[None],
                 "deck": lay_down(panel(DEEP))[None],
                 "edges": np.stack([
                     open_lid(outline(TALL, 0.030)),
                     lay_down(outline(DEEP, 0.034)) - [0, 0.02, 0]])}
        x, y = [], []
        for row, line in enumerate(KEYS):
            for column in range(len(line)):
                x.append(-0.93 + 0.163 * column + 0.02 * row)
                y.append(DEEP - 0.17 - 0.215 * row)
        keys = flat_squares(np.array(x), np.array(y), 0.115)
        still["keys"] = lay_down(keys + [0, 0, 0.012])
        for ink, (_, sheets, _) in self.code.items():
            still[ink] = open_lid(sheets + [0, 0, 0.02])
        self.still = {k: set_on_desk(p) for k, p in still.items()}

    def typed(self, t):
        """How much of the code is on the screen, from 0 to 1."""
        return smooth(0.3, 8.0, t) ** 0.9 * smooth(11.7, 10.9, t)

    def place_cursor(self, t):
        """The cursor waits just after the last typed character."""
        when = np.concatenate([w for _, _, w in self.code.values()])
        spots = np.concatenate([s.mean((1, 2)) for _, s, _ in
                                self.code.values()])
        done = np.flatnonzero(when < self.typed(t))
        spot = np.array([-0.97 - 0.0605, TALL - 0.16, 0.0])
        if len(done):
            spot = spots[done[when[done].argmax()]]
        sheet = flat_squares(np.array([spot[0] + 0.075]),
                             np.array([spot[1]]), 0.050)
        return set_on_desk(open_lid(sheet + [0, 0, 0.02]))

    def pose(self, t):
        self.now = t
        pose = dict(self.still, cursor=self.place_cursor(t))
        for i, name in enumerate(("left", "slash", "right")):
            p = self.symbol[i][None] + [
                0, 0.035 * wave(t, 2, -0.9 * i), 0]
            p = rotate(p, "y", 0.42 * wave(t))
            p = rotate(p, "x", -0.24 + 0.05 * wave(t, 1, 1.2))
            pose[name] = p + [0, 0.92 + 0.03 * wave(t, 1, 0.5), 0.1]
        s = self.spark
        self.life = (s["phase"] + s["turns"] * t / LOOP) % 1
        fan = lerp(0.85, 1.35, self.life)
        centre = np.stack([
            s["x"] * fan + 0.06 * np.sin(5 * self.life + s["sway"]),
            lerp(-0.12, 2.5, self.life), s["z"] - 0.55], -1)
        turn = 0.5 * np.sin(TAU * self.life + s["sway"])
        size = s["size"][:, None]
        across = np.stack([np.cos(turn), np.sin(turn), 0 * turn], -1)
        along = np.stack([-np.sin(turn), np.cos(turn), 0 * turn], -1)
        pose["sparks"] = squares(centre, 0.3 * size * across,
                                 0.5 * size * along)
        self.shapes = {k: p.shape[:3] for k, p in pose.items()}
        return pose

    def backdrop(self):
        border = (self.board.HIGH * self.cell - self.tall) / 2
        return [(self.board.at(self.now), 0, -border)]

    # ---- characters ------------------------------------------------------
    def births(self):
        return {k: np.full(s, -60.0) for k, s in self.shapes.items()}

    def tones(self):
        tones = {k: np.full(s, 0.5) for k, s in self.shapes.items()}
        for name in ("left", "slash", "right"):
            a = np.linspace(0, TAU, self.shapes[name][2])
            tones[name] = tones[name] - 0.15 + 0.35 * np.cos(a)
        tones["edges"][:] = 0.7
        return tones

    def releases(self, text, rng):
        self.at = {p.name: np.flatnonzero(text.part == i)
                   for i, p in enumerate(self.parts)}
        return np.full(text.count, np.inf)

    def letters(self, chars):
        """Real words on the screen and on the keys."""
        chars[self.at["keys"]] = layer("".join(KEYS))
        for ink, (string, _, _) in self.code.items():
            chars[self.at[ink]] = layer(string)

    def ghosts(self):
        """Loose characters: nothing solid behind them."""
        return ("keys", "cursor", "sparks", *INKS)

    def finish(self, t, gain, loose):
        gain, loose = gain.copy(), loose.copy()
        typed = self.typed(t)
        for ink, (_, _, when) in self.code.items():
            fresh = np.exp(-(typed - when) * 45)     # new ones glow
            gain[self.at[ink]] = np.where(
                when < typed, 1.45 + 0.9 * fresh, 0)
            loose[self.at[ink]] = 1.0
        blink = 0.5 + 0.5 * np.sign(wave(t, 14, 0.4))
        gain[self.at["cursor"]] = 1.5 * blink
        loose[self.at["cursor"]] = 1.0
        # keys light up in turn while the code is being written
        keys = self.at["keys"]
        order = np.arange(len(keys)) * 0.618 % 1
        busy = smooth(0.2, 0.8, t) * smooth(8.2, 7.6, t)
        press = np.maximum(np.sin(
            TAU * (9 * t / LOOP + order)), 0) ** 12
        gain[keys] = 1.15 + 2.2 * press * busy
        loose[keys] = 0.0
        fade = smooth(0, 0.18, self.life) * smooth(1, 0.55, self.life)
        gain[self.at["sparks"]] = 0.85 * fade
        loose[self.at["sparks"]] = 1.0
        return gain, loose

    def camera(self, t):
        aim = np.array([0.0, -0.05, 0.0])
        way = unit(np.array([0.03 * wave(t, 1, 2.0), 0.36, 1.0]))
        return aim + way * 12.3, aim, 0.0
