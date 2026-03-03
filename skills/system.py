"""System info skill — time, date, battery, CPU/memory, lock screen."""

import datetime
import re
import subprocess


def get_time(*_args) -> str:
    try:
        now = datetime.datetime.now()
        return f"It's {now.strftime('%I:%M %p').lstrip('0')}"
    except Exception as e:
        return f"I couldn't read the time: {e}"


def get_date(*_args) -> str:
    try:
        now = datetime.datetime.now()
        return f"Today is {now.strftime('%A, %B %d, %Y')}"
    except Exception as e:
        return f"I couldn't read the date: {e}"


def get_battery(*_args) -> str:
    try:
        result = subprocess.run(
            ["pmset", "-g", "batt"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        out = result.stdout
        m = re.search(r"(\d+)%", out)
        if not m:
            return "I couldn't read the battery level"
        pct = m.group(1)
        charging = "AC Power" in out or "charging" in out.lower()
        state = "and charging" if charging else "on battery"
        return f"Battery is at {pct} percent, {state}"
    except Exception as e:
        return f"I couldn't check the battery: {e}"


def get_resources(*_args) -> str:
    try:
        try:
            import psutil  # requires `psutil` in requirements.txt
        except ImportError:
            return "I need psutil installed to check system resources"

        cpu = psutil.cpu_percent(interval=0.4)
        mem = psutil.virtual_memory().percent
        return f"CPU at {cpu:.0f} percent, memory at {mem:.0f} percent"
    except Exception as e:
        return f"I couldn't read system resources: {e}"


def lock_screen(*_args) -> str:
    try:
        # Modern macOS lock via keystroke
        subprocess.run(
            [
                "osascript",
                "-e",
                'tell application "System Events" to keystroke "q" using {control down, command down}',
            ],
            timeout=2,
            capture_output=True,
        )
        return "Locking the screen"
    except Exception as e:
        return f"I couldn't lock the screen: {e}"

# tweak
