# maptempforpb

Portable **GeoStory Studio** setup (`1080p @ 30fps`) plus standalone flat map & data-card animation scripts.

## Quick Start (Windows)
1. Double-click `install.bat` (one-time install of missing Python/FFmpeg/Node dependencies, `edge-tts`, and Natural Earth geodata).
2. Paste your narration script into `input/script.txt` (any length).
3. Optional: adjust voice, pacing (`rate`), `fps`, `ssaa`, `crf`, or `plate_tier` in `config.json`.
4. Double-click `render_video.bat` to generate `output/final_1080p_30fps.mp4`.

## Standalone Clip Scripts (`clips/`)
- `clips/make_germany_dots.py` — 4s 1080p @ 30fps flat Germany outline with dual-origin pulsing gold-dot wave spread (using real Natural Earth borders).
- `clips/make_datacard.py` — 4s 1080p @ 30fps flat dark-navy bar-chart comparison card using bundled Inter fonts.
- `clips/make_raccoon_clip.py` — 4s 1080p @ 30fps slow push-in documentary animation utility for a keyframe image.

## Repo Layout
- `engine/` — GeoStory rendering engine, map plate builder, character generator, 3D environment toolkit, and fonts/assets.
- `docs/` — Production rules and reference guides.
- `setup/` — Installer scripts and dependency manifests (`requirements.txt`, `package.json`).
- `templates/` — Example character and environment configs.
- `auto_produce.py` — End-to-end automated pipeline (`script.txt` → neural TTS → map plate → `scenes.json` → `1080p @ 30fps` MP4).
- `install.bat` / `render_video.bat` / `config.json` — One-click Windows launchers and configuration.
