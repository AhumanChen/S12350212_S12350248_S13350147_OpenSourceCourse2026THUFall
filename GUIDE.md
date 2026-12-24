# Attractor Studio: The Complete Guide

This guide explains what the project does, how to run it on Windows with Docker, how the
renderer works, how Sumatra keeps every image reproducible, and what to do when something
goes wrong. For a quick start, see `README.md`.

---

## Contents

1. [What this project is](#1-what-this-project-is)
2. [What you need](#2-what-you-need)
3. [First-time setup on Windows](#3-first-time-setup-on-windows)
4. [The everyday workflow](#4-the-everyday-workflow)
5. [The gallery (smtweb)](#5-the-gallery-smtweb)
6. [Parameter reference](#6-parameter-reference)
7. [How the renderer works](#7-how-the-renderer-works)
8. [How reproducibility is guaranteed](#8-how-reproducibility-is-guaranteed)
9. [How Sumatra fits in](#9-how-sumatra-fits-in)
10. [Git rules you need to know](#10-git-rules-you-need-to-know)
11. [Every file explained](#11-every-file-explained)
12. [Changing the code](#12-changing-the-code)
13. [Performance and memory on your PC](#13-performance-and-memory-on-your-pc)
14. [Command cheat sheet](#14-command-cheat-sheet)
15. [Troubleshooting](#15-troubleshooting)
16. [Backups](#16-backups)
17. [Known limits](#17-known-limits)

---

## 1. What this project is

Attractor Studio draws **strange attractors** (Clifford, Peter de Jong and Hopalong). These are shapes made by repeating a simple
formula millions of times and plotting where the point lands each time. Tiny changes to the
four constants `a`, `b`, `c`, `d` give completely different images.

That sensitivity is the problem the project solves. Normally it's very hard to get the same
image twice, or to re-render a small draft at high resolution and get the same picture. Here:

- **Every image is driven by a JSON parameter file.** Nothing is hard-coded per image.
- **Every render is recorded by Sumatra** with the exact Git commit, the Python and package
  versions, the full parameters, and a SHA-1 hash of the output PNG.
- **The renderer is deterministic.** The same parameters and code give the same bytes,
  regardless of CPU or core count.
- **Drafts and finals line up.** A 960×540 draft re-rendered at 3840×2160 has the same
  framing, brightness and colours, just more detail.
- **`smtweb` turns the records into a browsable gallery** at `http://localhost:8000`.

There is no logging or database code in the renderer itself. All bookkeeping is Sumatra's job.

---

## 2. What you need

| Item | Notes |
|---|---|
| Windows 10/11 | With WSL 2 enabled (Docker Desktop sets this up) |
| Docker Desktop | Free for personal use |
| ~1.5 GB disk | For the Docker image, plus your renders |
| A browser | For the gallery |

You do **not** need Python, Git or any libraries on Windows. Everything runs in the container.

Your hardware (i7 13th gen, 64 GB RAM) is plenty. The RTX 4060 isn't used; see
[section 13](#13-performance-and-memory-on-your-pc) for why.

---

## 3. First-time setup on Windows

### Step 1: Install Docker Desktop

Download it from <https://www.docker.com/products/docker-desktop/>, install it, and start it.
Wait until the whale icon in the system tray says Docker is running.

### Step 2: Get the project

Clone the team repository somewhere simple, such as `C:\Projects`:

```powershell
git clone -b attractor-studio https://github.com/AhumanChen/S12350212_S12350248_S13350147_OpenSourceCourse2026THUFall.git attractor-studio
cd attractor-studio
```

(Without Git on Windows, download the branch as a ZIP from GitHub and unzip it instead.)
Avoid OneDrive-synced folders: syncing can interfere with Git and the SQLite database.

### Step 3: Start the gallery and build the image

Open PowerShell in the project folder (Shift + right-click the folder → "Open PowerShell
window here", or `cd C:\Projects\attractor-studio`) and run:

```powershell
docker compose up -d --build
```

The first time, this downloads the Python base image and installs the packages, which takes a
few minutes. Then it:

1. creates a Git repository and commits all files, but only if the folder isn't one already
   (a clone of the team repository already is),
2. creates the Sumatra project (the hidden `.smt` folder),
3. starts the gallery at <http://localhost:8000>.

### Step 4: Open a rendering shell

```powershell
docker compose run --rm studio
```

You're now in a Linux shell inside the container, in your project folder (`/project`). Any
file you create here appears in your Windows folder, and the other way round. Type `exit` to
leave. `--rm` deletes the throwaway container afterwards; your files are not affected.

### Step 5: Render something

```bash
smt run params/clifford_base.json -r "my first render"
```

Refresh the gallery and click **Image View** to see it.

### Stopping and restarting

```powershell
docker compose down        # stop the gallery
docker compose up -d       # start it again (no --build needed)
```

---

## 4. The everyday workflow

The project is built around two stages: **explore** fast at low resolution, then **promote**
the winners to 4K.

### Stage 1: Explore

Each `smt run` renders one draft (960×540 with the shipped files) and records it.

```bash
# Render a parameter file as-is
smt run params/clifford_base.json -r "baseline"

# Override any parameter on the command line (no spaces around =)
smt run params/clifford_base.json a=-1.7 b=1.8 c=-0.9 d=-0.4 -r "wider arcs"

# Sweep a value
for a in -1.3 -1.5 -1.7 -1.9; do
    smt run params/clifford_base.json a=$a -r "sweep a"
done

# Try a different palette without editing the file
smt run params/dejong_neon.json 'palette=["#001219","#0a9396","#e9d8a6","#ee9b00"]'
```

`-r` sets the **reason**, a note that shows in the gallery. Use it; it's how you'll remember
why you ran something.

Command-line overrides are stored in the record, so you don't need to save a new JSON file
for every experiment.

### Stage 2: Choose

Browse the gallery's **Image View**, hover over an image to see its label (such as
`20261215-040017`), then mark it:

```bash
smt tag winner 20261215-040017
smt comment 20261215-040017 "Love the orange tail"
```

Tags can be used to filter the gallery.

### Stage 3: Promote to 4K

```bash
promote 20261215-040017            # 3840×2160 (scale=4), tagged "final"
promote 20261215-040017 scale=8    # 7680×4320
promote 20261215-040017 scale=4 samples_per_pixel=300   # smoother 4K
promote last                       # the most recent run
```

`promote` reads the parameters and the **Git commit** from the draft's record, not from your
current files. So even if you've since edited the JSON files or the renderer, the final uses
the same code and settings as the draft. Only what you override changes.

### Stage 4: Verify (optional)

```bash
smt repeat 20261215-040036
```

This re-runs a record with the same commit and parameters and compares the output hash. You
should see:

```
The new record exactly matches the original.
```

### Where the images go

Each run writes to its own folder, named after its label:

```
Data/
├── 20261215-040000/clifford_960x540.png
├── 20261215-040017/clifford_960x540.png
└── 20261215-040036/clifford_3840x2160.png
```

Labels are timestamps in **UTC** (Taiwan is UTC+8, so a render at 12:00 local time is
labelled `…-040000`).

---

## 5. The gallery (smtweb)

Open <http://localhost:8000> and click **attractor-studio**.

| View | What it shows |
|---|---|
| **Record View** | One row per run: label, time, reason, outcome, output file, duration, commit, tags. Tick two rows and click **Compare selected** to see what differs. |
| **Data View** | Every output file with its hash and size. |
| **Image View** | Thumbnails. The grid button (top right) switches to a tile layout; hover for details. |
| **Parameter View** | Parameters side by side across runs. |
| **About** | Project settings. |

Clicking a record label opens its detail page: the exact command, commit, parameters, output
hash, every Python package with its version, and the platform it ran on.

You can edit a record's reason, outcome and tags in the browser, and delete records.

The gallery is bound to `127.0.0.1`, so only your computer can reach it.

---

## 6. Parameter reference

A parameter file is plain JSON. Here is `params/clifford_base.json`:

```json
{
    "name": "clifford",
    "attractor": "clifford",
    "a": -1.4, "b": 1.6, "c": 1.0, "d": 0.7,
    "width": 960, "height": 540, "scale": 1,
    "samples_per_pixel": 100, "seed": 1,
    "margin": 0.04, "rotate": false,
    "exposure": 6.0, "white": 12.0, "gamma": 1.0,
    "background": "#0b0d14",
    "palette": ["#2b4c7e", "#5fa8b8", "#f2e3c2", "#f0a35e", "#c8473c"]
}
```

### Required

| Name | Type | Meaning |
|---|---|---|
| `name` | text | Start of the output file name. Letters, digits, `-` and `_` only. |
| `attractor` | text | `clifford`, `dejong` or `hopalong` |
| `a`, `b`, `c`, `d` | numbers | The constants. Values between −3 and 3 are a good range for Clifford and De Jong. Hopalong uses only `a`, `b`, `c`; `d` is required but ignored. |
| `width`, `height` | numbers | Draft size in pixels |
| `background` | colour | `"#rrggbb"` |
| `palette` | list of colours | At least two. Colour is chosen by how far the point jumped: first colour for short jumps, last for long ones. |

### Optional (defaults shown)

| Name | Default | Meaning |
|---|---|---|
| `scale` | `1` | Multiplies width and height. Nothing else changes, so `scale=4` is the same picture at 4× resolution. |
| `samples_per_pixel` | `100` | Points plotted per pixel on average. Higher is smoother and slower. Independent of resolution. |
| `seed` | `1` | Picks the starting points. Different seeds give slightly different grain, same shape. |
| `margin` | `0.04` | Empty border as a fraction of the image (0 to below 0.5). |
| `rotate` | `false` | Swaps x and y, useful for tall attractors in a wide frame. |
| `exposure` | `6.0` | Higher lifts faint, wispy regions. |
| `white` | `12.0` | Density (relative to the image average) that becomes full brightness. Lower makes the whole image brighter. |
| `gamma` | `1.0` | Above 1 deepens shadows and increases contrast; below 1 flattens it. |

### The formulas

**Clifford:**
```
x' = sin(a·y) + c·cos(a·x)
y' = sin(b·x) + d·cos(b·y)
```

**Peter de Jong:**
```
x' = sin(a·y) − cos(b·x)
y' = sin(c·x) − cos(d·y)
```

**Hopalong (Barry Martin):**
```
x' = y − sign(x)·√|b·x − c|
y' = a − x
```

Hopalong works differently from the other two. It isn't bounded: a single orbit from (0, 0)
keeps spreading outwards, and orbits from other starting points draw other pictures. So for
Hopalong the renderer follows one orbit from (0, 0), `seed` has no effect, and the orbit's
length is `samples_per_pixel × width × height` *before* `scale`. A 4K final therefore draws
exactly the draft's points, just sharper.

### Validation

The renderer checks the file before rendering and stops with a clear message if anything is
wrong, for example:

```
Bad parameters. Missing: none. Unknown: ['scal'].
'palette' must be a list of at least two colours such as "#ff8800".
These constants collapse to a point or a line. Try other values of a, b, c, d.
```

Typos are caught because unknown names are rejected.

### Tips for finding good shapes

- Clifford: start near `a=-1.4 b=1.6 c=1.0 d=0.7` and move one constant at a time by 0.1–0.3.
- De Jong: values with magnitude around 1.5–2.5 tend to give rich shapes.
- Hopalong: try `a=2.0 b=0.05 c=2.0` (the shipped file), `a=1.1 b=0.5 c=1.0` or
  `a=-11 b=0.05 c=0.5`.
- If a run reports the "collapse" error, the constants produce a fixed point or a cycle,
  not an attractor. Nudge them.
- Tune `exposure`, `white` and `gamma` at draft size; they carry over exactly to the final.

---

## 7. How the renderer works

`src/render.py` runs in these steps.

1. **Load and check parameters** (`load`). Defaults are filled in and every value is
   validated.

2. **Start 256 independent orbits** (`WALKERS = 256`) at random points chosen by `seed`.
   (Hopalong instead follows one orbit from (0, 0); see [section 6](#6-parameter-reference).)

3. **Survey** (`survey`). Each orbit runs 1,000 steps to settle onto the attractor (the
   transient is thrown away), then 20,000 more to measure the attractor's extent and the
   longest single jump. The extent sets the framing (zoom and offset) so the shape fills the
   image minus `margin`.

   Because framing comes only from the attractor, not from the image size, a draft and its
   4K final are framed identically.

4. **Accumulate** (`accumulate`). The orbits continue for enough steps to average
   `samples_per_pixel` points per pixel. For every point that lands in the image, two numbers
   are added to that pixel: a hit count, and the jump length scaled to 0–255. This runs on
   all CPU cores in parallel via Numba, each thread with its own private grid, and the grids
   are summed at the end.

5. **Tone map.** Each pixel's hit count is converted to a density *relative to the image
   average* (1 = average). Brightness is then:

   ```
   tone = log(1 + exposure × density) / log(1 + exposure × white)
   tone = clip(tone, 0, 1) ^ gamma
   ```

   Using the average rather than the brightest pixel matters: the average is the same at any
   resolution, while the brightest pixel changes, so drafts and finals have the same
   brightness.

6. **Colour.** The average jump length at each pixel picks a colour along `palette`. That
   colour is blended over `background` by `tone`.

7. **Save** the PNG to `Data/<label>/<name>_<width>x<height>.png`.

---

## 8. How reproducibility is guaranteed

Chaotic systems amplify tiny differences: if one rounding differs at step 10, every point
after it is different. These measures make the output byte-identical:

| Risk | Fix |
|---|---|
| `sin()` and `cos()` from the maths library can differ in the last bit between CPUs and library versions | The renderer uses its own `psin()`, built only from `+ − × floor`, which IEEE 754 defines exactly. Accurate to about 1e-16. Cosine is `psin(x + π/2)`. Hopalong uses `sqrt`, which IEEE 754 also defines exactly. |
| Parallel threads finishing in different orders | Threads add **integers**, so the order of addition can't change the result. Each orbit always runs on the same pattern regardless of thread count. Tested: 1, 2 and 24 threads give the same bytes. |
| PNG compression differing between zlib versions | Pillow is told to use run-length compression (`compress_type=3`), which gave identical files on both zlib and zlib-ng. Default compression did not. |
| Random starting points | Fixed `seed` with NumPy's `default_rng`. |
| Package versions | Every package is pinned in `requirements.txt` and baked into the Docker image. |
| Code changes | Sumatra records the commit; `promote` and `smt repeat` check out that commit. |

Tested in this setup: different CPU instruction sets (with and without AVX2/AVX-512) and
different thread counts all gave the same SHA-1 hash.

---

## 9. How Sumatra fits in

[Sumatra](https://github.com/open-research/sumatra) is an experiment-tracking tool. You run
`smt run …` instead of `python …`, and it wraps the run.

### What happens during `smt run params/clifford_base.json a=-1.7`

1. Checks that Git has no uncommitted changes to tracked files (refuses otherwise).
2. Reads the JSON, applies `a=-1.7`, and writes a temporary parameter file.
3. Creates a label (`20261215-040017`).
4. Runs `python src/render.py <temp params> 20261215-040017`. The label is appended because
   the project was set up with `--addlabel cmdline`; the renderer uses it as the output folder.
5. Looks in `Data/20261215-040017/` for new files and hashes them.
6. Scans `render.py` for imported packages and records their versions.
7. Saves everything to the SQLite database in `.smt/records`.

### What a record contains

- label, timestamp, duration, reason, outcome, tags
- Git commit hash and repository
- main file (`src/render.py`) and the full command line
- the complete parameter set, including command-line overrides
- each output file's path, size and SHA-1 hash
- every Python package used, with its version (numpy, numba, llvmlite, Pillow, …)
- platform: CPU architecture, OS, kernel
- the program's printed output

### Project settings

Set once by `docker/entrypoint.sh`:

| Setting | Value | Meaning |
|---|---|---|
| main file | `src/render.py` | What `smt run` executes |
| executable | `/usr/local/bin/python` | The container's Python |
| data path | `./Data` | Where outputs are searched for |
| add label | `cmdline` | Label is passed to the script, outputs go in `Data/<label>/` |
| on changed | `error` | Refuse to run with uncommitted changes |

See them with `smt info`.

---

## 10. Git rules you need to know

Git is what lets Sumatra say exactly which code made an image.

**Commit before rendering after any change to a tracked file.** If you edit
`src/render.py` or a file in `params/` and then run `smt run`, you'll get:

```
Code has changed, please commit your changes
```

Fix it with:

```bash
git add -A
git commit -m "Describe what you changed"
```

Things to know:

- `Data/`, `.smt/` and `__pycache__/` are in `.gitignore`, so renders never count as changes.
- New parameter files you create in `params/` should be committed too, so they're preserved.
- Command-line overrides (`a=-1.7`) don't need a commit; they're stored in the record.
- `promote` and `smt repeat` temporarily check out an older commit. The container's `smt`
  command switches back to your branch afterwards, so you never end up in a "detached HEAD"
  state.
- Commits are made as "Attractor Studio <studio@localhost>" unless you set your own:

  ```bash
  git config user.name "Your Name"
  git config user.email "you@example.com"
  ```

- `.gitattributes` forces Linux line endings so files are identical on Windows and in the
  container, and `core.fileMode false` stops Windows file permissions showing up as changes.

---

## 11. Every file explained

```
attractor-studio/
├── src/render.py            The renderer
├── params/
│   ├── clifford_base.json   Clifford starting point (warm palette)
│   ├── dejong_neon.json     De Jong starting point (neon palette)
│   └── hopalong_mosaic.json Hopalong starting point (green palette)
├── docker/
│   ├── entrypoint.sh        First-run setup: git init, smt init
│   ├── smt                  Wrapper around Sumatra's smt (returns Git to your branch)
│   ├── promote              Re-render a record at higher resolution
│   └── sitecustomize.py     Fix so Sumatra records numpy/numba/Pillow versions
├── Dockerfile               Builds the image
├── docker-compose.yml       Defines the gallery and studio services
├── requirements.txt         Exact package versions
├── .gitignore               Keeps Data/ and .smt/ out of Git
├── .gitattributes           Linux line endings, PNGs as binary
├── .dockerignore            Only sends what the image needs to Docker
├── README.md                Quick start
├── GUIDE.md                 This file
├── sumatra/                 Stage 1: the Sumatra setup test (test_experiment.py)
└── S1235…txt, S1335…txt     Team member files

Created on first run:
├── .git/                    Git history
├── .smt/                    Sumatra project and SQLite record store
└── Data/                    Rendered images, one folder per run
```

### `Dockerfile`

Starts from `python:3.12.13-slim-bookworm`, installs Git, installs the pinned packages,
copies the `docker/` helpers to `/opt/studio` (first in `PATH`, so `smt` means the wrapper),
and configures Git to trust the mounted folder. Line endings in the helpers are stripped of
Windows `\r` so they run even if edited on Windows.

### `docker-compose.yml`

Two services, both using the same image and mounting your folder at `/project`:

- **gallery**: runs `smtweb` on port 8000, started by `docker compose up -d`.
- **studio**: an interactive shell, started by `docker compose run --rm studio`. It's in a
  profile called `cli` so `up` doesn't start it.

### `docker/entrypoint.sh`

Runs every time a container starts. On the first start it creates the Git repository and the
Sumatra project; afterwards it does nothing and hands over to your command.

### `docker/smt`

Calls the real `smt` and then, if Git was left on a bare commit, switches back to the branch
you were on.

### `docker/promote`

Loads the record, writes its stored parameters to a temporary file, and runs
`smt run --version <commit> --tag final --reason "Final of <label>" <params> <overrides>`.
Defaults to `scale=4`.

### `docker/sitecustomize.py`

Python's `modulefinder`, which Sumatra uses to list a script's packages, crashes on
"namespace packages". Sumatra swallows the crash and silently records almost nothing. This
file, loaded automatically by Python at startup, turns the crash into a normal "not found" so
the scan completes and numpy, numba, llvmlite and Pillow are all recorded.

---

## 12. Changing the code

### Adding a new attractor

1. In `src/render.py`, add a number for it to `ATTRACTORS`, e.g. `"svensson": 3`.
2. Add a branch to `step()`, before the Hopalong code at the end. Use `psin()`, never `np.sin` or `math.sin`, to keep the output
   deterministic. For cosine use `psin(x + PI_HALF)`.
3. Create a parameter file in `params/`.
4. Commit, then render.

Example (Svensson attractor):

```python
if kind == 3:  # Svensson
    return (d * psin(a * x) - psin(b * y),
            c * psin(a * x + PI_HALF) + psin(b * y + PI_HALF))
```

### What changes old images, and what doesn't

Old records always remember their commit. `promote` and `smt repeat` use that commit, so
editing `render.py` **never** changes how an old draft is promoted or repeated.

A new commit will change the output of *new* runs if you change any of: the formulas,
`WALKERS`, `TRANSIENT`, `FIT_STEPS`, the tone-mapping or colour code, or the package versions.

### Changing packages or Docker files

After editing `requirements.txt`, `Dockerfile` or anything in `docker/`:

```powershell
docker compose build
docker compose up -d
```

Be aware that records made with the old image refer to old package versions. `smt repeat` on
them will run with the new packages and may report a difference. The record's dependency list
shows which versions were used.

---

## 13. Performance and memory on your PC

### Speed

Measured on a 2-core test machine:

| Render | Time |
|---|---|
| 960×540 draft | about 1–3 s of rendering |
| 3840×2160 (4K) | about 45–55 s |

Your 13th-gen i7 has many more cores, so expect it to be several times faster.

Each new shell or container session pays a one-time cost of roughly 5–10 seconds while
Numba compiles the renderer. Later runs in the same session reuse the compiled code.

### Why not the GPU?

GPU maths doesn't guarantee the same rounding as the CPU, and parallel float additions on a GPU
happen in an unpredictable order. For a chaotic system, either one makes images impossible to
reproduce exactly. The CPU path is fast enough and gives identical bytes everywhere. Using the
GPU from Docker would also need the NVIDIA Container Toolkit.

### Memory

Each thread keeps its own grid of 16 bytes per pixel:

| Size | Per thread | With 24 threads |
|---|---|---|
| 960×540 | 8 MB | ~0.2 GB |
| 3840×2160 (scale=4) | 133 MB | ~3.2 GB |
| 7680×4320 (scale=8) | 531 MB | ~12.7 GB |

Docker Desktop on WSL 2 can use up to half your RAM by default (32 GB for you), so even 8K is
fine. If you try something larger and run out of memory, limit the threads; the output stays
identical:

```bash
NUMBA_NUM_THREADS=8 promote 20261215-040017 scale=12
```

---

## 14. Command cheat sheet

### PowerShell (Windows)

```powershell
docker compose up -d --build     # first start, or after changing Docker files
docker compose up -d             # start the gallery
docker compose down              # stop the gallery
docker compose run --rm studio   # open a rendering shell
docker compose logs gallery      # gallery log
docker compose build             # rebuild the image
```

### Inside the studio shell

```bash
# Rendering
smt run params/FILE.json [name=value ...] -r "reason"
promote LABEL [scale=4] [name=value ...]
smt repeat LABEL

# Looking at records
smt list                         # labels
smt list -l                      # full details
smt list winner                  # records tagged "winner"
smt list -T                      # table
smt diff LABEL1 LABEL2           # what differs between two runs
smt info                         # project settings

# Organising
smt tag TAG LABEL [LABEL ...]
smt tag -r TAG LABEL             # remove a tag
smt comment LABEL "text"
smt delete LABEL                 # delete a record (keeps the image)
smt delete --data LABEL          # delete a record and its image

# Git
git status
git add -A && git commit -m "message"
git log --oneline
```

`LABEL` can be `last` for `promote` and `smt repeat`.

---

## 15. Troubleshooting

**"Code has changed, please commit your changes"**
You edited a tracked file. Commit it (`git add -A && git commit -m "..."`), then run again.

**A run says "No data produced"**
The renderer stopped with an error. The message is printed just above, and the record is
tagged `_failed_`. Usually it's a parameter typo or constants that collapse.

**"database is locked" or "disk I/O error"**
SQLite can have trouble with file locking on Windows folders shared into Docker. Move the
project into the WSL file system and run the same commands there:

1. Open the Ubuntu app (or run `wsl` in PowerShell).
2. Copy the project: `cp -r /mnt/c/Projects/attractor-studio ~/`
3. `cd ~/attractor-studio` and use the same `docker compose` commands.

In Explorer the folder is at `\\wsl$\Ubuntu\home\<you>\attractor-studio`. This is also faster.

**Port 8000 is already in use**
Change the left-hand port in `docker-compose.yml`, e.g. `"127.0.0.1:8080:8000"`, then open
`http://localhost:8080`.

**The gallery doesn't show a new image**
Refresh the page. If it still doesn't appear, check `smt list` to confirm the run finished.

**`exec ... no such file or directory` when the container starts**
A helper in `docker/` got Windows line endings. Rebuild with `docker compose build`; the
Dockerfile strips them.

**`smt repeat` says the record doesn't match**
Possible causes: the Docker image was rebuilt with different package versions since the
original run, or the original was made with uncommitted changes. Run
`smt diff --long ORIGINAL NEW` to see what differs.

**First render in a session is slow**
That's Numba compiling. Later runs in the same shell are fast.

**Git says "dubious ownership"**
The image marks `/project` as safe. If you mount the folder elsewhere, run
`git config --global --add safe.directory /your/path` inside the container.

**Docker Desktop won't start**
Make sure virtualisation is enabled in the BIOS and WSL 2 is installed
(`wsl --install` in an administrator PowerShell, then restart).

---

## 16. Backups

Your history lives in three places. Back up all three together:

| Folder | Contains | In Git? |
|---|---|---|
| `.git/` | Every version of the code and parameter files | — |
| `.smt/` | The Sumatra records (the gallery's database) | No |
| `Data/` | The rendered images | No |

The simplest backup is to copy the whole project folder while the gallery is stopped
(`docker compose down`).

Without `.git`, records can no longer be repeated or promoted. Without `.smt`, the gallery and
provenance are gone. Without `Data`, the records remain but the images are missing; renders
can be recreated with `smt repeat`.

---

## 17. Known limits

- **Not yet tested on Windows itself.** The project was tested end to end in Docker on Linux.
  The Windows-specific measures (line endings, file permissions, clock handling) are in place,
  but SQLite file locking on Windows folders is the most likely issue; the WSL fix is in
  [section 15](#15-troubleshooting).
- **Tested on a stand-in base image.** Testing used an Ubuntu image with Python 3.12.3 in
  place of the official `python:3.12.13-slim-bookworm`, which your first build will download.
  The rendered bytes were identical between the two Python setups tested.
- **`smt run` exits with success even when the renderer fails.** Check for "No data produced"
  or the `_failed_` tag.
- **Labels and gallery times are UTC.**
- **One run at a time.** Sumatra finds outputs by timestamp, so don't run two `smt run`
  commands at the same moment in the same project.
- **GPU unused**, by design (see [section 13](#13-performance-and-memory-on-your-pc)).
