# Hardware integration

Physical I/O for the Spirit House: USB Button (Ultimarc) and future devices.

## Ultimarc USB Button

- **LED on** = spirit has something to say (model produced a response; waiting for you to press).
- **Press button** = play the queued response via TTS.

Use `speak_on_button` to queue text from the spirit and run the button listener. When the model wants to talk, call `queue_response(text)`; the button lights. When the user presses the button, the queued text is played (via your TTS callback) and the LED turns off.

### Setup

- **Linux:** `pip install evdev` (and optionally `ultimarc`). You may need to add your user to the `input` group. LED may use keyboard LED emulation (Caps/Num lock) if supported by the device.
- **macOS / Windows:** Use the optional `ultimarc` package if available, or the stub (LED/button no-op or key simulation for testing).

Device path or vendor/product ID can be set in config (see `config.example.yaml`).
