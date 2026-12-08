"""Smoke tests that run the Streamlit page headlessly (no browser)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_app_runs_with_defaults():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert not at.exception


def test_proxy_tab_survives_sample_shorter_than_window():
    # Critic F10 (2026-12-08, 883fd86): a one-year sample on weekly data has fewer rows than the
    # 52-week rolling window, which crashed shade_episodes with IndexError.
    at = AppTest.from_file(APP, default_timeout=180).run()
    period = next(s for s in at.select_slider if s.label == "Sample period")
    period.set_value((2026, 2026)).run()
    assert not at.exception
