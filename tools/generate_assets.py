#!/usr/bin/env python3
"""
Real Depth - asset generator.

Usage:   python tools/generate_assets.py
(requires Pillow: pip install pillow)

Generates block models (JSON), textures, blockstates, loot tables, recipes, tags, lang files
and realdepth_blocks.json (the block registry list that the Java code reads at startup).
Edit the CONFIG section or the block tables below and run again.
"""
import json
import math
import random
from pathlib import Path

from PIL import Image

# ===================== CONFIG =====================
# 1 block = 1 meter = 16 units  =>  1 unit = 62.5 mm
MM_PER_UNIT = 62.5

# Applies to the "manufactured" blocks (bricks, setts, bark): real relief depths (mm) are a tiny
# fraction of one texture pixel at 1x scale, so only the *depth* is multiplied by this factor.
DEPTH_BOOST = 3.0

# Rock blocks: number of relief cells per face edge (cell = 16 / ROCK_GRID units).
# Lower = lighter models (better for low-end PCs), higher = finer relief.
ROCK_GRID = 8

# "pebbles" rock kind (cobblestone, mossy cobblestone, cobbled deepslate):
# number of individual stones per block face. Lower = lighter models.
PEBBLES_PER_FACE = 16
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

# For each relief face: the world direction of the (u1, u2, v1, v2) edges of a cell.
EDGE_DIR = {
    "north": ("west", "east", "down", "up"),
    "south": ("east", "west", "down", "up"),
    "west": ("north", "south", "down", "up"),
    "east": ("south", "north", "down", "up"),
    "up": ("west", "east", "north", "south"),
    "down": ("west", "east", "north", "south"),
}

# ---------------------------------------------------------------
# Manufactured blocks (bricks / setts / bark). Sources: see README.md ("Sources").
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
        props=dict(hardness=2.0, resistance=6.0, sound="stone", map="COLOR_RED", requires_tool=True),
    ),
    "stone_setts": dict(
        title="Stone Setts",
        faces=["up"],
        # Granite sett: ~200x100 module, 12.5 mm joint (source range 10-15 mm), mortar 5 mm below the top surface
        pu=3.2, pv=1.6, ju=mm(12.5), jv=mm(12.5), stagger="rows",
        depth_mm=5, jitter=0.0,
        tex=dict(feat="granite_top", core="granite_joint", flat="granite_side"),
        tool="pickaxe", recipe=("stonecutting", "minecraft:granite"),
        props=dict(hardness=2.5, resistance=6.0, sound="stone", map="STONE", requires_tool=True),
    ),
    "bark_log": dict(
        title="Bark Log",
        faces=["north", "south", "east", "west"],
        # Sized from oak bark plates (~93x22 mm); made ~3-4x larger and fewer to keep the model light
        pu=2.0, pv=4.0, ju=0.4, jv=0.5, stagger="cols",
        depth_mm=15, jitter=0.2,  # furrow depth is an ASSUMPTION (no figure found in sources)
        tex=dict(feat="bark", core="bark_core", flat="log_end"),
        tool="axe", recipe=("shapeless", "minecraft:oak_log"),
        props=dict(hardness=2.0, resistance=2.0, sound="wood", map="WOOD", requires_tool=False),
    ),
}

# ---------------------------------------------------------------
# Phase 1: category "Stone & Underground".
# Rock relief values (d1/d2 = relief depth levels in units) are ARTISTIC ESTIMATES scaled for
# visibility, not measured data. Vanilla textures are reused (minecraft:block/...).
# kind: noise | cobble | pebbles | strata | ridges
# ---------------------------------------------------------------
ROCK_DEFAULTS = dict(kind="noise", scale=3.0, t1=0.42, t2=0.72, pts=9, hardness=1.5, resistance=6.0,
                     sound="stone", map="STONE", tier="none", crystal=None, drop=None,
                     unbreakable=False, ingredient=None)


def rock(id_, title, tex, d1, d2, **kw):
    spec = dict(ROCK_DEFAULTS)
    spec.update(kw)
    spec.update(id=id_, title=title, tex=tex, d1=d1, d2=d2)
    return spec


