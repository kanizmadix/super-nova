"""Integration tests."""
import pytest


def test_dispatch_basic():
    from actions import dispatch
    dispatch("open safari")
