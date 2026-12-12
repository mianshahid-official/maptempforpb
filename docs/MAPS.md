# Maps (real geography, built from real data)

`python3 engine/geo/find_region.py "Falkland"`  -> official name + padded bbox.
`python3 engine/geo/build_plate.py --name falklands --bbox -68 -57 -52 -47 --biome tundra --water cold --relief 0.9 --width 3600 --out workspace/<project>/plates`

Output: `<name>.png` (plate), `.json` (projection meta), `_regions.json` (country polygons), `_borders.json`, `_land.png`.
* Real coastlines + borders always (Natural Earth via npm `world-atlas`). Relief/bathymetry: real DEM (AWS Terrarium tiles) when the network allows, otherwise procedural relief inside the real coastline. `setup` prints which tier you have; the plate JSON stores `tier`.
* `--biome` temperate|tundra|tropical|desert|boreal|arctic|mixed  `--water` tropical|temperate|cold  `--relief` 0..2 (vector tier only).
* **Plate coverage rule**: the plate must be >= 2.2x wider/taller than the widest camera view you use (rotation and pitch reveal extra ground). Plates fade to deep ocean at the edge, but never let the camera reach it for long. For a world-scale opening make a wide plate (e.g. bbox 100 degrees wide, `--width 4096`), then separate close plates for zoomed-in shots (cut between them with a zoom/whip transition).
* Max sharpness: ~1.3 screen px per plate px. Closer than that = soft. Rule of thumb: `view_km >= plate_width_px_km / 3`; for tighter views build a tighter plate (`--bbox` smaller).
* Width 3600-4096 px is the sweet spot (build time ~10-40 s).
* Region names for highlights come from `<name>_regions.json` (substring match, case-insensitive). Disputed territories: highlight with a dashed `border` + neutral label; show each side's claim as its own `region`/`arrow` in a different colour - never take sides in the visuals.

## Camera language for map shots (all required over a video)
establishing swoop (rotate + pitch + zoom) -> spotlight build-up (dim 0.5 / boost 1.22) -> outline-draw then colour flood on the key region -> route/arrow draws with icon -> measure line / counter / bars for numbers -> pull-out to show scale. Never two consecutive map shots with the same camera path.

## Notes from production
* Use `engine/geostory/helpers.py` `G(plate)` to snap actors: `.land(lon,lat,depth_km)`, `.sea(lon,lat,offshore_km)`, `.rand_land(bbox,n,seed,depth,mind)`; never place a character at a hand-typed lon/lat without snapping.
* Plates need the real coastline for the whole area, including huge landmasses (Europe/Africa/Americas) - the builder clips polygons before rasterising (an older bug made big continents vanish).
* Wide "journey" plates (e.g. UK -> South Atlantic) should be at least 2.2x wider than the widest view; build them at `--width 4096` and expect ~4 km/px - keep those views short.
* The ocean already shimmers, has sun glints and drifting cloud shadows; do not add extra decorative layers over the sea.

## v2.1: plates for tiny places and huge views
* **Tiny feature (rock, islet, building)**: Natural Earth cannot show it. Build a dedicated close-up plate: `python3 engine/geo/make_closeup_plate.py <name> <half_width_m> <px>` (edit the centre lon/lat + outline inside; see examples/rockall). Use TWO scales: `rockc` 480 m @ 0.1 m/px for views <= 0.13 km and `rockm` 1.2 km @ 0.2 m/px for 0.2-0.6 km. Cut between them with a `zoom` transition. Never let a view exceed the plate (edges show).
* **Wide establishing shots** need a BIG plate (`natw`: bbox 62 x 32 deg, `--width 5400 --max_tiles 900`) - a small plate shows its straight edge. Keep each plate's views inside its bbox with margin for pitch/rot.
* **Clean sea (no blotches)**: `build_plate.py --ocean_smooth 30-40 --deep_flat_m 200`. Seamount/bank shading reads as stains in an empty ocean; flatten everything deeper than the shelf. Sea in synthetic plates must be a flat gradient (no fbm). Film grain is only ~1.1 (white noise std 4.5 became h264 blotches).
* antimeridian bug fixed in `build_plate.py` (Eurasia ring painted a world-wide strip / dropped Europe).

## v2.2: historical maps, close plates, supersampling
* **Historical borders**: Natural Earth only has modern borders. Draw historical areas as lon/lat polygons from river/city anchors (see `examples/poland/geo_hist.py`: Commonwealth 1771, partition slices, Prussia, ...) and let `zonefill` clip them to land (`land_only`) and to the parent state (`clip`). State in the delivery notes that they are schematic (~30-50 km).
* **Flat plains look like a colour wash**: run `engine/geo/postproc_plate.py <plate>` (keeps `<plate>_raw.png`) - adds a soft field/forest patchwork and a river line (edit the V list for your river).
* **City-level close-ups** need their own plate (`wsw`: 4x3.2 deg at 0.07 km/px). Wide establishing shots need a big plate (`eur`: 62x30 deg). A tall 9:16 view needs plate height: view_km*1.78 must fit the bbox latitude span.
* **4K feel**: final renders use `ssaa 2.0` (about 1 s/frame/core). Hard-coded px sizes are multiplied by `K` (= ss) in scene.py; add `* K` to any new px constant.
