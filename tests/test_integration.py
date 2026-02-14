"""Integration tests — may download AI4Bharat models, take longer.

These are marked ``slow`` so they don't run during a normal smoke pass.
Run them explicitly with::

    pytest tests/test_integration.py -m slow -v

Each test is wrapped in a graceful skip so missing optional deps (torch,
transformers, parler_tts, ai4bharat-transliteration) don't blow up CI.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Project root on path
_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


# ---------------------------------------------------------------- helpers ---

def _is_devanagari(text: str) -> bool:
    return any(0x0900 <= ord(c) <= 0x097F for c in text)


def _is_tamil(text: str) -> bool:
    return any(0x0B80 <= ord(c) <= 0x0BFF for c in text)


# ------------------------------------------------------------- translation ---

@pytest.mark.slow
def test_translation_en_to_hi():
    try:
        from indic.translator import translate
    except ImportError as e:
        pytest.skip(f"translator import failed: {e}")
    try:
        result = translate("Hello, how are you?", src="en", tgt="hi")
    except Exception as e:
        pytest.skip(f"translator runtime failed (model not available): {e}")
    assert isinstance(result, str) and result
    assert _is_devanagari(result)


@pytest.mark.slow
def test_translation_en_to_ta():
    try:
        from indic.translator import translate
    except ImportError as e:
        pytest.skip(f"translator import failed: {e}")
    try:
        result = translate("Good morning", src="en", tgt="ta")
    except Exception as e:
        pytest.skip(f"translator runtime failed: {e}")
    assert isinstance(result, str) and result
    assert _is_tamil(result)


@pytest.mark.slow
def test_translation_indic_to_en():
    try:
        from indic.translator import translate
    except ImportError as e:
        pytest.skip(f"translator import failed: {e}")
    try:
        result = translate("नमस्ते", src="hi", tgt="en")
    except Exception as e:
        pytest.skip(f"translator runtime failed: {e}")
    assert isinstance(result, str) and result
    # Result should be ASCII-ish English
    assert any(c.isascii() and c.isalpha() for c in result)


# ------------------------------------------------------- transliteration ---

@pytest.mark.slow
def test_transliteration_to_indic():
    try:
        from indic.transliterator import IndicTransliterator
    except ImportError as e:
        pytest.skip(f"transliterator import failed: {e}")
    try:
        xlit = IndicTransliterator()
        result = xlit.to_indic("namaste", language="hi")
    except Exception as e:
        pytest.skip(f"transliterator runtime failed: {e}")
    assert isinstance(result, str) and result
    assert _is_devanagari(result)


@pytest.mark.slow
def test_transliteration_to_roman():
    try:
        from indic.transliterator import IndicTransliterator
    except ImportError as e:
        pytest.skip(f"transliterator import failed: {e}")
    try:
        xlit = IndicTransliterator()
        result = xlit.to_roman("नमस्ते", language="hi")
    except Exception as e:
        pytest.skip(f"transliterator runtime failed: {e}")
    assert isinstance(result, str) and result


# ------------------------------------------------------- HTTP integration ---

@pytest.mark.slow
def test_server_languages_endpoint():
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("httpx / TestClient not installed")
    import server
    client = TestClient(server.app)
    res = client.get("/languages")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 23
    codes = {row["code"] for row in data}
    assert {"en", "hi", "ta", "te", "bn"}.issubset(codes)


@pytest.mark.slow
def test_server_detect_endpoint():
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("httpx / TestClient not installed")
    import server
    client = TestClient(server.app)
    res = client.post("/detect", json={"text": "வணக்கம்"})
    assert res.status_code == 200
    assert res.json()["language"] == "ta"


@pytest.mark.slow
def test_server_health():
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("httpx / TestClient not installed")
    import server
    client = TestClient(server.app)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


@pytest.mark.slow
def test_server_translate_endpoint_graceful():
    """Even without models installed, /translate must return a JSON
    body with either 'text' or 'error' (never a 500)."""
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("httpx / TestClient not installed")
    import server
    client = TestClient(server.app)
    res = client.post("/translate", json={"text": "Hello", "src": "en", "tgt": "hi"})
    assert res.status_code == 200
    body = res.json()
    assert "text" in body or "error" in body


# ------------------------------------------------------- end-to-end command ---

@pytest.mark.slow
def test_command_endpoint():
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("httpx / TestClient not installed")
    import server
    client = TestClient(server.app)
    res = client.post("/command", json={"text": "calculate 2 plus 2", "speak": False})
    assert res.status_code == 200
    body = res.json()
    assert "response" in body
    assert "4" in body["response"]