MC = "minecraft:block/"
# ore drops: item, min count, max count, fortune formula
ORES = [
    ("coal", "Coal", MC + "coal_block", "stone", ("minecraft:coal", 1, 1, "ore_drops")),
    ("iron", "Iron", MC + "raw_iron_block", "stone", ("minecraft:raw_iron", 1, 1, "ore_drops")),
    ("copper", "Copper", MC + "raw_copper_block", "stone", ("minecraft:raw_copper", 2, 5, "ore_drops")),
    ("gold", "Gold", MC + "raw_gold_block", "iron", ("minecraft:raw_gold", 1, 1, "ore_drops")),
    ("redstone", "Redstone", MC + "redstone_block", "iron", ("minecraft:redstone", 4, 5, "uniform_bonus_count")),
    ("lapis", "Lapis", MC + "lapis_block", "stone", ("minecraft:lapis_lazuli", 4, 9, "ore_drops")),
    ("diamond", "Diamond", MC + "diamond_block", "iron", ("minecraft:diamond", 1, 1, "ore_drops")),
    ("emerald", "Emerald", MC + "emerald_block", "iron", ("minecraft:emerald", 1, 1, "ore_drops")),
]

ROCKS = [
    rock("real_stone", "Real Stone", MC + "stone", 0.5, 1.1, ingredient="minecraft:stone"),
    rock("real_cobblestone", "Real Cobblestone", MC + "cobblestone", 0.0, 3.0, kind="pebbles",
         hardness=2.0, ingredient="minecraft:cobblestone"),
    rock("real_mossy_cobblestone", "Real Mossy Cobblestone", MC + "mossy_cobblestone", 0.0, 3.0, kind="pebbles",
         hardness=2.0, ingredient="minecraft:mossy_cobblestone"),
    rock("real_deepslate", "Real Deepslate", MC + "deepslate", 0.5, 1.1, kind="strata", hardness=3.0,
         sound="deepslate", map="DEEPSLATE", ingredient="minecraft:deepslate"),
    rock("real_cobbled_deepslate", "Real Cobbled Deepslate", MC + "cobbled_deepslate", 0.0, 3.0, kind="pebbles",
         hardness=3.5, sound="deepslate", map="DEEPSLATE", ingredient="minecraft:cobbled_deepslate"),
    rock("real_andesite", "Real Andesite", MC + "andesite", 0.4, 0.9, ingredient="minecraft:andesite"),
    rock("real_diorite", "Real Diorite", MC + "diorite", 0.4, 0.9, map="QUARTZ", ingredient="minecraft:diorite"),
    rock("real_granite", "Real Granite", MC + "granite", 0.5, 1.1, map="DIRT", ingredient="minecraft:granite"),
    rock("real_tuff", "Real Tuff", MC + "tuff", 0.6, 1.3, scale=4.0, sound="tuff", map="TERRACOTTA_GRAY",
         ingredient="minecraft:tuff"),
    rock("real_calcite", "Real Calcite", MC + "calcite", 0.2, 0.5, hardness=0.75, resistance=0.75,
         sound="calcite", map="TERRACOTTA_WHITE", ingredient="minecraft:calcite"),
    rock("real_dripstone_block", "Real Dripstone Block", MC + "dripstone_block", 0.5, 1.1, kind="ridges",
         resistance=1.0, sound="dripstone", map="TERRACOTTA_BROWN", ingredient="minecraft:dripstone_block"),
]
for _id, _name, _crystal, _tier, _drop in ORES:
    ROCKS.append(rock(f"real_{_id}_ore", f"Real {_name} Ore", MC + "stone", 0.5, 1.1, hardness=3.0, resistance=3.0,
                      tier=_tier, crystal=_crystal, drop=_drop, ingredient=f"minecraft:{_id}_ore"))
ROCKS.append(rock("real_ancient_debris", "Real Ancient Debris", MC + "ancient_debris_side", 0.6, 1.3,
                  hardness=30.0, resistance=1200.0, sound="debris", map="COLOR_BROWN", tier="diamond",
                  ingredient="minecraft:ancient_debris"))
ROCKS.append(rock("real_bedrock", "Real Bedrock", MC + "bedrock", 0.8, 1.8, unbreakable=True))


