# lecture-to-viral-shorts

An agent skill (Claude Code + Codex) that turns long lecture / screen-share recordings into
viral-ready **YouTube Shorts / Instagram Reels**:

- finds the best explanation of a topic via robust chunked Whisper transcription (`large-v3-turbo`,
  quality-checked chunks with automatic fallback models; works with Hindi/Hinglish)
- cuts 30 s or ~60 s multi-clip portrait shorts: shared screen on top, presenter webcam below
- reel-style highlighted captions on the split line - English by default (translated per spoken
  phrase, exactly timed), or Hinglish on request
- original, royalty-free synthesized background music + whoosh/pop/flash effects
- transparent logo watermark (top-right)
- hook title card at the start that doubles as the thumbnail / reel cover (+ JPG)
- neon "motion-designer showreel" maths motion graphics replacing the screen panel
- viral file names, YouTube titles/descriptions/tags, Instagram captions/hashtags

## Requirements
macOS or Linux, `ffmpeg`, Python 3.9+. `scripts/setup_env.sh` creates a venv with
`faster-whisper`, `Pillow`, `numpy`. Fonts default to macOS system fonts (Arial Black, Times New Roman);
change the paths at the top of `scripts/mg_engine.py` / `--font` in `captions.py` on Linux.

## Install
```bash
git clone https://github.com/<you>/lecture-to-viral-shorts ~/.agents/skills/lecture-to-viral-shorts
ln -s ~/.agents/skills/lecture-to-viral-shorts ~/.claude/skills/lecture-to-viral-shorts   # Claude Code
ln -s ~/.agents/skills/lecture-to-viral-shorts ~/.codex/skills/lecture-to-viral-shorts    # Codex
# (or clone straight into ~/.claude/skills and symlink ~/.codex/skills to it)
```
Then ask: *"Make a 60-second short explaining X from lecture.mp4 with captions, music, my logo
watermark and motion graphics, and name it to go viral."*

## Layout
```
SKILL.md                    workflow the agent follows
scripts/setup_env.sh        venv with dependencies
scripts/probe.py            info / contact sheets / frames
scripts/transcribe.py       robust word-timestamped transcript (VAD chunks + quality checks + fallbacks)
scripts/cut_portrait.py     cut + join clips into split 1080x1920 short
scripts/phrases.py          split the short's transcript into timed phrases for English captions
scripts/captions.py         highlighted reel captions as PNG overlay track
scripts/make_audio_assets.py  original music, whoosh, pop
scripts/watermark.py        transparent logo watermark
scripts/mg_engine.py        neon maths motion-graphics engine
scripts/title_card.py       hook title card at the start + thumbnail JPG
scripts/make_reel.py        final mix (captions, music, SFX, flashes, MG, watermark)
examples/r2_scenes.py       full motion-graphics example (Coefficient of Determination)
references/viral_copy.md    naming + posting copy templates
```
