# Environments (realistic 3D plates, rendered with Three.js)

`node engine/env3d/render_env.js <spec.json> <outdir>` renders PBR scenes (soft shadows, image-based lighting, procedural wood/stone/marble/brick/fabric/grass textures, fake AO contact shadows, ACES tone-mapping).
Put the result in `workspace/<project>/envs/<name>/` and copy the spec there as `spec.json` (the engine reads views/anchors/walkable/fg_z from it).

## Spec
```json
{ "kind":"room" | "outdoor", "seed":4, "exposure":1.0, "fg_z":-1.0,
  "room":{"w":9,"d":7,"h":3.8,"wall":"panel|plaster|stone|brick","wallColor":9136693,"floor":"parquet|marble|carpet|stone","floorColor":..,"ceiling":"beams|plain","wainscot":true},
  "windows":[{"wall":"back|left|right","x":-1.6,"w":2.4,"h":2.2,"y":0.8,"view":{"sky":"day|dusk|night|overcast","view":"sea|city|garden|mountains|plain"},"sun":true}],
  "props":[ {"type":"desk","pos":[1.6,0,-1.6],"w":2.4,"layer":"fg","rotY":0,"scale":1} ... ],
  "views":[ {"name":"main","pos":[0.5,1.75,4.6],"look":[0.4,1.25,-2],"fov":38,"width":2880,"height":1620} ],
  "walkable":[[x0,z0,x1,z1]], "blocked":[[x0,z0,x1,z1]] }
```
* colors are integers (0xRRGGBB written as decimal) - in JSON use decimal numbers.
* Units are METERS. y is up. Floor is y=0. The camera looks toward -z by default (back wall at z = -d/2).
* **Render each view at the aspect of the target format**: 16x9 -> width 2880,height 1620 (1.5x supersample); 9x16 -> 1620x2880. Never reuse a 16:9 plate for 9:16: design a separate view (camera closer, characters framed vertically).
* `layer:"fg"` props are rendered into `<view>_fg.png` (transparent) and drawn IN FRONT of characters that stand behind them (desk, railing, foreground crates). Set `fg_z` to the z of their front face; characters with z >= fg_z are drawn in front of the fg layer.
* **Camera move in 3D**: give a view a `path` and the engine uses real perspective frames: `{"name":"dolly","path":{"frames":36,"from":{"pos":[..],"look":[..],"fov":38},"to":{"pos":[..],"look":[..],"fov":34}},"width":..,"height":..}` (frames are interpolated 12 fps -> 30 fps, ~3 s per frame to render; use for hero moves only, 24-48 frames).

## Room props (`kind:"room"`)
desk{w,d,color} table{w,d} chair{color,fabric} bookshelf{w,h} globe flag{w,color,paint} painting{w,h} mapwall{w,h} column{h,r} curtain{w,h,color} plant rug{w,d,color} lamp{drop,intensity} chandelier podium throne door fireplace window.
## Outdoor (`kind:"outdoor"`)
`sky`: day|dusk|night|overcast|storm. `terrain`:{ground:grass|sand|snow|rock|cobble, relief, size, shore:{dir:"z-",at,w}} ; `water`:{level,color}; props: tree{kind:broad|pine,h} rock{s} house{w,d,h,wall,roof} warehouse tower fort tent ship{l,w,hull,cargo} dock crane flagpole{h,w,color} fence truck cannon.
Outdoor cameras: stay at 1.7-6 m height for ground-level story scenes, 20-60 m for harbour/battlefield overviews; always check the render.

## Realism checklist (the AI must pass ALL before using an environment)
1. Era + place accurate (props, architecture, flags, uniforms match the story's date and country).
2. Rich: >= 12 props in a room (rugs, books, maps, lamps, curtains, plants, frames) / >= 15 props outdoors; no empty wall > 2 m wide.
3. Light direction obvious (window sun patch or sun shadows), shadows on the floor under every object, colour temperature matches mood.
4. Scale sane: door 2.1 m, desk 0.75 m, character 1.25-1.4 m (stylised), ships/vehicles proportionate.
5. Camera at human eye height for interiors (1.5-1.8 m), 28-45 deg fov. Run `python3 engine/tools/env_grid.py <env dir> main` and place characters ON the grid inside `walkable`.
6. Look at the PNG. If it looks like a toy box, add props, change lighting, change the camera - iterate (max ~4 rounds per environment).

## 9:16 specifics
Render each view at 1620x2880 (1.5x of 1080x1920). Camera ~ pos [0,1.6,5.2], look [0,1.35,-3], fov 56 (visible width at the characters' depth is only ~+-1.2 m). Characters `height_m` ~1.0, x within +-0.7. Put windows/pictures high on the back wall, furniture at the sides, keep the centre floor clear. Props that block the camera view of characters must be `layer:"fg"` only if they are low (tables) - set `fg_z` accordingly.