# Every rock block uses the deep "pebbles" relief. style = stone shape, depth = pit depth in units.
DEEP_STYLE = {
    "real_stone": ("angular", 2.4),
    "real_cobblestone": ("boulder", 3.0),
    "real_mossy_cobblestone": ("boulder", 3.0),
    "real_deepslate": ("slab", 2.6),
    "real_cobbled_deepslate": ("boulder", 3.0),
    "real_andesite": ("angular", 2.2),
    "real_diorite": ("angular", 2.2),
    "real_granite": ("angular", 2.6),
    "real_tuff": ("blob", 2.4),
    "real_calcite": ("blob", 1.4),
    "real_dripstone_block": ("column", 2.6),
    "real_ancient_debris": ("angular", 2.8),
    "real_bedrock": ("rubble", 3.2),
}
for _spec in ROCKS:
    _style, _depth = DEEP_STYLE.get(_spec["id"], ("angular", 2.4) if _spec["id"].endswith("_ore") else (None, None))
    if _style:
        _spec.update(kind="pebbles", style=_style, d1=0.0, d2=_depth)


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


def boundary_cull(d, lo, hi):
    eps = 1e-4
    return {
        "west": lo[0] < eps, "east": hi[0] > 16 - eps,
        "down": lo[1] < eps, "up": hi[1] > 16 - eps,
        "north": lo[2] < eps, "south": hi[2] > 16 - eps,
    }[d]


# =====================================================================
# Manufactured blocks (bricks / setts / bark)
# =====================================================================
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


# =====================================================================
# Rock blocks (Phase 1): height-field relief on all six faces
# =====================================================================
def value_noise_grid(rng, g, scale):
    n = int(g / scale) + 2
    lat = [[rng.random() for _ in range(n)] for _ in range(n)]

    def sample(x, y):
        fx, fy = x / scale, y / scale
        i, j = int(fx), int(fy)
        tx, ty = fx - i, fy - j
        a, b, c, d = lat[j][i], lat[j][i + 1], lat[j + 1][i], lat[j + 1][i + 1]
        top, bot = a + (b - a) * tx, c + (d - c) * tx
        return top + (bot - top) * ty

    return [[sample(x + 0.5, y + 0.5) for x in range(g)] for y in range(g)]


def rock_levels(spec, face):
    """Depth level grid [row][col]: 0 = flush with the surface, 1 = shallow pit, 2 = deepest (core)."""
    rng = random.Random(f"{spec['id']}:{face}")
    g = ROCK_GRID
    kind = spec["kind"]
    if kind == "cobble":
        pts = [(rng.uniform(0, g), rng.uniform(0, g)) for _ in range(spec["pts"])]
        grid = []
        for y in range(g):
            row = []
            for x in range(g):
                ds = sorted(math.hypot(x + 0.5 - px, y + 0.5 - py) for px, py in pts)
                edge = ds[1] - ds[0]
                row.append(2 if edge < 0.55 else (1 if edge < 1.1 else 0))
            grid.append(row)
        return grid
    noise = value_noise_grid(rng, g, spec["scale"])
    if kind == "strata":
        ph = rng.uniform(0, 6.28)
        vals = [[0.55 * (0.5 + 0.5 * math.sin(y * 1.9 + ph)) + 0.45 * noise[y][x] for x in range(g)] for y in range(g)]
    elif kind == "ridges":
        ph = rng.uniform(0, 6.28)
        vals = [[0.55 * (0.5 + 0.5 * math.sin(x * 1.9 + ph)) + 0.45 * noise[y][x] for x in range(g)] for y in range(g)]
    else:
        vals = noise
    t1, t2 = spec["t1"], spec["t2"]
    return [[0 if v < t1 else (1 if v < t2 else 2) for v in row] for row in vals]


