# Voice (optional)

Speech to text and read-aloud run locally; audio never leaves your server.

## Speech to text: whisper.cpp server

1. Download a model into `data/whisper-models/`, e.g. `ggml-base.bin` (multilingual), see the whisper.cpp
   README (script `models/download-ggml-model.sh`). `base` is a good start on a Raspberry Pi 5;
   `small` is more accurate but slower.
2. `docker compose --profile voice up -d` starts the `whisper` service. If the image pull fails, check the
   image name in the whisper.cpp README. This part is not tested on every platform.
3. In `config.yaml`: `modules: { voice: { stt_url: "http://whisper:8080/inference" } }`

The microphone button then appears in the chat (HTTPS required).

## Read aloud: Piper

Piper (text to speech) can run as an HTTP server (`python -m piper.http_server -m <voice>`).
Set `tts_url` in the voice settings to its address. Download voices yourself and **check each voice's
license**: some are free for any use, others only for non-commercial use. Voices are not part of this repository.
