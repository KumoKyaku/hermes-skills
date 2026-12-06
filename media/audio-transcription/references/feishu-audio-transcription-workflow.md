# Feishu Audio Transcription Workflow

Transcribing voice messages sent via Feishu to the Hermes gateway.

## Full Workflow (as of 2026-06-20)

1. User sends an audio voice message in Feishu
2. The gateway saves it to `%HERMES_HOME%/audio_cache/<filename>.ogg`
3. Use the audio-transcription skill to convert to text

## Commands Used

```bash
# Check file info
ffprobe "C:/Users/Sun47/AppData/Local/hermes/audio_cache/audio_xxx.ogg"

# Transcribe (with proper path escaping)
ffmpeg -i "C:/Users/Sun47/AppData/Local/hermes/audio_cache/audio_xxx.ogg" \
  -af "whisper='C\:/Users/Sun47/.cache/whisper/ggml-base.bin':language=zh,ametadata=print:file=-" \
  -f null - 2>&1 | grep "lavfi.whisper.text="

# Or to get the full output without speed progress lines:
ffmpeg -i "..." -af "whisper='C\:/.../ggml-base.bin':language=zh,ametadata=print:file=-" -f null - 2>&1 | grep -v "speed="
```

## Sample Output

```
lavfi.whisper.text=影片就到我夢中娘百科了嗎?
lavfi.whisper.duration=2.992500
lavfi.whisper.text=去里面找找 OPen 這個角色
lavfi.whisper.duration=3.000000
lavfi.whisper.text=然後將一些角色設定通知。
lavfi.whisper.duration=3.000000
lavfi.whisper.text=用心的把你的設定上去
lavfi.whisper.duration=2.887500
```

## Notes

- Base model accuracy on Chinese is ~70-80%. Use small/medium for better results.
- The `ametadata=print:file=-` filter is essential — without it, the transcription text is processed internally but never printed to output.
- Path escaping `'C\:/...'` is specific to ffmpeg filter syntax where colons are delimiters.