def build_rock_model(spec):
    if spec["kind"] == "pebbles":
        return build_pebble_model(spec)
    g = ROCK_GRID
    cell = 16.0 / g
    dmax = spec["d2"]
    depths = [0.0, spec["d1"], spec["d2"]]
    elements = []

    # core: everything deeper than the deepest pit floor
    elements.append({
        "from": [r4(dmax)] * 3, "to": [r4(16 - dmax)] * 3,
        "faces": {d: {"texture": "#all"} for d in DIRS},
    })

    for face in DIRS:
        grid = rock_levels(spec, face)
        ud1, ud2, vd1, vd2 = EDGE_DIR[face]
        for j in range(g):
            i = 0
            while i < g:
                lv = grid[j][i]
                k = i
                while k + 1 < g and grid[j][k + 1] == lv:
                    k += 1
                if depths[lv] < dmax - 1e-6:
                    sides = []
                    if i == 0 or grid[j][i - 1] > lv:
                        sides.append(ud1)
                    if k == g - 1 or grid[j][k + 1] > lv:
                        sides.append(ud2)
                    if j == 0 or any(grid[j - 1][x] > lv for x in range(i, k + 1)):
                        sides.append(vd1)
                    if j == g - 1 or any(grid[j + 1][x] > lv for x in range(i, k + 1)):
                        sides.append(vd2)
                    a, b = to_world(face, i * cell, (k + 1) * cell, j * cell, (j + 1) * cell, depths[lv], dmax)
                    flo = [min(a[n], b[n]) for n in range(3)]
                    fhi = [max(a[n], b[n]) for n in range(3)]
                    outer = {"texture": "#all"}
                    if depths[lv] < 1e-6:
                        outer["cullface"] = face
                    faces = {face: outer}
                    for d in sides:
                        fd = {"texture": "#all"}
                        if boundary_cull(d, flo, fhi):
                            fd["cullface"] = d
                        faces[d] = fd
                    elements.append({"from": [r4(v) for v in flo], "to": [r4(v) for v in fhi], "faces": faces})
                i = k + 1

    textures = {"particle": "#all", "all": spec["tex"]}
    if spec["crystal"]:
        textures["crystal"] = spec["crystal"]
        elements.extend(crystal_elements(spec, dmax))
    return {"parent": "minecraft:block/block", "textures": textures, "elements": elements}


# Stone shapes used by the "pebbles" rock kind.
#   r: half-width range (units)      asp: (u, v) stretch of the footprint
#   tilt: chance a stone is tilted   spin: add a 45-degree copy (rounder outline)
#   top_max: max height variation of the stone tops (units)
PEBBLE_STYLES = {
    "boulder": dict(r=(1.7, 2.5), asp=(1.0, 1.0), tilt=0.6, spin=True, top_max=1.1),     # rounded cobbles
    "angular": dict(r=(1.9, 2.8), asp=(1.0, 1.0), tilt=0.35, spin=False, top_max=1.1),   # chunky broken rock
    "slab": dict(r=(1.5, 2.2), asp=(1.8, 0.75), tilt=0.25, spin=False, top_max=0.9),     # wide flat plates
    "blob": dict(r=(2.4, 3.2), asp=(1.0, 1.0), tilt=0.7, spin=True, top_max=0.8),        # soft large lumps
    "column": dict(r=(1.4, 2.0), asp=(0.65, 1.8), tilt=0.2, spin=False, top_max=1.1),    # vertical ridges
    "rubble": dict(r=(1.5, 2.3), asp=(1.0, 1.0), tilt=0.75, spin=True, top_max=1.1),     # rough broken rubble
}


