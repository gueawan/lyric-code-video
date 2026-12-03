---
name: lyric-code-video
description: >-
  Create cinematic 60fps (720p or 1080p) vertical MP4 lyric-code videos in a 3D IDE
  style with animated per-lyric SVG wallpapers behind the code, 3D extruded pop-out
  text, spring-physics macro camera tracking, and original audio sync. Use when the
  user asks to create a lyric code video, typing code music video, or 3D IDE lyric
  animation synced to a song or reference video.
---

# Lyric Code Video (3D 60fps MP4)

Build cinematic vertical (9:16) 60fps MP4 lyric-code videos where song lyrics are typed inside a 3D code editor over animated per-lyric SVG wallpapers, with spring-physics macro camera motion, 3D extruded pop-out active lines, mirrored glass reflections, and exact audio synchronization.

## Prerequisites

- **Python 3.10+** with `playwright` (`pip install playwright`)
- **Chromium / Edge / Chrome** accessible to Playwright (`channel="msedge"`, `channel="chrome"`, or Playwright bundled Chromium)
- **FFmpeg & FFprobe** available on `PATH`

## Workflow

### Step 1: Inspect Reference Media & Extract Audio
1. Inspect the user's song or reference video with `ffprobe` to get exact `duration`, resolution, and audio codec.
2. Extract the original audio track cleanly without re-encoding:
   ```bash
   ffmpeg -i "<input_media>" -vn -c:a copy audio.m4a -y -loglevel error
   ```
3. Map out exact **start/end timestamps** for every lyric line and identify the song's **BPM** for subtle beat-synced pulses.

### Step 2: Design the Code & Per-Lyric Animated SVG Wallpapers
1. Translate each lyric line into expressive, valid-looking TypeScript (or the user's chosen language) with IDE details:
   - Syntax highlighting, inlay parameter/type hints, squiggly warnings/errors, inline diagnostic badges, git-blame notes, autocomplete popups, and hover signature tooltips.
   - End with a passing terminal panel reveal during the outro.
2. Place the animated SVG wallpaper **directly inside the IDE behind the code** inside a clipped container (`#wallpaper-clip`) pushed back in Z-space (`translateZ(-18px) scale(1.04)`), with `#ide { background: transparent; }` so the wallpaper is never occluded and produces real 3D parallax.
3. Author a distinct `<g id="wp-scene-N">` animated SVG scene for **every lyric line**, driven deterministically by time `t` inside `window.renderFrame(t)`.
4. **Liquid Background Transitions (Mandatory)**:
   - Never snap `stop-color` hex values in 1 frame. Use RGB hex interpolation (`lerpHex`) across a `1.6s` `smootherstep` window between adjacent scenes.
   - Cross-dissolve adjacent SVG scene groups over `1.6s` with subtle scale-bloom (`0.92 -> 1.0 -> 1.06`).

### Step 3: Build the Deterministic 60fps 3D Engine (`index.html`)
Use [templates/engine-template.html](./templates/engine-template.html) as the starting base. Every visual property must be a pure function of `t` inside `window.renderFrame(t)` (never rely on wall-clock CSS transitions or `requestAnimationFrame`).

Key engineering standards:
- **Spring-Physics Macro 3D Camera**: Precompute a 60Hz critically-damped spring trajectory (`TRACK[frame]`) tracking the gliding caret X/Y so line changes glide smoothly with natural inertia and velocity-based banking (`rotateY` / `rotateZ`). Typical macro angle: `perspective: 520px`, `rotateX: ~35deg`, `scale: ~2.1`, smoothly pulling back to `scale: ~0.72` for the finale.
- **Silky 60fps Sub-Pixel Typing**:
  - Use a continuous floating-point character count (`floatChars`) with a gentle musical ease curve.
  - Animate each newly appearing character (`age < 2.2`) with smooth `opacity`, `translate3d(0, dy, dz)`, `scale`, and brief keystroke brightness bloom.
  - Position a separate `#floating-caret` continuously using live `.code-text` `offsetWidth` minus fractional advance so the caret never drifts or jumps in coarse steps.
- **3D Pop-Out & Extruded Text**:
  - Keep `transform-style: preserve-3d` and `overflow: visible` on `#ide`, `.ide-foreground`, `.ide-body`, `.editor-main`, and `.code-area` (never put `overflow: hidden` on 3D ancestors).
  - Elevate the active lyric line (`translateZ(+18px) rotateX(-14deg)`) with a 6-layer Z-extrusion wall stack (`-1.5px` to `-9.0px`) and a blurred drop shadow projected onto the editor floor (`translateZ(-liftZ + 1px)`).
  - Render a soft mirrored glass reflection (`scaleY(-1)`) on the floor directly beneath the active line.
- **Per-Lyric FX**:
  - Caret typing sparks, expanding shockwave rings on chorus peaks, brief chromatic glitch + micro camera shake on error diagnostics, and atmospheric dimming on dark/quiet lyrics.
- **Performance Rule**: Avoid CSS `backdrop-filter: blur(...)` on large surfaces during software-composited headless rendering; use crisp semi-translucent dark fills instead for 4-6x faster frame capture.

### Step 4: Preview Spot-Check (Before Full Render)
Always render 5-6 key preview PNG frames first and visually inspect them to verify caret alignment, 3D extrusion readability, popup placement, and wallpaper visibility:
```bash
python scripts/render.py --html index.html --preview
```

### Step 5: Parallel 60fps Render & Audio Mux
Run the chunked parallel renderer (supports auto-resuming completed chunks if interrupted):
- **720p 60fps** (fast, ~3 min):
  ```bash
  python scripts/render.py --html index.html --audio audio.m4a --output output_720p_60fps.mp4 --duration 58.933 --scale 1.0 --workers 4
  ```
- **1080p Full HD 60fps** (native `1080x1920`, `CRF 16`):
  ```bash
  python scripts/render.py --html index.html --audio audio.m4a --output output_1080p_60fps.mp4 --duration 58.933 --scale 1.5 --crf 16 --workers 4
  ```

### Step 6: Verify Output
Confirm exact resolution, `60/1` frame rate, frame count, and audio stream with `ffprobe`, then remove temporary `chunks/`:
```bash
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of default=noprint_wrappers=1 output_1080p_60fps.mp4
```
