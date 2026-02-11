"""Smoke tests."""
import pytest


def test_import_engine():
    import engine
    assert engine


def test_import_skills():
    import skills
    assert skills


def test_import_actions():
    import actions
    assert actions
