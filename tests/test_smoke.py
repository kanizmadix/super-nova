"""Smoke tests."""
import pytest


def test_import_engine():
    import engine
    assert engine
