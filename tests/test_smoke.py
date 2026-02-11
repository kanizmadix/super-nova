"""Smoke tests."""
import pytest


def test_import_engine():
    import engine
def test_import_skills():
    import skills
def test_import_actions():
    import actions
def test_import_indic_languages():
    from indic import languages
    assert languages.LANGUAGES