def build_pebble_model(spec):
    """Deep relief made of individual stones on all six faces (see PEBBLE_STYLES).

    The gaps between stones show the dark inset core, which gives real depth without any shader.
    """
    rng = random.Random(spec["id"] + ":pebbles")
    style = PEBBLE_STYLES[spec["style"]]
    dmax = spec["d2"]
    normal_axis = {"north": "z", "south": "z", "east": "x", "west": "x", "up": "y", "down": "y"}
    elements = [{
        "from": [r4(dmax)] * 3, "to": [r4(16 - dmax)] * 3,
        "faces": {d: {"texture": "#all"} for d in DIRS},
    }]

    def add_box(face, cu, cv, hu, hv, top, bottom, rot_axis=None, angle=0.0):
        a, b = to_world(face, cu - hu, cu + hu, cv - hv, cv + hv, top, bottom)
        lo = [min(a[n], b[n]) for n in range(3)]
        hi = [max(a[n], b[n]) for n in range(3)]
        faces = {}
        for d in DIRS:
            if d == OPP[face]:
                continue
            fd = {"texture": "#all"}
            if rot_axis is None and boundary_cull(d, lo, hi):
                fd["cullface"] = d
            faces[d] = fd
        el = {"from": [r4(x) for x in lo], "to": [r4(x) for x in hi], "faces": faces}
        if rot_axis:
            origin = [(lo[n] + hi[n]) / 2 for n in range(3)]
            el["rotation"] = {"origin": [r4(x) for x in origin], "axis": rot_axis, "angle": angle}
        elements.append(el)

    for face in DIRS:
        stones = []
        tries = 0
        while len(stones) < PEBBLES_PER_FACE and tries < 4000:
            tries += 1
            r = rng.uniform(*style["r"])
            hu, hv = r * style["asp"][0], r * style["asp"][1]
            cu = rng.uniform(hu + 0.7, 16 - hu - 0.7)
            cv = rng.uniform(hv + 0.7, 16 - hv - 0.7)
            rad = (hu + hv) / 2
            if all(math.hypot(cu - s[0], cv - s[1]) >= (rad + s[4]) * 0.72 for s in stones):
                stones.append((cu, cv, hu, hv, rad))
        for (cu, cv, hu, hv, rad) in stones:
            top = rng.uniform(0.0, style["top_max"]) if rng.random() < 0.75 else 0.0
            if rng.random() < style["tilt"]:
                top = max(top, 0.8)  # a tilted stone rises ~0.8 unit at one edge; keep it near the surface
                axis = rng.choice([c for c in "xyz" if c != normal_axis[face]])
                add_box(face, cu, cv, hu, hv, top, dmax, axis, rng.choice([-22.5, 22.5]))
            else:
                add_box(face, cu, cv, hu, hv, top, dmax)
            if style["spin"]:
                # smaller copy spun 45 degrees around the face normal -> octagon-like outline
                add_box(face, cu, cv, hu * 0.82, hv * 0.82, top + 0.2, dmax, normal_axis[face], 45.0)

    textures = {"particle": "#all", "all": spec["tex"]}
    if spec["crystal"]:
        textures["crystal"] = spec["crystal"]
        elements.extend(crystal_elements(spec, dmax))
    return {"parent": "minecraft:block/block", "textures": textures, "elements": elements}


def crystal_elements(spec, dmax):
    """Small tilted gem shards that poke out of the rock (like the ore clusters in reference screenshots)."""
    rng = random.Random(spec["id"] + ":crystals")
    normal_axis = {"north": "z", "south": "z", "east": "x", "west": "x", "up": "y", "down": "y"}
    out = []
    for face in rng.sample(DIRS, 3):
        for _ in range(rng.randint(2, 3)):
            w, h = rng.uniform(1.6, 3.2), rng.uniform(1.6, 3.2)
            u, v = rng.uniform(1.0, 16 - 1.0 - w), rng.uniform(1.0, 16 - 1.0 - h)
            prot = rng.uniform(0.3, 1.0)  # how far it sticks out beyond the surface (units)
            a, b = to_world(face, u, u + w, v, v + h, -prot, dmax)
            lo = [min(a[n], b[n]) for n in range(3)]
            hi = [max(a[n], b[n]) for n in range(3)]
            axis = rng.choice([x for x in "xyz" if x != normal_axis[face]])
            angle = rng.choice([-45.0, -22.5, 22.5, 45.0])
            origin = [(lo[n] + hi[n]) / 2 for n in range(3)]
            out.append({
                "from": [r4(x) for x in lo], "to": [r4(x) for x in hi],
                "rotation": {"origin": [r4(x) for x in origin], "axis": axis, "angle": angle},
                "faces": {d: {"texture": "#crystal"} for d in DIRS},
            })
    return out


# =====================================================================
# Placeholder textures for the manufactured blocks (16x16, replace freely)
# =====================================================================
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


# =====================================================================
# Remaining files: blockstates, item models, loot, recipes, tags, lang, registry list
# =====================================================================
def loot_self(name):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1.0, "bonus_rolls": 0.0,
            "entries": [{"type": "minecraft:item", "name": f"{MOD}:{name}"}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
        "random_sequence": f"{MOD}:blocks/{name}",
    }


