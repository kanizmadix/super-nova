"""
Nova PCA action engine — main command dispatcher.

Public API:
    handle_command(text: str) -> str

Pattern matching: a list of (compiled_regex, handler_fn) tuples. The first
match wins. Each handler returns a short, speakable response string.

External dependencies (add to requirements.txt):
    - psutil      (system resources)
    - requests    (weather via wttr.in)
    - pyautogui   (typing automation)
"""

import re

from skills import apps, automation, files, info, media, system, web


def get_help(*_args) -> str:
    return (
        "Here's what I can do: open apps like Chrome or Spotify, "
        "search the web, tell time and date, check battery, "
        "control volume and music, take screenshots, calculate, "
        "tell jokes, and check the weather."
    )


# Order matters: more specific patterns must come before broader ones.
PATTERNS = [
    # Help
    (re.compile(r"\b(help|what can you do|commands)\b"), get_help),

    # Conversation (anchored to avoid eating other commands)
    (re.compile(r"^\s*(hello|hi|hey)(\s+nova)?\s*[.!?]?\s*$"), info.greeting),
    (re.compile(r"\b(thank you|thanks)\b"), info.thanks),
    (re.compile(r"\b(who are you|what are you|your name)\b"), info.about),
    (re.compile(r"^\s*(goodbye|bye|exit|quit)\b"), info.goodbye),

    # Time / date / system
    (re.compile(r"\bwhat(?:'s|s| is)?\s+the\s+time\b|\bcurrent time\b|\btime is it\b"), system.get_time),
    (re.compile(r"\bwhat(?:'s|s| is)?\s+(?:the\s+)?date\b|\btoday'?s date\b|\bwhat day\b"), system.get_date),
    (re.compile(r"\bbattery\b"), system.get_battery),
    (re.compile(r"\b(cpu|memory|ram|system resources|how(?:'s| is) my (?:cpu|mac|computer))\b"), system.get_resources),
    (re.compile(r"\b(?:lock|sleep)\s+(?:the\s+)?(?:screen|computer|mac)\b|\block it\b"), system.lock_screen),

    # Media / volume
    (re.compile(r"\b(?:volume|sound)\s+up\b|\bturn (?:it |the volume )?up\b|\blouder\b"), media.volume_up),
    (re.compile(r"\b(?:volume|sound)\s+down\b|\bturn (?:it |the volume )?down\b|\bquieter\b"), media.volume_down),
    (re.compile(r"\b(mute|unmute)\b"), media.toggle_mute),
    (re.compile(r"\bnext\s+(?:song|track)\b|\bskip\s+(?:song|track)?\b"), media.next_track),
    (re.compile(r"\b(?:previous|last|go back a)\s+(?:song|track)\b"), media.previous_track),
    (re.compile(r"\b(play|pause|resume|stop)\b(?:\s+(?:music|spotify|the song))?"), media.toggle_play),

    # Automation
    (re.compile(r"\b(?:take a )?screenshot\b|\bscreen capture\b"), automation.screenshot),
    (re.compile(r"\btype\s+(.+)"), lambda v: automation.type_text(v)),

    # Files
    (re.compile(r"\bopen file\s+(.+)"), lambda v: files.open_file(v)),
    (re.compile(r"\bfind file\s+(.+)|\bsearch for file\s+(.+)"),
     lambda a, b=None: files.find_file(a or b)),
    (re.compile(r"\b(?:list|show)\s+files\s+in\s+(.+)"),
     lambda v: files.list_files(v)),

    # Calculator — specific patterns first
    (re.compile(r"\bwhat(?:'s| is)\s+(\d+(?:\.\d+)?)\s*([+\-*/xX])\s*(\d+(?:\.\d+)?)"),
     info.calculate_simple),
    (re.compile(r"\b(?:calculate|compute|what(?:'s| is))\s+(.+)"),
     lambda v: info.calculate(v)),

    # Weather
    (re.compile(r"\bweather(?:\s+(?:in|for|at)\s+(.+))?"),
     lambda v=None: info.weather(v)),

    # Jokes
    (re.compile(r"\b(?:tell me a |a )?joke\b"), info.joke),

    # Web — search BEFORE generic "open" so "search ..." doesn't match app open
    (re.compile(r"\b(search|google|look up)\s+(?:for\s+)?(.+)"), web.search),
    (re.compile(r"\b(go to|visit|navigate to|browse to)\s+(.+)"), web.open_url),

    # Apps — broadest, last
    (re.compile(r"\b(open|launch|start)\s+(.+)"), apps.open_app),
]


def handle_command(text: str) -> str:
    """Take raw command text, dispatch to a handler, return spoken response."""
    if not isinstance(text, str):
        return "I didn't catch that"
    cleaned = text.strip()
    if not cleaned:
        return "I didn't catch that"
    lowered = cleaned.lower()

    for pattern, handler in PATTERNS:
        m = pattern.search(lowered)
        if not m:
            continue
        try:
            groups = [g for g in m.groups() if g is not None]
            if groups:
                return handler(*groups)
            return handler()
        except TypeError:
            # Handler signature mismatch — try with no args
            try:
                return handler()
            except Exception as e:
                return f"I had trouble with that command: {e}"
        except Exception as e:
            return f"I had trouble with that command: {e}"

    return f"I didn't understand: {cleaned}. Try saying 'help' for commands."

# tweak
