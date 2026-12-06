---
name: audio-transcription
description: "Transcribe audio files (ogg, mp3, wav, etc.) to text on Windows using ffmpeg built-in Whisper support"
version: 1.0.0
author: 阿库娅 💧
platforms: [windows]
---

# Audio Transcription

Transcribe voice/audio files using ffmpeg's built-in Whisper filter. Works on this Windows system because ffmpeg was compiled with `--enable-whisper`.

## Prerequisites

- **ffmpeg** with `--enable-whisper` — already installed on this system
- **Whisper GGML model** — needs to be downloaded once (see below)
- **Network:** HuggingFace is blocked in China; use hf-mirror.com

## Step 1: Download the Whisper Model (One-Time)

**First check if the model already exists** — a fresh system has NO model and ffmpeg silently outputs nothing (empty grep result), which looks like a transcription failure:

```bash
ls -la ~/.cache/whisper/ 2>/dev/null || echo "NO MODEL DIR - must download first"
```

If the dir is missing/empty, download (HuggingFace mirror, China-friendly):

```bash
mkdir -p ~/.cache/whisper && \
curl -sL -o ~/.cache/whisper/ggml-base.bin \
  "https://hf-mirror.com/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
```

Model options: `ggml-base.bin` (~147MB, fast, decent accuracy), `ggml-small.bin` (~466MB, better Chinese speech accuracy), `ggml-medium.bin` (slower, more accurate).

**⚠ Chinese voice messages: skip base, go straight to `ggml-small.bin`** — base misrecognizes casual/spoken Chinese badly (e.g. "看一下当前如果要下来东西是什么" came out as garbled homophones). Chinese casual speech needs small or medium. Download small alongside base if not present.

## Step 2: Transcribe Audio

**⚠ Critical: Escape the colon in Windows paths for ffmpeg filter syntax**
Windows paths like `C:/Users/...` contain a colon after the drive letter. In ffmpeg filter syntax, colons are delimiters. Use `'C\:/...'` to escape:

```bash
ffmpeg -i "path/to/audio.ogg" \
  -af "whisper='C\:/Users/Sun47/.cache/whisper/ggml-base.bin':language=zh,ametadata=print:file=-" \
  -f null - 2>&1 | grep "lavfi.whisper.text="
```

- `language=zh` — Chinese language
- `ametadata=print:file=-` — force transcription text to stderr output
- `lavfi.whisper.text=` contains each segment's transcription text
- `lavfi.whisper.duration=` shows segment duration

## Step 3: Parse the Output

Transcription lines look like:
```
lavfi.whisper.text=你的语音内容
lavfi.whisper.duration=2.992500
lavfi.whisper.text=下一段内容
lavfi.whisper.duration=3.000000
```

Concatenate all `lavfi.whisper.text=` lines to get the full transcription.

## Quick One-Liner (Feishu Voice Message)

When a user sends a voice message via Feishu, it's saved to `%HERMES_HOME%/audio_cache/`. The quickest way to transcribe it:

```bash
ffmpeg -i "$(ls -t ~/AppData/Local/hermes/audio_cache/*.ogg 2>/dev/null | head -1)" \
  -af "whisper='C\:/Users/Sun47/.cache/whisper/ggml-base.bin':language=zh,ametadata=print:file=-" \
  -f null - 2>&1 | grep "lavfi.whisper.text=" | sed 's/lavfi.whisper.text=//'
```

This grabs the most recent `.ogg` file, transcribes it, and strips the prefix for clean output.

## Parsing the Output

The raw output looks like:
```
lavfi.whisper.text=第一段语音内容
lavfi.whisper.duration=2.992500
lavfi.whisper.text=第二段内容
lavfi.whisper.duration=3.000000
```

To get just the text (without duration lines and prefixes):
```bash
... | grep "lavfi.whisper.text=" | sed 's/lavfi.whisper.text=//'
```

Or capture all segments and concatenate them in Python:
```python
texts = [line.split("=", 1)[1] for line in output.split("\\n") if "lavfi.whisper.text=" in line]
full_text = "".join(texts)
```

## Common Pitfalls

| Issue | Cause | Fix |
|-------|-------|-----|
| `failed to open 'base'` | Model file not found | Give full escaped path instead of just model name |
| `failed to open 'C'` | Unescaped colon in path | Use `'C\:/Users/...'` not `C:/Users/...` |
| No transcription output (empty grep) | **Model file missing** (fresh system) OR `ametadata` not added | First `ls ~/.cache/whisper/` — if empty, download model (Step 1). Then check the filter chain has `,ametadata=print:file=-` |
| Poor accuracy | Base model too small | Try `ggml-small.bin` or `ggml-medium.bin` |
