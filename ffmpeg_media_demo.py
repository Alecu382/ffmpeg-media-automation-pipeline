import json
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "source"
OUT = BASE / "output"
SRC.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

input_file = SRC / "input.mp4"

def run(cmd):
    subprocess.run(cmd, check=True)

# Generate a synthetic 12-second test video if no input exists.
if not input_file.exists():
    run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30",
        "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000",
        "-t", "12",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        str(input_file)
    ])

# 1) Create a 5-second clip.
run([
    "ffmpeg", "-y", "-ss", "00:00:02", "-i", str(input_file),
    "-t", "5",
    "-c:v", "libx264", "-preset", "veryfast",
    "-c:a", "aac",
    str(OUT / "clip_5s.mp4")
])

# 2) Create vertical 1080x1920 output.
run([
    "ffmpeg", "-y", "-i", str(input_file),
    "-vf", "scale=1080:-2,pad=1080:1920:0:(oh-ih)/2:black",
    "-t", "6",
    "-c:v", "libx264", "-preset", "veryfast",
    "-c:a", "aac",
    str(OUT / "vertical_1080x1920.mp4")
])

# 3) Extract audio.
run([
    "ffmpeg", "-y", "-i", str(input_file),
    "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
    str(OUT / "audio.mp3")
])

# 4) Create compressed preview.
run([
    "ffmpeg", "-y", "-i", str(input_file),
    "-vf", "scale=640:-2",
    "-c:v", "libx264", "-crf", "30", "-preset", "veryfast",
    "-c:a", "aac", "-b:a", "96k",
    str(OUT / "preview_compressed.mp4")
])

report = {
    "input": str(input_file.name),
    "outputs": [
        "clip_5s.mp4",
        "vertical_1080x1920.mp4",
        "audio.mp3",
        "preview_compressed.mp4"
    ],
    "workflow": [
        "trim",
        "vertical resize/pad",
        "audio extraction",
        "compression"
    ]
}
(OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

print("=== FFMPEG MEDIA AUTOMATION DEMO ===")
for name in report["outputs"]:
    p = OUT / name
    print(f"{name}: {p.stat().st_size} bytes")
print("report.json created")
