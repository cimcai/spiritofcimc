"""Hardware integration: USB Button (Ultimarc) and speak-on-button flow."""
from .usb_button import USBButton, get_usb_button
from .speak_on_button import SpeakOnButton

__all__ = ["USBButton", "get_usb_button", "SpeakOnButton"]
