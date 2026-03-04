"""File skill — open, find, and list files using Spotlight + os.listdir."""

import os
import subprocess


def _mdfind(query_args: list, limit: int = 5) -> list:
    try:
        r = subprocess.run(
            ["mdfind"] + query_args,
            capture_output=True,
            text=True,
            timeout=2,
        )
        lines = [ln for ln in (r.stdout or "").splitlines() if ln.strip()]
        return lines[:limit]
    except Exception:
        return []


def open_file(name: str) -> str:
    try:
        name = (name or "").strip().rstrip(".!?")
        if not name:
            return "Which file should I open?"
        results = _mdfind(["-name", name], limit=1)
        if not results:
            return f"I couldn't find a file named {name}"
        path = results[0]
        subprocess.run(["open", path], timeout=3, capture_output=True)
        return f"Opening {os.path.basename(path)}"
    except Exception as e:
        return f"I couldn't open that file: {e}"


def find_file(name: str) -> str:
    try:
        name = (name or "").strip().rstrip(".!?")
        if not name:
            return "What should I look for?"
        results = _mdfind(["-name", name], limit=3)
        if not results:
            return f"No files match {name}"
        names = ", ".join(os.path.basename(r) for r in results)
        return f"Found {len(results)}: {names}"
    except Exception as e:
        return f"I couldn't search for files: {e}"


_DIR_ALIASES = {
    "desktop": "~/Desktop",
    "downloads": "~/Downloads",
    "documents": "~/Documents",
    "home": "~",
    "pictures": "~/Pictures",
    "music": "~/Music",
    "movies": "~/Movies",
}


def list_files(directory: str) -> str:
    try:
        directory = (directory or "").strip().rstrip(".!?").lower()
        target = _DIR_ALIASES.get(directory, directory)
        path = os.path.expanduser(target)
        if not os.path.isdir(path):
            return f"I couldn't find the folder {directory}"
        entries = [e for e in os.listdir(path) if not e.startswith(".")]
        count = len(entries)
        if count == 0:
            return f"{directory} is empty"
        preview = ", ".join(entries[:5])
        more = f" and {count - 5} more" if count > 5 else ""
        return f"{count} items in {directory}: {preview}{more}"
    except Exception as e:
        return f"I couldn't list that folder: {e}"

# tweak
