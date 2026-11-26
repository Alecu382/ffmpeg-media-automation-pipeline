# Verified Termux Execution

**Result: PASS**

## Environment

- Device: Android phone (Termux)
- Android: `16`
- Python: `3.14.6`
- FFmpeg: `ffmpeg version 8.1.2 Copyright (c) 2000-2026 the FFmpeg developers`
- Termux detected: `True`
- Encoder: `libx264`
- Caption mode: `burned-in subtitles`

## Verified capabilities

- clean cuts
- audio loudness normalization
- pause / mistake section removal
- B-roll insertion
- video transitions + audio crossfade
- captions / subtitles
- audio/video timing correction
- 1080x1920 Shorts / Reels / TikTok export
- YouTube-ready 1080p export
- audio extraction
- compressed client preview

## Generated outputs

| File | Bytes | SHA-256 |
|---|---:|---|
| `output/clean_cut.mp4` | 2456740 | `6a659fa66f3eb0c58b005b25134009108865fb61862202bad7d4570f6b8cadc1` |
| `output/mistakes_removed.mp4` | 3132242 | `35490449282142b6248cb0fd858502cfc2fd702475eb414c5f4b99ef02bf65aa` |
| `output/broll_insert.mp4` | 2841653 | `35c20dc274d03d8b62a8dd4a115e969a02cb7552d5f89b33da04ad90cfb01b23` |
| `output/transition.mp4` | 1278039 | `f09261733c30932dea61d6cd441417f7234834528970982ce9a3bf9f0d141e94` |
| `output/captioned.mp4` | 4317214 | `0a3a57ab97a871edad41e4251bb2cc6d4630d2de354079ccbc4604c7aed433ab` |
| `output/audio_synced.mp4` | 3186645 | `9d374a410c5f3def874d87808fd2b5aa26c050c9ebbcdd28c747dde5e7978be0` |
| `output/vertical_1080x1920.mp4` | 1060237 | `48d957f8bbc27440870ebc2a2358c21ed4758bd3d7ab200ecffa6b27ba893e6d` |
| `output/youtube_1080p.mp4` | 6082090 | `acabaf3f2773e205c31013941ac5009d53081492b04aa5e5751c2e0ee4fe03ed` |
| `output/audio.mp3` | 289876 | `87f77748d8f104df694767ca6626e0b7722c16f29f91a296fda2e0a7c610afb0` |
| `output/preview_compressed.mp4` | 706715 | `d548714a959e5f4ec48dfe1dae262d6333b37d21ecd80b648fbf9e824f282e80` |

## Validation

This report was generated from a successful real execution of `portfolio_demo.py` on the Android device above.
