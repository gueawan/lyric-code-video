import argparse
import concurrent.futures
import shutil
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright


def probe_frames(video_path: Path) -> int:
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=nb_frames",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            text=True,
        ).strip()
        return int(out) if out.isdigit() else -1
    except Exception:
        return -1


def launch_browser(p, channel: str):
    if channel and channel.lower() != "bundled":
        return p.chromium.launch(channel=channel)
    return p.chromium.launch()


def render_preview(html_path: Path, previews_dir: Path, scale: float, width: int, height: int, channel: str, times: list[float]):
    previews_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = launch_browser(p, channel)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale)
        page.goto(html_path.resolve().as_uri())
        for t in times:
            page.evaluate(f"window.renderFrame({t:.6f})")
            out = previews_dir / f"preview_{t:.1f}s.png"
            page.screenshot(path=str(out), type="png", animations="disabled")
            print(f"Saved {out}")
        browser.close()


def render_chunk(args):
    (
        worker_id, start_frame, end_frame, html_uri, chunks_dir,
        fps, scale, width, height, crf, channel, timeout_ms
    ) = args
    chunk_mp4 = Path(chunks_dir) / f"chunk_{worker_id:02d}.mp4"
    count = end_frame - start_frame

    if chunk_mp4.exists() and probe_frames(chunk_mp4) == count:
        print(f"[Worker {worker_id}] Reusing completed {chunk_mp4.name} ({count} frames)", flush=True)
        return str(chunk_mp4)

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "-",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        str(chunk_mp4),
    ]
    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    t0 = time.time()
    with sync_playwright() as p:
        browser = launch_browser(p, channel)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale)
        page.goto(html_uri)
        for idx, frame in enumerate(range(start_frame, end_frame)):
            t = frame / fps
            page.evaluate(f"window.renderFrame({t:.6f})")
            jpg = page.screenshot(type="jpeg", quality=93, timeout=timeout_ms, animations="disabled")
            proc.stdin.write(jpg)
            if (idx + 1) % 120 == 0 or idx + 1 == count:
                elapsed = time.time() - t0
                fps_now = (idx + 1) / max(elapsed, 0.01)
                print(f"[Worker {worker_id}] {idx + 1}/{count} frames ({fps_now:.1f} fps)", flush=True)
        browser.close()

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"Worker {worker_id} ffmpeg failed: {err}")
    return str(chunk_mp4)


def main():
    parser = argparse.ArgumentParser(description="Deterministic 60fps Lyric-Code Video Renderer")
    parser.add_argument("--html", required=True, help="Path to index.html implementing window.renderFrame(t)")
    parser.add_argument("--audio", help="Path to audio file (.m4a/.mp3/.wav) to mux")
    parser.add_argument("--output", default="output_60fps.mp4", help="Output MP4 path")
    parser.add_argument("--duration", type=float, default=58.933333, help="Video duration in seconds")
    parser.add_argument("--fps", type=int, default=60, help="Target frame rate (default: 60)")
    parser.add_argument("--width", type=int, default=720, help="Logical viewport width (default: 720)")
    parser.add_argument("--height", type=int, default=1280, help="Logical viewport height (default: 1280)")
    parser.add_argument("--scale", type=float, default=1.5, help="Device scale factor (1.0=720p, 1.5=1080p)")
    parser.add_argument("--crf", type=int, default=16, help="x264 CRF quality (lower is sharper, default: 16)")
    parser.add_argument("--workers", type=int, default=4, help="Parallel worker processes (default: 4)")
    parser.add_argument("--channel", default="msedge", help="Browser channel: msedge, chrome, or bundled")
    parser.add_argument("--timeout", type=int, default=120000, help="Per-frame screenshot timeout in ms")
    parser.add_argument("--keep-chunks", action="store_true", help="Keep temporary chunk MP4 files")
    parser.add_argument("--preview", action="store_true", help="Render sample preview PNGs instead of full video")
    parser.add_argument("--preview-times", default="2.6,10.2,24.5,28.8,41.2,57.5", help="Comma-separated preview timestamps")
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    out_path = Path(args.output).resolve()
    work_dir = out_path.parent

    if args.preview:
        times = [float(x.strip()) for x in args.preview_times.split(",") if x.strip()]
        render_preview(html_path, work_dir / "previews", args.scale, args.width, args.height, args.channel, times)
        return

    chunks_dir = work_dir / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    total_frames = int(round(args.duration * args.fps))
    chunk_size = (total_frames + args.workers - 1) // args.workers
    html_uri = html_path.as_uri()

    tasks = []
    for w in range(args.workers):
        s = w * chunk_size
        e = min(total_frames, (w + 1) * chunk_size)
        if s < e:
            tasks.append((
                w, s, e, html_uri, str(chunks_dir),
                args.fps, args.scale, args.width, args.height,
                args.crf, args.channel, args.timeout,
            ))

    out_w, out_h = int(args.width * args.scale), int(args.height * args.scale)
    print(f"Rendering {total_frames} frames at {out_w}x{out_h} @ {args.fps}fps using {len(tasks)} workers...", flush=True)
    t0 = time.time()

    with concurrent.futures.ProcessPoolExecutor(max_workers=len(tasks)) as ex:
        chunk_files = list(ex.map(render_chunk, tasks))

    concat_list = chunks_dir / "concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for cf in sorted(chunk_files):
            cf_posix = cf.replace("\\", "/")
            f.write(f"file '{cf_posix}'\n")

    mux_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list)]
    if args.audio:
        mux_cmd += ["-i", str(Path(args.audio).resolve()), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
    else:
        mux_cmd += ["-c:v", "copy"]
    mux_cmd += ["-movflags", "+faststart", str(out_path)]

    print("Concatenating chunks and muxing audio...", flush=True)
    subprocess.run(mux_cmd, check=True)

    if not args.keep_chunks:
        shutil.rmtree(chunks_dir, ignore_errors=True)

    total_time = time.time() - t0
    print(f"DONE! Saved {out_path} in {total_time:.1f}s ({total_frames / total_time:.1f} eff fps)")


if __name__ == "__main__":
    main()
