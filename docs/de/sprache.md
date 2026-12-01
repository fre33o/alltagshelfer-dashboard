# Sprache (optional)

Spracherkennung und Vorlesen laufen lokal, Audio verlässt deinen Server nicht.

## Spracherkennung: whisper.cpp-Server

1. Ein Modell nach `data/whisper-models/` laden, z. B. `ggml-base.bin` (mehrsprachig), siehe whisper.cpp-README
   (Skript `models/download-ggml-model.sh`). `base` reicht auf einem Raspberry Pi 5, `small` ist genauer, aber langsamer.
2. `docker compose --profile voice up -d` startet den Dienst `whisper`. Schlägt der Download des Images fehl,
   den Image-Namen im whisper.cpp-README prüfen. Dieser Teil ist nicht auf jeder Plattform getestet.
3. In `config.yaml`: `modules: { voice: { stt_url: "http://whisper:8080/inference" } }`

Dann erscheint im Chat der Mikrofon-Knopf (nur über HTTPS).

## Vorlesen: Piper

Piper (Text zu Sprache) lässt sich als HTTP-Server starten (`python -m piper.http_server -m <stimme>`).
`tts_url` in den Sprach-Einstellungen auf diese Adresse setzen. Stimmen selbst herunterladen und **die Lizenz
jeder Stimme prüfen**: manche sind frei nutzbar, andere nur nicht-kommerziell. Stimmen sind nicht Teil dieses Repos.
