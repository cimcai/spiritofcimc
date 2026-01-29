"""
Speak-on-button flow: spirit has something to say → LED lights → user presses button → TTS plays.

When the model produces text to speak, call queue_response(text) instead of speaking immediately.
The USB Button LED turns on. When the user presses the button, on_play(text) is called (e.g. TTS)
and the LED turns off.
"""
from __future__ import annotations

import threading
from typing import Callable

from .usb_button import USBButton, get_usb_button


class SpeakOnButton:
    """
    Queue one pending response; LED on when queued, off when played or cleared.
    on_play(text) is called when the user presses the button (or when play_now() is used).
    """

    def __init__(
        self,
        on_play: Callable[[str], None],
        usb_button: USBButton | None = None,
        device_path: str | None = None,
        use_stub: bool = False,
    ):
        self._on_play = on_play
        self._button = usb_button or get_usb_button(device_path=device_path, use_stub=use_stub)
        self._pending: str | None = None
        self._pending_value: float = 1.0
        self._lock = threading.Lock()

    def start(self) -> None:
        """Start the button listener. Call once at startup."""
        self._button.on_press(self._on_press)

    def stop(self) -> None:
        """Stop the button listener."""
        self._button.stop_listener()

    def queue_response(self, text: str, value: float = 1.0) -> None:
        """
        Queue text as the spirit's next utterance. Lights the button.
        value: 0.0–1.0, how valuable the spirit thinks the response is (drives LED intensity/blink).
        If something was already queued, it is replaced.
        """
        with self._lock:
            self._pending = (text or "").strip()
            self._pending_value = max(0.0, min(1.0, float(value)))
            self._button.set_led_value(self._pending_value if self._pending else 0.0)

    def play_now(self) -> None:
        """
        Play the currently queued response immediately (e.g. from Moltbot/TTS skill)
        without waiting for the button. Clears queue and turns LED off.
        """
        with self._lock:
            if self._pending:
                text = self._pending
                self._pending = None
                self._pending_value = 0.0
                self._button.set_led_value(0.0)
                self._on_play(text)

    def _on_press(self) -> None:
        """Called when the user presses the USB Button: play queued text and turn LED off."""
        with self._lock:
            if not self._pending:
                return
            text = self._pending
            self._pending = None
            self._pending_value = 0.0
            self._button.set_led_value(0.0)
        self._on_play(text)

    def has_pending(self) -> bool:
        """True if there is a queued response (LED should be on)."""
        with self._lock:
            return bool(self._pending)

    def get_pending_value(self) -> float:
        """Value (0.0–1.0) of the queued response, or 0.0 if none."""
        with self._lock:
            return self._pending_value if self._pending else 0.0

    def clear(self) -> None:
        """Clear the queue and turn the LED off."""
        with self._lock:
            self._pending = None
            self._pending_value = 0.0
            self._button.set_led_value(0.0)
