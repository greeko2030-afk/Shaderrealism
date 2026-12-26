# Real Depth (Minecraft 1.21.1, Fabric)

Fixed 3D depth on blocks, with no shader required. Each block model contains real geometry
(grooves and relief), so the FPS cost is low and nothing is compiled in real time.
Adding a light shader (Iris) later will make lights and shadows fall into these grooves.

## Blocks
| Block | What it has |
|---|---|
| Real Bricks | Brick wall with raked (recessed) mortar joints, running bond |
| Stone Setts | Granite sett paving, mortar joints below the surface (top face only) |
| Bark Log | Tree bark plates and furrows |

Creative tab: **Real Depth**.
Survival recipes: Real Bricks from `bricks` (stonecutter), Stone Setts from `granite` (stonecutter), Bark Log from `oak_log` (crafting table).

## Scale
- 1 block = 1 meter = 16 units, so **1 unit = 62.5 mm**.
- Real brick joints are only ~5-10 mm deep, which is less than 1/6 of a unit and nearly invisible.
  Only the *depth* is therefore multiplied by `DEPTH_BOOST = 3.0`.
  Change it in `tools/generate_assets.py` (1.0 = exact real-world depth) and run the script again.

## Building with GitHub Actions
1. Create a new GitHub repository and push all files from this folder.
2. Open the **Actions** tab; the `build` workflow runs automatically.
3. When it finishes, download the `.jar` from the run's **Artifacts -> realdepth-mod**.
4. With Minecraft 1.21.1, **Fabric Loader** and **Fabric API** installed, put the jar into your `mods` folder.

If the build fails, check the Actions log. If the Fabric API or Loader version is not found,
change the matching line in `gradle.properties`.

## Regenerating models and textures
```
pip install pillow
python tools/generate_assets.py
```
The 16x16 textures are simple placeholders. Replace the files in
`src/main/resources/assets/realdepth/textures/block/` with your own (keep the same file names and the models keep working).

## Sources (summary)
- **Brick:** UK brick 215 x 102.5 x 65 mm with 10 mm mortar joints (Wikipedia "Brick"; Taylor Maxwell, *Designing to Brickwork Dimensions*).
  Recessed/raked joints are pressed back 5 mm or more (designingbuildings.co.uk, "Pointing brickwork"); Indian standard IS 2212 specifies raking joints out to 10 mm.
  **10 mm** is used here. Bucket-handle joints are at most 4 mm (Architizer).
- **Granite setts:** typical size 100 mm wide x 200/250/300 mm long with 10-15 mm joints (Camden Council specs; Travis Perkins).
  A Shropshire Council detail finishes the joint mortar 5 mm below the sett top surface, so **5 mm** is used here.
- **Oak bark:** mature oak bark plates average ~9.3 cm long x 2.2 cm wide (USPTO plant patent, 'Tabor' oak).
  **No furrow depth figure was found**, so 15 mm is an **assumption**. Plates are enlarged ~3-4x to keep the model light.

## Known limits
- 4 bricks and 13 courses per block are used (real values are 4.44 and 13.33) so the pattern tiles at block borders.
- The brick model has ~233 elements; very large walls are heavier, so use Sodium on low-end PCs.
- This project has not been run in-game yet (the environment it was written in had no internet access).