def loot_ore(name, drop):
    item, cmin, cmax, formula = drop
    funcs = []
    if cmin != cmax:
        funcs.append({"function": "minecraft:set_count",
                      "count": {"type": "minecraft:uniform", "min": float(cmin), "max": float(cmax)}, "add": False})
    bonus = {"function": "minecraft:apply_bonus", "enchantment": "minecraft:fortune", "formula": f"minecraft:{formula}"}
    if formula == "uniform_bonus_count":
        bonus["parameters"] = {"bonusMultiplier": 1}
    funcs.append(bonus)
    funcs.append({"function": "minecraft:explosion_decay"})
    silk = {"condition": "minecraft:match_tool", "predicate": {"predicates": {
        "minecraft:enchantments": [{"enchantments": "minecraft:silk_touch", "levels": {"min": 1}}]}}}
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1.0, "bonus_rolls": 0.0,
            "entries": [{"type": "minecraft:alternatives", "children": [
                {"type": "minecraft:item", "name": f"{MOD}:{name}", "conditions": [silk]},
                {"type": "minecraft:item", "name": item, "functions": funcs},
            ]}],
        }],
        "random_sequence": f"{MOD}:blocks/{name}",
    }


def make_misc():
    lang = {"itemGroup.realdepth.main": "Real Depth"}
    tags = {"pickaxe": [], "axe": []}
    tiers = {"stone": [], "iron": [], "diamond": []}
    registry = []

    def common(name, title, model, tool, tier):
        write_json(ASSETS / "models" / "block" / f"{name}.json", model)
        write_json(ASSETS / "blockstates" / f"{name}.json", {"variants": {"": {"model": f"{MOD}:block/{name}"}}})
        write_json(ASSETS / "models" / "item" / f"{name}.json", {"parent": f"{MOD}:block/{name}"})
        tags[tool].append(f"{MOD}:{name}")
        if tier in tiers:
            tiers[tier].append(f"{MOD}:{name}")
        lang[f"block.{MOD}.{name}"] = title

    def recipe(name, kind, ing):
        if kind == "stonecutting":
            rec = {"type": "minecraft:stonecutting", "ingredient": {"item": ing},
                   "result": {"id": f"{MOD}:{name}", "count": 1}}
        else:
            rec = {"type": "minecraft:crafting_shapeless", "category": "building",
                   "ingredients": [{"item": ing}], "result": {"id": f"{MOD}:{name}", "count": 1}}
        write_json(DATA / "recipe" / f"{name}.json", rec, compact=False)

    for name, spec in BLOCKS.items():
        common(name, spec["title"], build_model(name, spec), spec["tool"], "none")
        write_json(DATA / "loot_table" / "blocks" / f"{name}.json", loot_self(name), compact=False)
        recipe(name, *spec["recipe"])
        p = spec["props"]
        registry.append(dict(id=name, hardness=p["hardness"], resistance=p["resistance"], sound=p["sound"],
                             map=p["map"], tool=spec["tool"], tier="none",
                             requires_tool=p["requires_tool"], unbreakable=False))

    for spec in ROCKS:
        name = spec["id"]
        common(name, spec["title"], build_rock_model(spec), "pickaxe", spec["tier"])
        if not spec["unbreakable"]:
            loot = loot_ore(name, spec["drop"]) if spec["drop"] else loot_self(name)
            write_json(DATA / "loot_table" / "blocks" / f"{name}.json", loot, compact=False)
        if spec["ingredient"]:
            recipe(name, "stonecutting", spec["ingredient"])
        registry.append(dict(id=name, hardness=spec["hardness"], resistance=spec["resistance"], sound=spec["sound"],
                             map=spec["map"], tool="pickaxe", tier=spec["tier"], requires_tool=True,
                             unbreakable=spec["unbreakable"]))

    mineable = RES / "data" / "minecraft" / "tags" / "block"
    for tool, vals in tags.items():
        if vals:
            write_json(mineable / "mineable" / f"{tool}.json", {"replace": False, "values": vals}, compact=False)
    for tier, vals in tiers.items():
        if vals:
            write_json(mineable / f"needs_{tier}_tool.json", {"replace": False, "values": vals}, compact=False)
    write_json(ASSETS / "lang" / "en_us.json", lang, compact=False)
    write_json(RES / "realdepth_blocks.json", {"blocks": registry}, compact=False)


if __name__ == "__main__":
    make_textures()
    make_misc()
    print(f"manufactured blocks: {len(BLOCKS)}, rock blocks: {len(ROCKS)}")
