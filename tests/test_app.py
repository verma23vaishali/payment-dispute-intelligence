"""Runs only after `disputes all` has produced data (CI does this)."""
import pytest

from disputes import config

pytest.importorskip("streamlit")
pytestmark = pytest.mark.skipif(not (config.ARTIFACTS / "search_index.joblib").exists(),
                                reason="run `disputes all --sample` first")


def test_app_answers_and_classifies():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file("../src/disputes/app.py", default_timeout=60).run()
    assert not app.exception
    assert "Most relevant complaints" in app.markdown[0].value
    app.text_area[0].input("I was charged a late fee and interest").run()
    assert not app.exception
