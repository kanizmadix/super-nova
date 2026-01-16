"""Automation skill — screenshots and keyboard typing."""

import datetime
import os
import subprocess


def screenshot(*_args) -> str:
    try:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        desktop = os.path.expanduser("~/Desktop")
        path = os.path.join(desktop, f"nova_screenshot_{ts}.png")
        # -x = silent (no shutter sound)
        r = subprocess.run(
            ["screencapture", "-x", path],
            capture_output=True,
            timeout=4,
        )
        if r.returncode != 0 or not os.path.exists(path):
            return "I couldn't take the screenshot"
        return "Screenshot saved to Desktop"
    except Exception as e:
        return f"I couldn't take a screenshot: {e}"


def type_text(text: str) -> str:
    try:
        text = (text or "").strip()
        if not text:
            return "What should I type?"
        try:
            import pyautogui  # requires `pyautogui` in requirements.txt
        except ImportError:
            return "I need pyautogui installed to type for you"
        try:
            pyautogui.typewrite(text, interval=0.01)
        except Exception as e:
            return f"I couldn't type that: {e}"
        # Keep response short and don't echo long text
        return "Typed it"
    except Exception as e:
        return f"I had trouble typing: {e}"
