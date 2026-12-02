"""Regression tests for frameless window geometry helpers."""

from app.ui.main_window import RESIZE_BORDER, _physical_to_logical


def test_physical_coordinates_convert_at_125_percent():
    # Windows reports physical pixels; Qt geometry is logical.
    assert _physical_to_logical(1250, 1000, 1.25) == (1000, 800)


def test_physical_coordinates_convert_at_100_percent():
    assert _physical_to_logical(400, 300, 1.0) == (400, 300)


def test_missing_ratio_falls_back_to_one():
    assert _physical_to_logical(10, 20, 0.0) == (10, 20)


def test_resize_border_is_a_narrow_edge_band():
    assert 4 <= RESIZE_BORDER <= 8
