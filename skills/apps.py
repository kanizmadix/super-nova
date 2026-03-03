"""App launching skill — uses macOS `open -a` to launch apps by friendly name."""

import subprocess

APP_MAP = {
    "chrome": ["Google Chrome", "Chromium"],
    "google chrome": ["Google Chrome"],
    "safari": ["Safari"],
    "firefox": ["Firefox"],
    "terminal": ["Terminal", "iTerm"],
    "iterm": ["iTerm"],
    "vscode": ["Visual Studio Code", "Code"],
    "vs code": ["Visual Studio Code", "Code"],
    "code": ["Visual Studio Code"],
    "slack": ["Slack"],
    "spotify": ["Spotify"],
    "music": ["Music"],
    "apple music": ["Music"],
    "finder": ["Finder"],
    "messages": ["Messages"],
    "imessage": ["Messages"],
    "mail": ["Mail"],
    "calendar": ["Calendar"],
    "notes": ["Notes"],
    "calculator": ["Calculator"],
    "preview": ["Preview"],
    "photos": ["Photos"],
    "settings": ["System Settings", "System Preferences"],
    "system settings": ["System Settings", "System Preferences"],
    "system preferences": ["System Settings", "System Preferences"],
    "zoom": ["zoom.us", "Zoom"],
    "discord": ["Discord"],
    "whatsapp": ["WhatsApp"],
    "telegram": ["Telegram"],
    "obsidian": ["Obsidian"],
    "xcode": ["Xcode"],
    "activity monitor": ["Activity Monitor"],
}


def _try_open(app_name: str) -> bool:
    try:
        result = subprocess.run(
            ["open", "-a", app_name],
            capture_output=True,
            timeout=3,
        )
        return result.returncode == 0
    except Exception:
        return False


def open_app(verb_unused, app_name: str) -> str:
    """Open an app by friendly name. Returns short spoken response."""
    try:
        if not app_name:
            return "Which app should I open?"
        key = app_name.strip().lower().rstrip(".!?")

        # Try mapped variants first
        candidates = APP_MAP.get(key, [])
        # Always try the literal name as a final fallback
        candidates = list(candidates) + [app_name.strip().title(), app_name.strip()]

        seen = set()
        for cand in candidates:
            if not cand or cand in seen:
                continue
            seen.add(cand)
            if _try_open(cand):
                return f"Opening {cand}"

        return f"I couldn't find an app called {app_name}"
    except Exception as e:
        return f"I had trouble opening that app: {e}"

# tweak
