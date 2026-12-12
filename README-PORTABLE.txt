GEOSTORY PORTABLE (1080p @ 30fps)
=================================

How to use on a new Windows PC:
1. Unzip this folder anywhere (e.g., C:\GeoStory).
2. Double-click `install.bat` (one-time setup: installs missing Python/FFmpeg/Node libs + geodata + edge-tts).
3. Put your narration script (any length!) into `input\script.txt`.
4. (Optional) Adjust voice or speed in `config.json`:
   - Fast documentary narrator: "voice": "en-US-AndrewNeural", "rate": "+16%"
   - Even faster: "rate": "+22%"
   - Deeper narrator: "voice": "en-US-ChristopherNeural", "rate": "+15%"
   - Higher sharpness (slower): "ssaa": 2.0
   - Map quality: "plate_tier": "auto" (uses real satellite/DEM relief when online, vector fallback offline)
5. Double-click `render_video.bat`.
   - Output video is saved to: `output\final_1080p_30fps.mp4`
   - If interrupted or restarted, double-clicking `render_video.bat` resumes automatically from the last saved frame.

Notes on render speed (1080p @ 30fps):
- 2-core laptop CPU: ~1.4 s/frame (~95 min for a 2-min video)
- 4-core CPU: ~0.2-0.5 s/frame (~3.5-6.5 hours for a 30-min video)
- 8+ core CPU: proportionally faster!
