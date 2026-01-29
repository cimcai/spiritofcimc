"""
Ultimarc USB Button: LED control and button-press detection.

- set_led(on): Light the button when the spirit has something to say.
- on_press(callback): Run a listener; callback() is invoked when the button is pressed.

Tries, in order: ultimarc package, Linux evdev, then stub (no-op / optional key simulation).
"""
from __future__ import annotations

import atexit
import os
import sys
import threading
from typing import Callable

# Optional: Ultimarc package (pip install ultimarc)
try:
    import ultimarc
    _HAS_ULTIMARC = True
except ImportError:
    _HAS_ULTIMARC = False

# Optional: Linux evdev for button and possibly LED
try:
    import evdev
    _HAS_EVDEV = True
except ImportError:
    _HAS_EVDEV = False


class USBButton:
    """Control Ultimarc USB Button LED and listen for button press."""

    def __init__(self, device_path: str | None = None, use_stub: bool = False):
        self._led_on = False
        self._led_value = 0.0
        self._listener_thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._callback: Callable[[], None] | None = None
        self._device_path = device_path
        self._real = not use_stub

        if use_stub or not self._real:
            self._impl = _StubUSBButton()
            return
        if _HAS_ULTIMARC:
            self._impl = _UltimarcUSBButton()
            return
        if _HAS_EVDEV and sys.platform == "linux":
            self._impl = _EvdevUSBButton(device_path)
            return
        self._impl = _StubUSBButton()

    def set_led(self, on: bool) -> None:
        """Turn the button LED on (spirit has something to say) or off."""
        self._led_on = on
        self._led_value = 1.0 if on else 0.0
        self._impl.set_led(on)
        self._impl.set_led_value(self._led_value)

    def set_led_value(self, value: float) -> None:
        """
        Set LED by perceived value of the spirit's response (0.0–1.0).
        High value = solid on (worth saying); low value = dimmer or slower blink (less sure).
        """
        self._led_value = max(0.0, min(1.0, float(value)))
        self._led_on = self._led_value > 0
        self._impl.set_led_value(self._led_value)

    def get_led_value(self) -> float:
        """Current value last set (0.0–1.0)."""
        return getattr(self, "_led_value", 0.0)

    def is_led_on(self) -> bool:
        return self._led_on

    def on_press(self, callback: Callable[[], None]) -> None:
        """Start listening for button press; callback() is called on each press."""
        self._callback = callback
        self._impl.start_listener(self._on_press_internal)

    def _on_press_internal(self) -> None:
        if self._callback:
            self._callback()

    def stop_listener(self) -> None:
        """Stop the button listener thread."""
        self._impl.stop_listener()


class _StubUSBButton:
    """No hardware: LED is a no-op; button press can be simulated (Enter in stdin) for testing."""

    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._callback: Callable[[], None] | None = None
        self._led_value = 0.0  # Exposed for tests (value 0.0–1.0)

    def set_led(self, on: bool) -> None:
        pass

    def set_led_value(self, value: float) -> None:
        self._led_value = max(0.0, min(1.0, float(value)))

    def start_listener(self, callback: Callable[[], None]) -> None:
        self._callback = callback
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def _listen_loop(self) -> None:
        while not self._stop.wait(0.5):
            if self._callback and sys.stdin.isatty():
                try:
                    import select
                    if sys.platform != "win32" and select.select([sys.stdin], [], [], 0.5)[0]:
                        if sys.stdin.readline().strip():
                            self._callback()
                except (ImportError, AttributeError):
                    pass

    def stop_listener(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1.0)


class _UltimarcUSBButton:
    """Use ultimarc package if available."""

    def __init__(self) -> None:
        self._led_on = False
        self._callback: Callable[[], None] | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        # API depends on package; try common patterns
        self._device = None
        if hasattr(ultimarc, "USBButton") or hasattr(ultimarc, "usb_button"):
            cls = getattr(ultimarc, "USBButton", None) or getattr(ultimarc, "usb_button", None)
            if cls:
                try:
                    self._device = cls()
                except Exception:
                    pass

    def set_led(self, on: bool) -> None:
        self._led_on = on
        if self._device and hasattr(self._device, "set_led"):
            try:
                self._device.set_led(on)
            except Exception:
                pass
        elif self._device and hasattr(self._device, "led"):
            try:
                self._device.led = on
            except Exception:
                pass

    def set_led_value(self, value: float) -> None:
        self._led_on = value > 0
        self.set_led(self._led_on)
        # If device supports brightness/level, could set it here

    def start_listener(self, callback: Callable[[], None]) -> None:
        self._callback = callback
        if self._device and hasattr(self._device, "on_press"):
            try:
                self._device.on_press(callback)
                return
            except Exception:
                pass
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def _poll(self) -> None:
        while not self._stop.wait(0.1):
            if self._device and hasattr(self._device, "pressed") and self._device.pressed():
                if self._callback:
                    self._callback()

    def stop_listener(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1.0)


class _EvdevUSBButton:
    """Linux evdev: find USB Button by name or path, read key events; LED via EVIOCGLED if supported."""

    def __init__(self, device_path: str | None = None) -> None:
        self._device_path = device_path
        self._device: evdev.InputDevice | None = None
        self._callback: Callable[[], None] | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._led_on = False

        if device_path and os.path.exists(device_path):
            try:
                self._device = evdev.InputDevice(device_path)
            except Exception:
                pass
        if not self._device:
            for path in evdev.list_devices():
                try:
                    d = evdev.InputDevice(path)
                    name = d.name.lower()
                    # Match common Ultimarc / USB Button names
                    if "usb" in name and "button" in name:
                        self._device = d
                        self._device_path = path
                        break
                    if "ultimarc" in name:
                        self._device = d
                        self._device_path = path
                        break
                except Exception:
                    continue

    def set_led(self, on: bool) -> None:
        self._led_on = on
        if not self._device:
            return
        try:
            if hasattr(evdev, "ecodes") and hasattr(evdev.ecodes, "LED_MISC") and hasattr(self._device, "set_led"):
                self._device.set_led(evdev.ecodes.LED_MISC, 1 if on else 0)
        except Exception:
            pass

    def set_led_value(self, value: float) -> None:
        self._led_on = value > 0
        self.set_led(self._led_on)
        # Optional: blink rate by value (high = solid, low = slow blink) via a timer thread

    def start_listener(self, callback: Callable[[], None]) -> None:
        self._callback = callback
        if not self._device:
            return
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()
        atexit.register(self.stop_listener)

    def _read_loop(self) -> None:
        if not self._device:
            return
        try:
            for event in self._device.read_loop():
                if self._stop.is_set():
                    break
                if event.type == evdev.ecodes.EV_KEY and event.value == 1:  # key down
                    if self._callback:
                        self._callback()
        except (OSError, TypeError):
            pass

    def stop_listener(self) -> None:
        self._stop.set()
        if self._device:
            try:
                self._device.close()
            except Exception:
                pass
        if self._thread:
            self._thread.join(timeout=1.0)


def get_usb_button(device_path: str | None = None, use_stub: bool = False) -> USBButton:
    """Factory: return a USBButton instance (real or stub)."""
    return USBButton(device_path=device_path, use_stub=use_stub)
