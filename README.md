# OpenSourceCourse

OpenSourceCourse2026THUFall · Group 3 · S12350212 陳彥宇 · S12350248 張庭毓 · S13350147 王柏瀚

**可重現式程序藝術生成與奇異吸引子探索系統**
(Reproducible Procedural Art Generation & Strange Attractor Explorer)

The project has two stages:

| Stage | Folder | What it shows |
|---|---|---|
| 1. Sumatra setup test | `sumatra/` | Installing Sumatra, `init`, `run`, `list`, `diff`, `repeat` on a small test script |
| 2. Attractor Studio | repository root | The art system: Clifford, De Jong and Hopalong attractors rendered from JSON files, tracked by Sumatra, run in Docker |

---

# Attractor Studio (stage 2)

Strange-attractor images from JSON parameter files. [Sumatra](https://github.com/open-research/sumatra)
records every render with its Git commit, package versions, parameters and output hash,
and `smtweb` shows them as a gallery.

For the full explanation, see [GUIDE.md](GUIDE.md).

## Start (Windows)

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it.
2. Clone this repository (branch `attractor-studio`) somewhere such as `C:\Projects`.
3. Open PowerShell in the folder and run:

```powershell
docker compose up -d --build          # gallery at http://localhost:8000
docker compose run --rm studio        # a shell for rendering
```

The first start builds the image, then creates the Git repository and the Sumatra project.
You don't need Git or Python on Windows. Stop the gallery with `docker compose down`.

## Workflow

Type these in the studio shell.

**1. Explore at 960x540.** Any parameter can be overridden on the command line:

```bash
smt run params/clifford_base.json -r "first look"
smt run params/clifford_base.json a=-1.7 b=1.8 c=-0.9 d=-0.4 -r "wider arcs"
for a in -1.3 -1.5 -1.7 -1.9; do smt run params/clifford_base.json a=$a -r "sweep a"; done
```

**2. Pick a winner** in the gallery (Image View) and copy its label:

```bash
smt tag winner 20261215-040017
```

**3. Re-render it at 4K** with the draft's own parameters and commit:

```bash
promote 20261215-040017               # 3840x2160, tagged "final"
promote 20261215-040017 scale=8       # 7680x4320
```

**4. Prove it reproduces:**

```bash
smt repeat 20261215-040017            # "The new record exactly matches the original."
```

Images are saved in `Data/<label>/`. Labels and gallery times are in UTC.

After editing a tracked file, commit before the next run. Sumatra refuses to run otherwise,
because the commit in the record would not match the code:

```bash
git add -A && git commit -m "New palette"
```

## Parameters

| Name | Meaning |
|---|---|
| `name` | Start of the output file name |
| `attractor` | `clifford`, `dejong` or `hopalong` |
| `a` `b` `c` `d` | The attractor's constants; try -3 to 3 (Hopalong ignores `d`) |
| `width` `height` | Draft size in pixels |
| `scale` | Multiplies both; 4 turns the draft into 4K |
| `samples_per_pixel` | Higher is smoother and slower |
| `seed` | Starting points of the orbits |
| `margin` | Empty border, as a fraction of the image |
| `rotate` | `true` swaps the axes, for tall shapes |
| `exposure` | Higher lifts faint regions |
| `white` | Density shown at full brightness; lower is brighter |
| `gamma` | Above 1 deepens shadows |
| `background` `palette` | `#rrggbb` colours; the palette runs from short jumps to long ones |

The formulas:

- Clifford: `x' = sin(a y) + c cos(a x)`, `y' = sin(b x) + d cos(b y)`
- De Jong: `x' = sin(a y) - cos(b x)`, `y' = sin(c x) - cos(d y)`
- Hopalong: `x' = y - sign(x) sqrt(|b x - c|)`, `y' = a - x`

## Good to know

- **Back up `.git`, `.smt` and `Data`.** Together they are your history. `.smt` and `Data`
  are not in Git.
- **Rebuild after changing** `requirements.txt`, `Dockerfile` or `docker/`:
  `docker compose build`. Changing package versions can change the output.
- **"database is locked" or "disk I/O error":** SQLite can struggle on Windows folders.
  Move the project into WSL (for example `\\wsl$\Ubuntu\home\you\attractor-studio`) and
  run the same commands from there.
- **The GPU is not used.** Rendering runs on all CPU cores, which gives the same bytes on
  every machine.
