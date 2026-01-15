"""Media skill — volume, mute, and music transport via osascript."""

import subprocess


def _osa(script: str, timeout: float = 2.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _set_volume_delta(delta: int) -> int:
    """Adjust output volume by delta (clamped 0-100). Returns new volume."""
    cur = _osa("output volume of (get volume settings)")
    try:
        current = int(cur.stdout.strip())
    except (ValueError, AttributeError):
        current = 50
    new = max(0, min(100, current + delta))
    _osa(f"set volume output volume {new}")
    return new


def volume_up(*_args) -> str:
    try:
        new = _set_volume_delta(10)
        return f"Volume up to {new} percent"
    except Exception as e:
        return f"I couldn't change the volume: {e}"


def volume_down(*_args) -> str:
    try:
        new = _set_volume_delta(-10)
        return f"Volume down to {new} percent"
    except Exception as e:
        return f"I couldn't change the volume: {e}"


def toggle_mute(*_args) -> str:
    try:
        cur = _osa("output muted of (get volume settings)")
        muted = "true" in (cur.stdout or "").strip().lower()
        new = "false" if muted else "true"
        _osa(f"set volume output muted {new}")
        return "Unmuted" if muted else "Muted"
    except Exception as e:
        return f"I couldn't toggle mute: {e}"


def _app_running(app: str) -> bool:
    try:
        r = _osa(f'application "{app}" is running')
        return "true" in (r.stdout or "").strip().lower()
    except Exception:
        return False


def _music_cmd(command: str) -> str:
    """Try Spotify first, then Apple Music. command is e.g. 'playpause'."""
    last_err = None
    for app in ("Spotify", "Music"):
        try:
            if not _app_running(app):
                continue
            r = _osa(f'tell application "{app}" to {command}')
            if r.returncode == 0:
                return app
        except Exception as e:
            last_err = e
    # Fall back to launching Music if neither is running
    try:
        r = _osa(f'tell application "Music" to {command}')
        if r.returncode == 0:
            return "Music"
    except Exception as e:
        last_err = e
    if last_err:
        raise last_err
    raise RuntimeError("no media app available")


def toggle_play(*_args) -> str:
    try:
        app = _music_cmd("playpause")
        return f"Toggled playback in {app}"
    except Exception as e:
        return f"I couldn't control playback: {e}"


def next_track(*_args) -> str:
    try:
        app = _music_cmd("next track")
        return f"Next track in {app}"
    except Exception as e:
        return f"I couldn't skip the track: {e}"


def previous_track(*_args) -> str:
    try:
        app = _music_cmd("previous track")
        return f"Previous track in {app}"
    except Exception as e:
        return f"I couldn't go back a track: {e}"
