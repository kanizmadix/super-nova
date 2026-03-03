"""Web skill — search and URL navigation via the default browser."""

import re
import urllib.parse
import webbrowser

# Common shortcuts → canonical URLs
SITE_SHORTCUTS = {
    "youtube": "https://youtube.com",
    "google": "https://google.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "reddit": "https://reddit.com",
    "facebook": "https://facebook.com",
    "instagram": "https://instagram.com",
    "linkedin": "https://linkedin.com",
    "stack overflow": "https://stackoverflow.com",
    "stackoverflow": "https://stackoverflow.com",
    "wikipedia": "https://wikipedia.org",
    "amazon": "https://amazon.com",
    "netflix": "https://netflix.com",
    "chatgpt": "https://chat.openai.com",
    "claude": "https://claude.ai",
}

_URLISH = re.compile(r"^[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}(/.*)?$")


def search(verb_unused, query: str) -> str:
    """Open a Google search for the given query."""
    try:
        q = (query or "").strip().rstrip(".!?")
        if not q:
            return "What should I search for?"
        webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(q)}")
        return f"Searching for {q}"
    except Exception as e:
        return f"I couldn't run that search: {e}"


def open_url(verb_unused, target: str) -> str:
    """Smart URL opener: handles bare names, shortcuts, and full URLs."""
    try:
        t = (target or "").strip().rstrip(".!?").lower()
        if not t:
            return "Where should I go?"

        # Shortcut match
        if t in SITE_SHORTCUTS:
            webbrowser.open(SITE_SHORTCUTS[t])
            return f"Opening {t}"

        # Already has scheme
        if t.startswith("http://") or t.startswith("https://"):
            webbrowser.open(t)
            return f"Opening {t}"

        # Looks like domain (has a dot and a TLD)
        if _URLISH.match(t):
            webbrowser.open(f"https://{t}")
            return f"Opening {t}"

        # Bare word — assume .com
        word = t.split()[0]
        url = f"https://{word}.com"
        webbrowser.open(url)
        return f"Opening {word} dot com"
    except Exception as e:
        return f"I couldn't open that page: {e}"

# tweak
