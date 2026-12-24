"""Render a strange attractor: one JSON parameter file in, one PNG out.

    python src/render.py PARAMS.json OUTPUT_SUBDIR

Sumatra calls this for you and passes the record label as OUTPUT_SUBDIR, so every
run writes to Data/<label>/. There is deliberately no logging, hashing or metadata
code here: provenance is Sumatra's job.

The same parameters always give the same bytes, whatever the CPU or core count:
  * orbits are chaotic, so one differing rounding in sin() changes every later
    point. psin() uses only + - * and floor, which IEEE 754 fixes exactly; the
    sin() in a maths library may differ between CPUs.
  * threads accumulate integers, so the order of summation cannot matter.
  * the PNG uses run-length compression, which zlib and zlib-ng encode identically;
    their default compression gives different files for the same pixels.
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from numba import get_num_threads, njit, prange
from PIL import Image

ATTRACTORS = {"clifford": 0, "dejong": 1, "hopalong": 2}
DEFAULTS = {
    "scale": 1,                # multiplies width and height, and nothing else
    "samples_per_pixel": 100,  # noise level, independent of resolution
    "seed": 1,
    "margin": 0.04,            # empty border, as a fraction of the image
    "rotate": False,           # swap the axes, for attractors that are tall
    "exposure": 6.0,           # lifts faint regions
    "white": 12.0,             # density (1 = image average) shown at full brightness
    "gamma": 1.0,              # above 1 deepens shadows, below 1 lifts them
}
REQUIRED = ("name", "attractor", "a", "b", "c", "d", "width", "height",
            "background", "palette")

WALKERS = 256      # independent orbits; changing this changes every image
TRANSIENT = 1000   # steps dropped while an orbit settles onto the attractor
FIT_STEPS = 20000  # steps per orbit used to frame the image
PI_HALF = np.pi / 2
RLE = 3  # zlib's Z_RLE strategy


@njit(inline="always")
def psin(x):
    """sin(x) to about 1e-14, with the same bits on every IEEE 754 CPU."""
    n = np.floor(x * 0.3183098861837907 + 0.5)
    r = (x - n * 3.141592653589793) - n * 1.2246467991473532e-16
    s = r * r
    p = -1 / 121645100408832000
    p = p * s + 1 / 355687428096000
    p = p * s - 1 / 1307674368000
    p = p * s + 1 / 6227020800
    p = p * s - 1 / 39916800
    p = p * s + 1 / 362880
    p = p * s - 1 / 5040
    p = p * s + 1 / 120
    p = p * s - 1 / 6
    p = p * s + 1
    odd = n - 2 * np.floor(n * 0.5)
    return r * p * (1 - 2 * odd)


@njit(inline="always")
def step(kind, x, y, a, b, c, d):
    if kind == 0:  # Clifford
        return (psin(a * y) + c * psin(a * x + PI_HALF),
                psin(b * x) + d * psin(b * y + PI_HALF))
    if kind == 1:  # Peter de Jong
        return (psin(a * y) - psin(b * x + PI_HALF),
                psin(c * x) - psin(d * y + PI_HALF))
    # Hopalong (Barry Martin). sqrt is exactly rounded by IEEE 754, so it is safe here.
    sign = 1.0 if x > 0 else (-1.0 if x < 0 else 0.0)
    return y - sign * np.sqrt(abs(b * x - c)), a - x


@njit(parallel=True, cache=True)
def survey(kind, a, b, c, d, starts, transient, fit_steps):
    """Settle every orbit; return the states, the extent and the longest jump."""
    n = len(starts)
    state = np.empty((n, 2))
    lows = np.empty((n, 2))
    highs = np.empty((n, 3))
    for w in prange(n):
        x, y = starts[w]
        for _ in range(transient):
            x, y = step(kind, x, y, a, b, c, d)
        state[w] = x, y
        x0 = x1 = x
        y0 = y1 = y
        jump = 0.0
        for _ in range(fit_steps):
            nx, ny = step(kind, x, y, a, b, c, d)
            jump = max(jump, (nx - x) ** 2 + (ny - y) ** 2)
            x, y = nx, ny
            x0, x1 = min(x0, x), max(x1, x)
            y0, y1 = min(y0, y), max(y1, y)
        lows[w] = x0, y0
        highs[w] = x1, y1, jump
    return state, lows, highs


@njit(parallel=True, cache=True)
def accumulate(threads, kind, a, b, c, d, state, steps, w, h, rotate, zoom, ox, oy, jump_scale):
    """Count visits per pixel, and sum the jump length (0-255) that led to each."""
    grids = np.zeros((threads, h * w, 2), np.uint64)  # one private grid per thread
    for t in prange(threads):
        grid = grids[t]
        for k in range(t, len(state), threads):
            x, y = state[k]
            for _ in range(steps):
                nx, ny = step(kind, x, y, a, b, c, d)
                u, v = (ny, nx) if rotate else (nx, ny)
                px = int(np.floor(u * zoom + ox))
                py = int(np.floor(v * zoom + oy))
                if 0 <= px < w and 0 <= py < h:
                    i = py * w + px
                    jump = np.sqrt((nx - x) ** 2 + (ny - y) ** 2)
                    grid[i, 0] += np.uint64(1)
                    grid[i, 1] += np.uint64(min(255, int(jump * jump_scale)))
                x, y = nx, ny
    for i in prange(h * w):
        for t in range(1, threads):
            grids[0, i, 0] += grids[t, i, 0]
            grids[0, i, 1] += grids[t, i, 1]
    return grids[0].copy().reshape(h, w, 2)


def load(path):
    given = json.loads(Path(path).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in given]
    unknown = sorted(set(given) - set(REQUIRED) - set(DEFAULTS))
    if missing or unknown:
        sys.exit(f"Bad parameters. Missing: {missing or 'none'}. Unknown: {unknown or 'none'}.")
    p = {**DEFAULTS, **given}

    for key in ("a", "b", "c", "d", "margin", "exposure", "white", "gamma",
                "samples_per_pixel", "scale", "width", "height", "seed"):
        if isinstance(p[key], bool) or not isinstance(p[key], (int, float)) or not np.isfinite(p[key]):
            sys.exit(f"'{key}' must be a number, not {p[key]!r}.")
    for key in ("exposure", "white", "gamma", "samples_per_pixel", "scale", "width", "height"):
        if p[key] <= 0:
            sys.exit(f"'{key}' must be greater than 0.")
    if p["attractor"] not in ATTRACTORS:
        sys.exit(f"'attractor' must be one of {sorted(ATTRACTORS)}.")
    if not 0 <= p["margin"] < 0.5:
        sys.exit("'margin' must be at least 0 and below 0.5.")
    if not isinstance(p["rotate"], bool):
        sys.exit("'rotate' must be true or false.")
    if p["seed"] < 0 or p["seed"] != int(p["seed"]):
        sys.exit("'seed' must be a whole number, 0 or above.")
    if not str(p["name"]).replace("-", "").replace("_", "").isalnum():
        sys.exit("'name' may only contain letters, digits, - and _.")
    if not isinstance(p["palette"], list) or len(p["palette"]) < 2:
        sys.exit("'palette' must be a list of at least two colours such as \"#ff8800\".")
    return p


def rgb(colour):
    try:
        if len(colour) != 7 or colour[0] != "#":
            raise ValueError
        return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    except (TypeError, ValueError):
        sys.exit(f"{colour!r} is not a colour such as \"#ff8800\".")


def render(p):
    kind = ATTRACTORS[p["attractor"]]
    abcd = [float(p[k]) for k in "abcd"]
    w, h = round(p["width"] * p["scale"]), round(p["height"] * p["scale"])
    if w < 1 or h < 1:
        sys.exit("The image would be smaller than one pixel.")

    # Framing depends on the attractor only, so drafts and finals line up exactly.
    if p["attractor"] == "hopalong":
        # Hopalong is not bounded: one orbit from (0, 0) keeps spreading outwards, and
        # orbits from other starts give other pictures. So it draws one orbit, frames
        # it on every point that will be drawn, and then draws those same points.
        # The orbit's length ignores "scale", so a 4K final draws the draft's points.
        starts = np.zeros((1, 2))
        steps = max(1, round(p["samples_per_pixel"] * p["width"] * p["height"]))
        _, lows, highs = survey(kind, *abcd, starts, 0, steps)
        state = starts
    else:
        starts = np.random.default_rng(int(p["seed"])).uniform(-1, 1, (WALKERS, 2))
        steps = max(1, round(p["samples_per_pixel"] * w * h / WALKERS))
        state, lows, highs = survey(kind, *abcd, starts, TRANSIENT, FIT_STEPS)
    (x0, y0), (x1, y1, jump) = lows.min(axis=0), highs.max(axis=0)
    if min(x1 - x0, y1 - y0) < 1e-3:
        sys.exit("These constants collapse to a point or a line. Try other values of a, b, c, d.")
    rotate = p["rotate"]
    if rotate:
        x0, x1, y0, y1 = y0, y1, x0, x1
    room = 1 - 2 * p["margin"]
    zoom = min(w * room / (x1 - x0), h * room / (y1 - y0))
    ox, oy = w / 2 - zoom * (x0 + x1) / 2, h / 2 - zoom * (y0 + y1) / 2

    grid = accumulate(get_num_threads(), kind, *abcd, state, steps, w, h, rotate,
                      zoom, ox, oy, 255 / np.sqrt(jump))
    hits, jumps = grid[..., 0], grid[..., 1]

    # Brightness is density relative to the image average, not to the brightest
    # pixel: the average is the same at every resolution and the maximum is not.
    density = hits * (w * h / (steps * len(state)))
    tone = np.log1p(p["exposure"] * density) / np.log1p(p["exposure"] * p["white"])
    tone = np.clip(tone, 0, 1) ** p["gamma"]
    hue = jumps / np.maximum(hits, 1) / 255

    stops = np.array([rgb(c) for c in p["palette"]], float)
    background = rgb(p["background"])
    image = np.empty((h, w, 3), np.uint8)
    for i in range(3):
        ink = np.interp(hue, np.linspace(0, 1, len(stops)), stops[:, i])
        image[..., i] = np.rint(background[i] + (ink - background[i]) * tone)
    return image


def main():
    if len(sys.argv) != 3:
        sys.exit("Usage: python src/render.py PARAMS.json OUTPUT_SUBDIR")
    p = load(sys.argv[1])
    image = render(p)
    folder = Path("Data") / sys.argv[2]
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{p['name']}_{image.shape[1]}x{image.shape[0]}.png"
    Image.fromarray(image).save(target, compress_type=RLE)
    # Sumatra finds outputs by modification time. On a Windows folder that time comes
    # from the Windows clock, which can drift from the container's, so set it here.
    now = time.time()
    os.utime(target, (now, now))


if __name__ == "__main__":
    main()
