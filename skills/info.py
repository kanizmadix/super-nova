"""Info skill — calculator, weather, jokes, conversation."""

import random
import re

_SAFE_EXPR = re.compile(r"^[\d\s+\-*/().]+$")

_WORD_OPS = [
    (re.compile(r"\bplus\b", re.I), "+"),
    (re.compile(r"\bminus\b", re.I), "-"),
    (re.compile(r"\btimes\b", re.I), "*"),
    (re.compile(r"\bmultiplied by\b", re.I), "*"),
    (re.compile(r"\bdivided by\b", re.I), "/"),
    (re.compile(r"\bover\b", re.I), "/"),
    (re.compile(r"\bx\b", re.I), "*"),
]

_JOKES = [
    "Why don't scientists trust atoms? Because they make up everything.",
    "I told my computer I needed a break, and it said: no problem, I'll go to sleep.",
    "Why did the scarecrow win an award? He was outstanding in his field.",
    "I would tell you a UDP joke, but you might not get it.",
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "Parallel lines have so much in common. It's a shame they'll never meet.",
    "I'm reading a book about anti-gravity. It's impossible to put down.",
    "Why did the developer go broke? Because he used up all his cache.",
    "What do you call a fake noodle? An impasta.",
    "I only know 25 letters of the alphabet. I don't know y.",
]


def _normalize_expr(expr: str) -> str:
    s = expr or ""
    for pat, repl in _WORD_OPS:
        s = pat.sub(repl, s)
    return s.strip().rstrip(".!?")


def calculate(expr: str) -> str:
    try:
        s = _normalize_expr(expr)
        if not s:
            return "What should I calculate?"
        if not _SAFE_EXPR.match(s):
            return "I can only do basic math with numbers and operators"
        # Bounded: regex above guarantees only digits/operators/parens/whitespace
        result = eval(s, {"__builtins__": {}}, {})  # noqa: S307
        if isinstance(result, float):
            result = round(result, 6)
            if result.is_integer():
                result = int(result)
        return f"That's {result}"
    except ZeroDivisionError:
        return "I can't divide by zero"
    except Exception:
        return "I couldn't calculate that"


def calculate_simple(a: str, op: str, b: str) -> str:
    try:
        op_map = {"+": "+", "-": "-", "*": "*", "x": "*", "X": "*", "/": "/"}
        real_op = op_map.get(op, op)
        return calculate(f"{a}{real_op}{b}")
    except Exception:
        return "I couldn't calculate that"


def weather(city: str = None) -> str:
    try:
        try:
            import requests  # requires `requests` in requirements.txt
        except ImportError:
            return "I need the requests package installed for weather"

        place = (city or "").strip().rstrip(".!?")
        url = f"https://wttr.in/{place}?format=3" if place else "https://wttr.in/?format=3"
        r = requests.get(url, timeout=2.5, headers={"User-Agent": "curl/7.79"})
        if r.status_code != 200 or not r.text.strip():
            return "I couldn't get the weather right now"
        text = r.text.strip()
        # Strip emoji/symbols for cleaner TTS
        clean = re.sub(r"[^\x00-\x7F]+", "", text).strip().replace("  ", " ")
        return clean or text
    except Exception:
        return "I couldn't get the weather right now"


def joke(*_args) -> str:
    try:
        return random.choice(_JOKES)
    except Exception:
        return "I forgot the punchline"


def greeting(*_args) -> str:
    return "Hello! What can I help you with?"


def thanks(*_args) -> str:
    return "You're welcome!"


def about(*_args) -> str:
    return (
        "I'm Nova, your open-source voice assistant. I can open apps, "
        "search the web, control media, and more."
    )


def goodbye(*_args) -> str:
    return "Goodbye!"

# tweak
