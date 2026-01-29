#!/usr/bin/env python3
"""
Example: spirit has something to say → LED on → user presses button → "TTS" plays.

Run with stub (no hardware): python run_speak_on_button_example.py
With real USB Button: ensure device is connected and config.yaml has device_path or leave null for auto-detect.
"""
import sys
from pathlib import Path

# Add repo root so hardware package is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.speak_on_button import SpeakOnButton


def main() -> None:
    def on_play(text: str) -> None:
        print(f"[TTS would play] {text}")

    # use_stub=True: no hardware; LED no-op, press Enter in terminal to simulate button
    use_stub = "--stub" in sys.argv or not any(
        p.exists() for p in [Path("/dev/input/event0"), Path("/dev/input/event1")]
    )
    so = SpeakOnButton(on_play=on_play, use_stub=use_stub)
    so.start()
    print("Speak-on-button running. Queue a response (LED lights); press button (or Enter in stub) to play.")
    print("Stub mode:", use_stub)
    # Simulate "model wants to talk"
    so.queue_response("Hello. I have something to say when you press the button.")
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        so.stop()
        print("Done.")


if __name__ == "__main__":
    main()
