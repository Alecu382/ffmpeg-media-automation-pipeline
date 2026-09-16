#!/usr/bin/env python3

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source"
OUT = ROOT / "output"

SRC.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)


def run(*args):
    cmd = [str(x) for x in args]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def capture(*args):
    return subprocess.run(
        [str(x) for x in args],
        check=True,
        text=True,
        capture_output=True,
    ).stdout


def command_exists(name):
    return shutil.which(name) is not None


def ffmpeg_has_encoder(name):
    text = capture("ffmpeg", "-hide_banner", "-encoders")
    return name in text


def ffmpeg_has_filter(name):
    text = capture("ffmpeg", "-hide_banner", "-filters")
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == name:
            return True
    return False


def video_encoding_args():
    if ffmpeg_has_encoder("libx264"):
        return [
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "22",
            "-pix_fmt", "yuv420p",
        ]

    return [
        "-c:v", "mpeg4",
        "-q:v", "4",
        "-pix_fmt", "yuv420p",
    ]


def duration(path):
    value = capture(
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path,
    ).strip()

    return round(float(value), 3)


def probe(path):
    raw = capture(
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "stream=index,codec_type,codec_name,width,height",
        "-show_entries",
        "format=duration,size",
        "-of", "json",
        path,
    )

    return json.loads(raw)


