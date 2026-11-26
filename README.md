# FFmpeg Media Automation Pipeline

Verified Python + FFmpeg media automation workflow executed directly in Termux on Android.

## Verified environment

- Android phone (Termux)
- Android 16
- Python 3.14.6
- FFmpeg 8.1.2
- Termux

## Demonstrated capabilities

- clean video cuts
- timeline cleanup / mistake removal
- B-roll insertion
- video transitions and audio crossfades
- burned-in subtitles
- audio/video timing correction
- loudness normalization
- 1080x1920 Shorts / Reels / TikTok export
- YouTube-ready 1080p export
- MP3 audio extraction
- compressed client previews

## Run

    pkg install python ffmpeg git
    python portfolio_demo.py

## Verification

sample_report.json contains the results of a real successful run on Android/Termux, including output metadata and SHA-256 hashes.

Run result: PASS - 10 generated outputs.

## Files

- portfolio_demo.py - full verified workflow
- ffmpeg_media_demo.py - original compact demo
- sample_report.json - real execution report
