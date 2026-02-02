"""Indic module smoke tests."""
import pytest


def test_imports():
    from indic import languages, lang_detect
    assert languages