def sha256(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()


def getprop(name):
    if not command_exists("getprop"):
        return None

    result = subprocess.run(
        ["getprop", name],
        text=True,
        capture_output=True,
    )

    value = result.stdout.strip()
    return value or None


def create_sources():
    main = SRC / "input.mp4"
    broll = SRC / "broll.mp4"
    captions = SRC / "captions.srt"

    enc = video_encoding_args()

    if not main.exists():
        run(
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", "testsrc2=size=1280x720:rate=30",
            "-f", "lavfi",
            "-i", "sine=frequency=880:sample_rate=48000",
            "-t", "12",
            *enc,
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            main,
        )

    if not broll.exists():
        run(
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", "smptebars=size=1280x720:rate=30",
            "-f", "lavfi",
            "-i", "sine=frequency=440:sample_rate=48000",
            "-t", "4",
            *enc,
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            broll,
        )

    captions.write_text(
        """1
00:00:00,500 --> 00:00:02,500
Termux + FFmpeg automation

2
00:00:03,000 --> 00:00:05,500
Cuts, captions, B-roll and exports

3
00:00:06,000 --> 00:00:08,500
Reproducible CLI workflow
""",
        encoding="utf-8",
    )

    return main, broll, captions


def main():
    if not command_exists("ffmpeg"):
        raise SystemExit("ERROR: ffmpeg not installed")

    if not command_exists("ffprobe"):
        raise SystemExit("ERROR: ffprobe not installed")

    main_video, broll_video, captions_file = create_sources()

    enc = video_encoding_args()

    outputs = []
    capabilities = []

    # ------------------------------------------------
    # 1. CLEAN CUT + AUDIO NORMALIZATION
    # ------------------------------------------------

    clean = OUT / "clean_cut.mp4"

    run(
        "ffmpeg", "-y",
        "-ss", "1",
        "-i", main_video,
        "-t", "7",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        *enc,
        "-c:a", "aac",
        clean,
    )

    outputs.append(clean)
    capabilities += [
        "clean cuts",
        "audio loudness normalization",
    ]

    # ------------------------------------------------
    # 2. REMOVE PAUSE / MISTAKE SEGMENTS
    # ------------------------------------------------

    mistake_removed = OUT / "mistakes_removed.mp4"

    filter_complex = (
        "[0:v]trim=start=0:end=3,setpts=PTS-STARTPTS[v0];"
        "[0:a]atrim=start=0:end=3,asetpts=PTS-STARTPTS[a0];"
        "[0:v]trim=start=4:end=7,setpts=PTS-STARTPTS[v1];"
        "[0:a]atrim=start=4:end=7,asetpts=PTS-STARTPTS[a1];"
        "[0:v]trim=start=8:end=11,setpts=PTS-STARTPTS[v2];"
        "[0:a]atrim=start=8:end=11,asetpts=PTS-STARTPTS[a2];"
        "[v0][a0][v1][a1][v2][a2]"
        "concat=n=3:v=1:a=1[v][a]"
    )

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "[a]",
        *enc,
        "-c:a", "aac",
        mistake_removed,
    )

    outputs.append(mistake_removed)
    capabilities.append("pause / mistake section removal")

    # ------------------------------------------------
    # 3. B-ROLL INSERTION
    # ------------------------------------------------

    broll_output = OUT / "broll_insert.mp4"

    filter_complex = (
        "[0:v]trim=0:4,setpts=PTS-STARTPTS[v0];"
        "[0:a]atrim=0:4,asetpts=PTS-STARTPTS[a0];"
        "[1:v]trim=0:2,setpts=PTS-STARTPTS[v1];"
        "[1:a]atrim=0:2,asetpts=PTS-STARTPTS[a1];"
        "[0:v]trim=6:10,setpts=PTS-STARTPTS[v2];"
        "[0:a]atrim=6:10,asetpts=PTS-STARTPTS[a2];"
        "[v0][a0][v1][a1][v2][a2]"
        "concat=n=3:v=1:a=1[v][a]"
    )

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-i", broll_video,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "[a]",
        *enc,
        "-c:a", "aac",
        broll_output,
    )

    outputs.append(broll_output)
    capabilities.append("B-roll insertion")

    # ------------------------------------------------
    # 4. VIDEO + AUDIO TRANSITION
    # ------------------------------------------------

    transition = OUT / "transition.mp4"

    filter_complex = (
        "[0:v]trim=0:4,setpts=PTS-STARTPTS,"
        "fps=30,settb=AVTB,format=yuv420p[v0];"

        "[1:v]trim=0:4,setpts=PTS-STARTPTS,"
        "fps=30,settb=AVTB,format=yuv420p[v1];"

        "[v0][v1]"
        "xfade=transition=fade:duration=0.75:offset=3.25[v];"

        "[0:a]atrim=0:4,asetpts=PTS-STARTPTS[a0];"
        "[1:a]atrim=0:4,asetpts=PTS-STARTPTS[a1];"

        "[a0][a1]"
        "acrossfade=d=0.75[a]"
    )

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-i", broll_video,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "[a]",
        *enc,
        "-c:a", "aac",
        transition,
    )

    outputs.append(transition)
    capabilities.append("video transitions + audio crossfade")

    # ------------------------------------------------
    # 5. CAPTIONS
    # ------------------------------------------------

    caption_output = OUT / "captioned.mp4"

    caption_mode = "sidecar"

    if ffmpeg_has_filter("subtitles"):
        escaped = str(captions_file).replace("\\", "\\\\")
        escaped = escaped.replace(":", "\\:")
        escaped = escaped.replace("'", "\\'")

        run(
            "ffmpeg", "-y",
            "-i", main_video,
            "-vf", f"subtitles='{escaped}'",
            *enc,
            "-c:a", "copy",
            caption_output,
        )

        caption_mode = "burned-in subtitles"

    else:
        shutil.copy2(main_video, caption_output)
        shutil.copy2(
            captions_file,
            OUT / "captioned.srt",
        )

        caption_mode = "SRT sidecar captions"

    outputs.append(caption_output)
    capabilities.append("captions / subtitles")

    # ------------------------------------------------
    # 6. AUDIO SYNC CORRECTION
    # ------------------------------------------------

    synced = OUT / "audio_synced.mp4"

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-filter_complex",
        "[0:a]atrim=start=0.65,"
        "asetpts=PTS-STARTPTS,"
        "apad[a]",
        "-map", "0:v:0",
        "-map", "[a]",
        "-t", "8",
        "-c:v", "copy",
        "-c:a", "aac",
        synced,
    )

    outputs.append(synced)
    capabilities.append("audio/video timing correction")

    # ------------------------------------------------
    # 7. VERTICAL SOCIAL MEDIA EXPORT
    # ------------------------------------------------

    vertical = OUT / "vertical_1080x1920.mp4"

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-t", "6",
        "-vf",
        "scale=1080:-2,"
        "pad=1080:1920:0:(oh-ih)/2:black",
        "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=11",
        *enc,
        "-c:a", "aac",
        vertical,
    )

    outputs.append(vertical)
    capabilities.append(
        "1080x1920 Shorts / Reels / TikTok export"
    )

    # ------------------------------------------------
    # 8. YOUTUBE 1080P EXPORT
    # ------------------------------------------------

    youtube = OUT / "youtube_1080p.mp4"

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-vf",
        "scale=1920:1080:"
        "force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "-af",
        "loudnorm=I=-14:TP=-1:LRA=11",
        *enc,
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        youtube,
    )

    outputs.append(youtube)
    capabilities.append("YouTube-ready 1080p export")

    # ------------------------------------------------
    # 9. AUDIO EXTRACTION
    # ------------------------------------------------

    audio = OUT / "audio.mp3"

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-vn",
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        audio,
    )

    outputs.append(audio)
    capabilities.append("audio extraction")

    # ------------------------------------------------
    # 10. COMPRESSED PREVIEW
    # ------------------------------------------------

    preview = OUT / "preview_compressed.mp4"

    run(
        "ffmpeg", "-y",
        "-i", main_video,
        "-vf", "scale=640:-2",
        "-c:v", "libx264"
        if ffmpeg_has_encoder("libx264")
        else "mpeg4",
        "-c:a", "aac",
        "-b:a", "96k",
        preview,
    )

    outputs.append(preview)
    capabilities.append("compressed client preview")

    # ------------------------------------------------
    # BUILD VALIDATION REPORT
    # ------------------------------------------------

    result_files = []

    for path in outputs:
        data = {
            "file": str(path.relative_to(ROOT)),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        }

        if path.suffix.lower() in {".mp4", ".mov", ".mkv"}:
            data["duration_seconds"] = duration(path)
            data["probe"] = probe(path)

        result_files.append(data)

    report = {
        "project": "ffmpeg-media-automation-pipeline",

        "run_status": "PASS",

        "executed_on": {
            "termux_detected":
                os.environ.get("PREFIX", "")
                .startswith("/data/data/com.termux"),

            "android_version":
                getprop("ro.build.version.release"),

            "device_model":
                getprop("ro.product.model"),

            "python":
                sys.version.split()[0],

            "platform":
                platform.platform(),

            "ffmpeg":
                capture("ffmpeg", "-version")
                .splitlines()[0],
        },

        "video_encoder":
            "libx264"
            if ffmpeg_has_encoder("libx264")
            else "mpeg4",

        "caption_mode": caption_mode,

        "capabilities_demonstrated":
            capabilities,

        "outputs":
            result_files,
    }

    report_path = OUT / "report.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    # Also keep an actual run report in repository root.
    (ROOT / "sample_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print()
    print("===========================================")
    print(" PORTFOLIO DEMO COMPLETE")
    print("===========================================")
    print("STATUS: PASS")
    print("Termux:", report["executed_on"]["termux_detected"])
    print("Device:", report["executed_on"]["device_model"])
    print("Android:", report["executed_on"]["android_version"])
    print("Caption mode:", caption_mode)
    print()
    print("Outputs:")

    for item in result_files:
        print(
            f" - {item['file']} "
            f"({item['bytes']} bytes)"
        )


if __name__ == "__main__":
    main()
