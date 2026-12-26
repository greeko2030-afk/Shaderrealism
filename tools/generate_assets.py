#!/usr/bin/env python3
"""
Real Depth - asset generator.

Usage:   python tools/generate_assets.py
(requires Pillow: pip install pillow)

Generates block models (JSON), textures, blockstates, loot tables, recipes, tags and lang files.
Edit the CONFIG section below and run again to get new depths / sizes.
"""
import json
import random
from pathlib import Path

from PIL import Image

# ===================== CONFIG =====================
# 1 block = 1 meter = 16 units  =>  1 unit = 62.5 mm
MM_PER_UNIT = 62.5

# Real relief depths (mm) are a tiny fraction of one texture pixel at 1x scale, so they are almost invisible.
# Only the *depth* is multiplied by this factor. Use 1.0 for exact real-world depth.
DEPTH_BOOST = 3.0
# ==================================================

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "src" / "main" / "resources"
MOD = "realdepth"
ASSETS = RES / "assets" / MOD
DATA = RES / "data" / MOD


def mm(v):
    return v / MM_PER_UNIT


DIRS = ["north", "south", "east", "west", "up", "down"]
OPP = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}

# ---------------------------------------------------------------
# Block definitions. Sources for depth_mm and joint sizes are listed in README.md ("Sources").
# ---------------------------------------------------------------
BLOCKS = {
    "real_bricks": dict(
        title="Real Bricks",
        faces=["north", "south", "east", "west"],
        # 4 bricks and 13 courses per 1 m block (pitch 250 mm / ~76.9 mm) so the pattern tiles across neighbouring blocks
        pu=4.0, pv=16 / 13, ju=mm(10), jv=mm(10), stagger="rows",
        depth_mm=10, jitter=0.0,
        tex=dict(feat="brick_face", core="mortar", flat="brick_face"),
        tool="pickaxe", recipe=("stonecutting", "minecraft:bricks"),
    ),
    "stone_setts": dict(
        title="Stone Setts",
        faces=["up"],
        # Granite sett: ~200x100 module, 12.5 mm joint (source range 10-15 mm), mortar 5 mm below the top surface
        pu=3.2, pv=1.6, ju=mm(12.5), jv=mm(12.5), stagger="rows",
        depth_mm=5, jitter=0.0,
        tex=dict(feat="granite_top", core="granite_joint", flat="granite_side"),
        tool="pickaxe", recipe=("stonecutting", "minecraft:granite"),
    ),
    "bark_log": dict(
        title="Bark Log",
        faces=["north", "south", "east", "west"],
        # Sized from oak bark plates (~93x22 mm); made ~3-4x larger and fewer to keep the model light
        pu=2.0, pv=4.0, ju=0.4, jv=0.5, stagger="cols",
        depth_mm=15, jitter=0.2,  # furrow depth is an ASSUMPTION (no figure found in sources)
        tex=dict(feat="bark", core="bark_core", flat="log_end"),
        tool="axe", recipe=("shapeless", "minecraft:oak_log"),
    ),
}


