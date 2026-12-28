"""Runs on sample data by default. Set DATABASE_URL to test against a real Postgres."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def run() -> AppTest:
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    return app


def test_dashboard_loads():
    app = run()
    assert [m.label for m in app.metric] == ["Revenue", "Orders", "Average order"]
    assert len(app.dataframe[0].value) > 0


def test_filters_change_the_table():
    app = run()
    everything = len(app.dataframe[0].value)
    app.multiselect[0].set_value(["Europe"]).run()
    assert not app.exception
    rows = app.dataframe[0].value
    assert 0 < len(rows) < everything
    assert set(rows["region"]) == {"Europe"}


def test_every_period_works():
    app = run()
    for option in app.selectbox[0].options:
        app.selectbox[0].set_value(option).run()
        assert not app.exception


def test_search_treats_input_as_plain_text():
    app = run()
    app.text_input[0].set_value("juniper").run()
    assert set(app.dataframe[0].value["customer"]) == {"Juniper Labs"}
    app.text_input[0].set_value("[(").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 0


def test_password_hides_the_dashboard(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "open-sesame")
    app = run()
    assert not app.metric
    app.text_input[0].set_value("wrong")
    app.button[0].click().run()
    assert app.error and not app.metric
    app.text_input[0].set_value("open-sesame")
    app.button[0].click().run()
    assert not app.exception
    assert len(app.metric) == 3
