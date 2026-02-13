"""Integration tests."""
import pytest


def test_dispatch_basic():
    from actions import dispatch
    dispatch("open safari")


def test_dispatch_search():
    from actions import dispatch
    dispatch("search for nova")
