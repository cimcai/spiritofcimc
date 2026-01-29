# Moltbot skills

Output and query skills for spirits: TTS, World Model Query, Light/Presence, Move. See SPIRIT-SPEC.md.

## USB Button (speak-on-button)

When the spirit has something to say, queue the text instead of speaking immediately so the **Ultimarc USB Button** can light up; when the user presses the button, play the queued response via TTS.

- Use `hardware.SpeakOnButton(on_play=tts_play_fn)` and call `queue_response(text)` when the model produces speech.
- Start the listener with `start()`; on button press, `on_play(text)` is called — implement it to call your TTS API and play on the room speaker, then log to the world model.
- Optional: call `play_now()` to speak immediately without waiting for the button (e.g. for heartbeat or auto-reply).
