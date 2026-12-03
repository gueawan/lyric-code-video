[Uploading README.md…]()
# lyric-code-video

An agent skill and deterministic 60fps renderer for building vertical (9:16) lyric-code videos in a 3D IDE style. Song lyrics are typed inside a code editor over animated per-lyric SVG wallpapers, with spring-physics macro camera tracking, 3D extruded pop-out active lines, mirrored glass reflections, and original audio synchronization.

## What is inside

```text
lyric-code-video/
├── SKILL.md                        # Agent instructions and workflow
├── README.md                       # Setup and CLI usage guide
├── scripts/
│   └── render.py                   # Parallel Playwright + FFmpeg 60fps renderer
└── templates/
    └── engine-template.html        # 3D IDE + SVG wallpaper + spring camera template
```

## Features

- Deterministic `window.renderFrame(t)` rendering at 60fps (720x1280 or native 1080x1920)
- Critically-damped 60Hz spring camera that tracks the typing caret with natural inertia and banking
- 3D Z-extruded pop-out active lines with floor shadows and mirrored glass reflection
- Animated per-lyric SVG wallpapers placed directly behind the code with RGB color interpolation
- Sub-pixel gliding caret, character entrance bloom, and per-lyric visual effects (sparks, shockwaves, error glitch, eclipse dim)
- Chunked multi-worker rendering with automatic resume if a render is interrupted

## Prerequisites

- Python 3.10+
- Playwright (`pip install playwright`)
- Microsoft Edge, Google Chrome, or Playwright Chromium (`playwright install chromium`)
- `ffmpeg` and `ffprobe` available on `PATH`

## Installation

### Global installation (all projects)

Copy this folder into your global agent skills directory:

- Windows (PowerShell):
  ```powershell
  Copy-Item -Recurse -Force .\lyric-code-video "$HOME\.gemini\config\skills\lyric-code-video"
  ```
- macOS / Linux:
  ```bash
  mkdir -p ~/.gemini/config/skills
  cp -r ./lyric-code-video ~/.gemini/config/skills/lyric-code-video
  ```

### Project-level installation

Copy the folder into `.agents/skills/lyric-code-video` inside any repository.

## Quick start (CLI)

1. Extract audio from your source song or reference video:
   ```bash
   ffmpeg -i input.mp4 -vn -c:a copy audio.m4a -y -loglevel error
   ```
2. Copy `templates/engine-template.html` to `index.html`, then edit `LINES`, `SCENES`, and the SVG `<g id="wp-scene-N">` layers to match your song's lyrics, timestamps, and BPM.
3. Render preview frames first to check layout, caret alignment, and 3D depth:
   ```bash
   python scripts/render.py --html index.html --preview
   ```
4. Render the final 60fps MP4 with audio:
   - 720p (720x1280):
     ```bash
     python scripts/render.py --html index.html --audio audio.m4a --output output_720p_60fps.mp4 --duration 58.933 --scale 1.0 --workers 4
     ```
   - 1080p Full HD (1080x1920, CRF 16):
     ```bash
     python scripts/render.py --html index.html --audio audio.m4a --output output_1080p_60fps.mp4 --duration 58.933 --scale 1.5 --crf 16 --workers 4
     ```

If your machine uses Chrome or Playwright's bundled Chromium instead of Edge, pass `--channel chrome` or `--channel bundled`.

## Using with an AI coding agent

Once installed, ask your agent:

> Create a 1080p 60fps 3D lyric-code video for this song with animated per-lyric SVG wallpapers behind the code.

The agent loads `SKILL.md`, inspects your audio/video with `ffprobe`, builds the timed 3D scene from `templates/engine-template.html`, checks preview PNGs, and renders the final MP4 using `scripts/render.py`.
