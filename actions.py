"""Command dispatcher."""
import re
from skills import apps, web, system, media, files, info


def dispatch(text: str):
    text = text.lower().strip()
    if "open" in text:
        return apps.open_app(text)
    if "search" in text:
        return web.search(text)
    return None