def write_json(path, obj, compact=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if compact:
            json.dump(obj, f, separators=(",", ":"), ensure_ascii=False)
        else:
            json.dump(obj, f, indent=2, ensure_ascii=False)


def r4(x):
    return round(x + 0.0, 4)


def to_world(face, u1, u2, v1, v2, d0, d1):
    """Face-local (u, v, depth) -> block-space (x, y, z). d0..d1 is measured inward from the outer surface."""
    if face == "north":
        return (u1, v1, d0), (u2, v2, d1)
    if face == "south":
        return (16 - u2, v1, 16 - d1), (16 - u1, v2, 16 - d0)
    if face == "west":
        return (d0, v1, u1), (d1, v2, u2)
    if face == "east":
        return (16 - d1, v1, 16 - u2), (16 - d0, v2, 16 - u1)
    if face == "up":
        return (u1, 16 - d1, v1), (u2, 16 - d0, v2)
    if face == "down":
        return (u1, d0, v1), (u2, d1, v2)
    raise ValueError(face)


def grid_units(spec):
    """Raised units (u1, u2, v1, v2) on one face, clipped to 0..16."""
    pu, pv, ju, jv = spec["pu"], spec["pv"], spec["ju"], spec["jv"]
    ncols, nrows = round(16 / pu), round(16 / pv)
    out = []

    def add(u1, u2, v1, v2):
        u1, u2 = max(u1, 0.0), min(u2, 16.0)
        v1, v2 = max(v1, 0.0), min(v2, 16.0)
        if u2 - u1 > 0.02 and v2 - v1 > 0.02:
            out.append((u1, u2, v1, v2))

    if spec["stagger"] == "rows":
        for r in range(nrows):
            off = pu / 2 if r % 2 else 0.0
            v1, v2 = r * pv + jv / 2, (r + 1) * pv - jv / 2
            for k in range(-1, ncols + 1):
                add(off + k * pu + ju / 2, off + (k + 1) * pu - ju / 2, v1, v2)
    else:  # "cols"
        for c in range(ncols):
            off = pv / 2 if c % 2 else 0.0
            u1, u2 = c * pu + ju / 2, (c + 1) * pu - ju / 2
            for k in range(-1, nrows + 1):
                add(u1, u2, off + k * pv + jv / 2, off + (k + 1) * pv - jv / 2)
    return out


def boundary_cull(d, lo, hi):
    eps = 1e-4
    return {
        "west": lo[0] < eps, "east": hi[0] > 16 - eps,
        "down": lo[1] < eps, "up": hi[1] > 16 - eps,
        "north": lo[2] < eps, "south": hi[2] > 16 - eps,
    }[d]


def build_model(name, spec):
    depth = mm(spec["depth_mm"]) * DEPTH_BOOST
    rng = random.Random(name)
    elements = []

    # --- core (floor of the grooves) ---
    lo, hi = [0.0, 0.0, 0.0], [16.0, 16.0, 16.0]
    for f in spec["faces"]:
        if f == "west": lo[0] = depth
        if f == "east": hi[0] = 16 - depth
        if f == "down": lo[1] = depth
        if f == "up": hi[1] = 16 - depth
        if f == "north": lo[2] = depth
        if f == "south": hi[2] = 16 - depth
    core_faces = {}
    for d in DIRS:
        if d in spec["faces"]:
            core_faces[d] = {"texture": "#core"}
        else:
            core_faces[d] = {"texture": "#flat", "cullface": d}
    elements.append({"from": [r4(v) for v in lo], "to": [r4(v) for v in hi], "faces": core_faces})

    # --- raised parts (bricks / setts / bark plates) ---
    for face in spec["faces"]:
        for (u1, u2, v1, v2) in grid_units(spec):
            o = rng.uniform(0, spec["jitter"]) if spec["jitter"] else 0.0
            a, b = to_world(face, u1, u2, v1, v2, o, depth)
            flo = [min(a[i], b[i]) for i in range(3)]
            fhi = [max(a[i], b[i]) for i in range(3)]
            faces = {}
            for d in DIRS:
                if d == OPP[face]:
                    continue  # inner face sits against the core and is never visible
                fd = {"texture": "#feat"}
                if boundary_cull(d, flo, fhi):
                    fd["cullface"] = d
                faces[d] = fd
            elements.append({"from": [r4(v) for v in flo], "to": [r4(v) for v in fhi], "faces": faces})

    t = spec["tex"]
    return {
        "parent": "minecraft:block/block",
        "textures": {
            "particle": f"{MOD}:block/{t['feat']}",
            "feat": f"{MOD}:block/{t['feat']}",
            "core": f"{MOD}:block/{t['core']}",
            "flat": f"{MOD}:block/{t['flat']}",
        },
        "elements": elements,
    }


# ---------------- textures (16x16 placeholders, replace freely) ----------------
def clamp(v):
    return max(0, min(255, int(v)))


def save_tex(name, fn, seed):
    rng = random.Random(seed)
    img = Image.new("RGB", (16, 16))
    px = img.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = tuple(clamp(c) for c in fn(x, y, rng))
    path = ASSETS / "textures" / "block" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def noisy(base, amp):
    def f(x, y, rng):
        n = rng.randint(-amp, amp)
        return (base[0] + n, base[1] + n, base[2] + n)
    return f


def brick_face(x, y, rng):
    n = rng.randint(-14, 14)
    c = (158 + n, 66 + n, 48 + n)
    if rng.random() < 0.06:
        c = (c[0] - 30, c[1] - 20, c[2] - 15)
    return c


def granite_top(x, y, rng):
    n = rng.randint(-14, 14)
    c = (128 + n, 124 + n, 126 + n)
    p = rng.random()
    if p < 0.07:
        c = (205, 172, 166)
    elif p < 0.13:
        c = (70, 68, 72)
    return c


def granite_side(x, y, rng):
    r, g, b = granite_top(x, y, rng)
    return (r - 12, g - 12, b - 12)


def make_bark():
    shade = {}

    def f(x, y, rng):
        if x not in shade:
            shade[x] = rng.randint(-18, 18)
        n = shade[x] + rng.randint(-8, 8)
        return (84 + n, 64 + n, 46 + n)
    return f


def log_end(x, y, rng):
    d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
    if d > 7.0:
        return (84, 64, 46)
    ring = int(d * 1.6) % 2
    base = (170, 135, 90) if ring == 0 else (150, 115, 72)
    n = rng.randint(-5, 5)
    return (base[0] + n, base[1] + n, base[2] + n)


def make_textures():
    save_tex("brick_face", brick_face, 1)
    save_tex("mortar", noisy((184, 178, 164), 10), 2)
    save_tex("granite_top", granite_top, 3)
    save_tex("granite_side", granite_side, 4)
    save_tex("granite_joint", noisy((140, 140, 138), 8), 5)
    save_tex("bark", make_bark(), 6)
    save_tex("bark_core", noisy((40, 30, 22), 6), 7)
    save_tex("log_end", log_end, 8)


# ---------------- remaining files ----------------
def make_misc():
    lang = {"itemGroup.realdepth.main": "Real Depth"}
    tags = {"pickaxe": [], "axe": []}

    for name, spec in BLOCKS.items():
        write_json(ASSETS / "models" / "block" / f"{name}.json", build_model(name, spec))
        write_json(ASSETS / "blockstates" / f"{name}.json",
                   {"variants": {"": {"model": f"{MOD}:block/{name}"}}})
        write_json(ASSETS / "models" / "item" / f"{name}.json", {"parent": f"{MOD}:block/{name}"})

        write_json(DATA / "loot_table" / "blocks" / f"{name}.json", {
            "type": "minecraft:block",
            "pools": [{
                "rolls": 1.0, "bonus_rolls": 0.0,
                "entries": [{"type": "minecraft:item", "name": f"{MOD}:{name}"}],
                "conditions": [{"condition": "minecraft:survives_explosion"}],
            }],
            "random_sequence": f"{MOD}:blocks/{name}",
        }, compact=False)

        kind, ing = spec["recipe"]
        if kind == "stonecutting":
            rec = {"type": "minecraft:stonecutting", "ingredient": {"item": ing},
                   "result": {"id": f"{MOD}:{name}", "count": 1}}
        else:
            rec = {"type": "minecraft:crafting_shapeless", "category": "building",
                   "ingredients": [{"item": ing}],
                   "result": {"id": f"{MOD}:{name}", "count": 1}}
        write_json(DATA / "recipe" / f"{name}.json", rec, compact=False)

        tags[spec["tool"]].append(f"{MOD}:{name}")
        lang[f"block.{MOD}.{name}"] = spec["title"]

    for tool, vals in tags.items():
        if vals:
            write_json(RES / "data" / "minecraft" / "tags" / "block" / "mineable" / f"{tool}.json",
                       {"replace": False, "values": vals}, compact=False)
    write_json(ASSETS / "lang" / "en_us.json", lang, compact=False)


if __name__ == "__main__":
    make_textures()
    make_misc()
    for name, spec in BLOCKS.items():
        depth = mm(spec["depth_mm"]) * DEPTH_BOOST
        print(f"{name}: relief depth = {spec['depth_mm']} mm real -> {depth:.3f} unit (boost x{DEPTH_BOOST})")
