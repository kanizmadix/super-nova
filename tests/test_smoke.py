"""Smoke tests — should pass in <5 seconds, no network/models required.

These tests cover:
    * action dispatch (actions.handle_command)
    * language registry (indic.languages)
    * unicode-block language detection (indic.lang_detect)
    * wake-word matcher (engine.wake)
    * clean imports of every engine and skills module

Run::

    pytest tests/test_smoke.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure project root on sys.path when invoked from anywhere.
_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


# ---------------------------------------------------------------- actions ---

def test_actions_imports():
    from actions import handle_command
    assert callable(handle_command)


def test_handle_command_unknown():
    from actions import handle_command
    response = handle_command("xyzfoobar")
    assert isinstance(response, str)
    assert len(response) > 0


def test_handle_command_time():
    from actions import handle_command
    response = handle_command("what is the time")
    upper = response.upper()
    assert "AM" in upper or "PM" in upper or ":" in response


def test_handle_command_calculator():
    from actions import handle_command
    r = handle_command("calculate 15 plus 27")
    assert "42" in r


def test_handle_command_greeting():
    from actions import handle_command
    r = handle_command("hello")
    assert isinstance(r, str)
    assert len(r) > 0


def test_handle_command_empty():
    from actions import handle_command
    assert isinstance(handle_command(""), str)
    assert isinstance(handle_command("   "), str)


def test_handle_command_non_string():
    from actions import handle_command
    # Defensive: should not crash on non-str input
    assert isinstance(handle_command(None), str)  # type: ignore[arg-type]


# ----------------------------------------------------------- indic / langs ---

def test_indic_languages_registry():
    from indic.languages import LANGUAGES, get_language
    assert len(LANGUAGES) >= 22
    hi = get_language("hi")
    assert hi is not None
    assert hi["name"] == "Hindi"
    assert get_language("Hindi")["name"] == "Hindi"


def test_indic_languages_native_lookup():
    from indic.languages import get_language
    # Native-name lookup should work
    assert get_language("हिन्दी")["code"] == "hi"


def test_indic_languages_unknown():
    from indic.languages import get_language
    assert get_language("klingon") is None
    assert get_language("") is None


def test_indic_languages_supported_codes():
    from indic.languages import supported_codes
    codes = supported_codes()
    # 22 Indian + English = 23
    assert len(codes) >= 23
    assert "en" in codes
    assert "hi" in codes
    assert "ta" in codes


def test_indic_to_it2():
    from indic.languages import to_it2
    assert to_it2("hi") == "hin_Deva"
    assert to_it2("en") == "eng_Latn"
    assert to_it2("ta") == "tam_Taml"


# ------------------------------------------------------------- lang detect ---

def test_lang_detect_basic():
    from indic.lang_detect import detect_language
    assert detect_language("வணக்கம்") == "ta"
    assert detect_language("नमस्ते") == "hi"
    assert detect_language("hello world") == "en"
    assert detect_language("வணக்கம்") != "en"


def test_lang_detect_more_scripts():
    from indic.lang_detect import detect_language
    assert detect_language("বাংলা") == "bn"
    assert detect_language("ગુજરાતી") == "gu"
    assert detect_language("ಕನ್ನಡ") == "kn"
    assert detect_language("മലയാളം") == "ml"
    assert detect_language("తెలుగు") == "te"


def test_lang_detect_empty():
    from indic.lang_detect import detect_language
    assert detect_language("") == "en"  # default fallback
    assert detect_language("   ") == "en"


def test_detect_script():
    from indic.lang_detect import detect_script
    assert detect_script("नमस्ते") == "Devanagari"
    assert detect_script("hello") == "Latin"


# --------------------------------------------------------------- wake word ---

def test_wake_word():
    from engine.wake import has_wake_word
    matched, cmd = has_wake_word("hey nova open chrome")
    assert matched
    assert "open chrome" in cmd


def test_wake_word_variants():
    from engine.wake import has_wake_word
    assert has_wake_word("ok nova what time is it")[0]
    assert has_wake_word("okay nova help")[0]
    assert has_wake_word("hi nova")[0]
    assert not has_wake_word("just some random text")[0]


def test_wake_word_empty():
    from engine.wake import has_wake_word
    assert has_wake_word("")[0] is False


# ---------------------------------------------------------------- imports ---

def test_engine_imports():
    """Just verify all engine modules import cleanly.

    numpy / sounddevice are optional system deps; if missing the test is
    skipped (the rest of the engine surface is exercised elsewhere)."""
    try:
        import engine.recorder  # noqa: F401
        import engine.stt       # noqa: F401
        import engine.tts       # noqa: F401
        import engine.vad       # noqa: F401
        import engine.wake      # noqa: F401
    except ModuleNotFoundError as e:
        pytest.skip(f"optional engine dep missing: {e.name}")


def test_skills_imports():
    import skills.apps        # noqa: F401
    import skills.web         # noqa: F401
    import skills.system      # noqa: F401
    import skills.media       # noqa: F401
    import skills.info        # noqa: F401
    import skills.automation  # noqa: F401
    import skills.files       # noqa: F401


def test_indic_package_imports():
    """The lightweight surface of the indic package must import without
    triggering a model download."""
    import indic
    from indic import LANGUAGES, get_language, detect_language, detect_script  # noqa: F401
    assert LANGUAGES is not None


# ------------------------------------------------- server (no model loads) ---

def test_server_imports():
    """server.py should import without starting uvicorn.

    Skips gracefully when fastapi / numpy aren't installed in this venv."""
    try:
        import server
    except ModuleNotFoundError as e:
        pytest.skip(f"server optional dep missing: {e.name}")
    assert hasattr(server, "app")


def test_server_routes_registered():
    """The new multilingual endpoints should be registered."""
    try:
        import server
    except ModuleNotFoundError as e:
        pytest.skip(f"server optional dep missing: {e.name}")
    paths = {getattr(r, "path", None) for r in server.app.routes}
    for path in ("/languages", "/translate", "/transliterate", "/detect", "/health"):
        assert path in paths, f"missing route: {path}"


@pytest.mark.parametrize("command", [
    "calculate 2.5 + 3",
    "type café@example.com",
    "open example.org",
    "type नमस्ते",
])
def test_wake_keeps_command_punctuation(command):
    from engine.wake import has_wake_word
    assert has_wake_word("Hey, Nova! " + command) == (True, command)
